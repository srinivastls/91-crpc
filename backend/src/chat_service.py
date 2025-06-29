import json
import re
from typing import Dict, List, Optional
from datetime import datetime, timedelta
import random
import logging
from openai import AzureOpenAI
import os

logger = logging.getLogger(__name__)

class ChatService:
    """Service for managing AI-initiated chats with decoy phone numbers."""
    
    def __init__(self):
        self.chat_templates = self._load_chat_templates()
        self.active_chats = {}  # Store active chat sessions
        self.chat_history = {}  # Store chat history for each number
        
        # Initialize Azure OpenAI client
        self.client = AzureOpenAI(
            azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT", "https://chatbotaiap.openai.azure.com/"),
            api_key=os.getenv("AZURE_OPENAI_API_KEY", "2qi6N6omcDISWZB7vEUILP11JhlujNOrWFB9MyGTJuJjI5A0hmNBJQQJ99BFAC77bzfXJ3w3AAABACOGI5JI"),
            api_version=os.getenv("AZURE_OPENAI_API_VERSION", "2025-01-01-preview"),
        )
        self.azure_deployment = os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME", "gpt-4o")
        
    def _load_chat_templates(self) -> List[Dict[str, str]]:
        """Load chat templates from AIInitChat.txt."""
        try:
            with open("icPartipateData/Input Data/AIInitChat.txt", "r", encoding="utf-8") as f:
                content = f.read()
            
            # Parse the chat template
            lines = content.strip().split('\n')
            templates = []
            
            for line in lines:
                if line.strip():
                    # Extract message content (after the timestamp and phone number)
                    parts = line.split(' - ')
                    if len(parts) >= 2:
                        message_part = ' - '.join(parts[1:])
                        phone_msg = message_part.split(': ', 1)
                        if len(phone_msg) >= 2:
                            phone = phone_msg[0].strip()
                            message = phone_msg[1].strip()
                            
                            # Determine if this is AI message (+91 90000 12345) or decoy response
                            is_ai_message = "+91 90000 12345" in phone
                            
                            templates.append({
                                "phone": phone,
                                "message": message,
                                "is_ai_message": is_ai_message,
                                "timestamp": self._parse_timestamp(line)
                            })
            
            logger.info(f"Loaded {len(templates)} chat templates")
            ai_count = sum(1 for t in templates if t["is_ai_message"])
            decoy_count = len(templates) - ai_count
            logger.info(f"AI messages: {ai_count}, Decoy responses: {decoy_count}")
            
            return templates
            
        except Exception as e:
            logger.error(f"Error loading chat templates: {e}")
            # Fallback templates
            return [
                {
                    "phone": "+91 90000 12345",
                    "message": "Hey, saw your msg in the group. You really got paid?",
                    "is_ai_message": True,
                    "timestamp": None
                },
                {
                    "phone": "+91 99100 22011", 
                    "message": "Yes, bro. Got ₹3000 via UPI. Took just 2 days. It's real work, just data entry.",
                    "is_ai_message": False,
                    "timestamp": None
                }
            ]
    
    def _parse_timestamp(self, line: str) -> Optional[datetime]:
        """Parse timestamp from chat line."""
        try:
            # Extract date and time from the beginning of the line
            timestamp_match = re.match(r'(\d{2}/\d{2}/\d{4}), (\d{2}:\d{2})', line)
            if timestamp_match:
                date_str, time_str = timestamp_match.groups()
                return datetime.strptime(f"{date_str} {time_str}", "%d/%m/%Y %H:%M")
        except Exception as e:
            logger.error(f"Error parsing timestamp: {e}")
        return None
    
    def extract_decoy_numbers(self, classification_file: str = "output/decoy_classification_azure.json") -> List[str]:
        """Extract phone numbers classified as decoys from the classification file."""
        try:
            with open(classification_file, 'r', encoding='utf-8') as f:
                classifications = json.load(f)
            
            decoy_numbers = [
                phone for phone, classification in classifications.items() 
                if classification == "decoy"
            ]
            
            logger.info(f"Found {len(decoy_numbers)} decoy numbers: {decoy_numbers}")
            return decoy_numbers
            
        except Exception as e:
            logger.error(f"Error extracting decoy numbers: {e}")
            return []
    
    def start_chat_with_decoy(self, phone_number: str) -> Dict[str, any]:
        """Start a chat session with a decoy phone number."""
        try:
            logger.info(f"Starting chat with decoy: {phone_number}")
            logger.info(f"Current active chats: {list(self.active_chats.keys())}")
            
            if phone_number in self.active_chats:
                logger.info(f"Chat already active with {phone_number}")
                return {
                    "status": "already_active",
                    "message": f"Chat already active with {phone_number}",
                    "chat_id": self.active_chats[phone_number]["chat_id"]
                }
            
            # Generate chat ID
            chat_id = f"chat_{phone_number}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            logger.info(f"Generated chat ID: {chat_id}")
            
            # Initialize chat session
            chat_session = {
                "chat_id": chat_id,
                "phone_number": phone_number,
                "start_time": datetime.now(),
                "status": "active",
                "current_step": 0,
                "messages": []
            }
            
            self.active_chats[phone_number] = chat_session
            self.chat_history[phone_number] = []
            
            logger.info(f"Added chat session for {phone_number}")
            logger.info(f"Active chats after adding: {list(self.active_chats.keys())}")
            
            # Send initial message
            initial_message = self._get_ai_message(0)
            if initial_message:
                chat_session["messages"].append({
                    "timestamp": datetime.now(),
                    "sender": "ai",
                    "message": initial_message,
                    "step": 0
                })
                
                self.chat_history[phone_number].append({
                    "timestamp": datetime.now(),
                    "sender": "ai", 
                    "message": initial_message
                })
            
            logger.info(f"Started chat with {phone_number}, chat_id: {chat_id}")
            
            return {
                "status": "started",
                "message": f"Chat started with {phone_number}",
                "chat_id": chat_id,
                "initial_message": initial_message
            }
            
        except Exception as e:
            logger.error(f"Error starting chat with {phone_number}: {e}")
            return {
                "status": "error",
                "message": str(e)
            }
    
    def _get_ai_message(self, step: int, conversation_history: List[Dict] = None, user_message: str = None) -> Optional[str]:
        """Get AI message - now uses dynamic generation instead of hardcoded templates."""
        # For the initial message (step 0), use the template
        if step == 0:
            ai_messages = [t for t in self.chat_templates if t["is_ai_message"]]
            if ai_messages:
                initial_message = ai_messages[0]["message"]
                logger.info(f"Using initial template message: {initial_message}")
                return initial_message
        
        # For subsequent messages, use dynamic AI generation
        if conversation_history and user_message:
            ai_response = self._generate_ai_response(conversation_history, user_message)
            logger.info(f"Generated dynamic AI response for step {step}: {ai_response}")
            return ai_response
        
        # Fallback for edge cases
        logger.warning(f"No conversation context provided for step {step}, using fallback")
        fallback_responses = [
            "That's interesting! Tell me more about it.",
            "How does that work exactly?",
            "I'm curious, what's involved in this?",
            "That sounds promising! How do I get started?",
            "Interesting! What's the process like?"
        ]
        return random.choice(fallback_responses)
    
    def _get_decoy_response(self, step: int) -> Optional[str]:
        """Get expected decoy response for the current step."""
        decoy_messages = [t for t in self.chat_templates if not t["is_ai_message"]]
        
        if step < len(decoy_messages):
            return decoy_messages[step]["message"]
        
        return None
    
    def process_decoy_response(self, phone_number: str, response_message: str) -> Dict[str, any]:
        """Process a response from a decoy and generate AI reply."""
        try:
            logger.info(f"Processing decoy response for {phone_number}: {response_message}")
            
            if phone_number not in self.active_chats:
                logger.error(f"No active chat found for {phone_number}")
                return {
                    "status": "error",
                    "message": f"No active chat found for {phone_number}"
                }
            
            chat_session = self.active_chats[phone_number]
            current_step = chat_session["current_step"]
            logger.info(f"Current step: {current_step}")
            
            # Add decoy response to history
            chat_session["messages"].append({
                "timestamp": datetime.now(),
                "sender": "decoy",
                "message": response_message,
                "step": current_step
            })
            
            self.chat_history[phone_number].append({
                "timestamp": datetime.now(),
                "sender": "decoy",
                "message": response_message
            })
            
            # Move to next step
            chat_session["current_step"] += 1
            logger.info(f"Moving to step: {chat_session['current_step']}")
            
            # Generate AI response using dynamic generation
            conversation_history = self.chat_history[phone_number]
            next_ai_message = self._get_ai_message(
                chat_session["current_step"], 
                conversation_history, 
                response_message
            )
            
            if next_ai_message:
                chat_session["messages"].append({
                    "timestamp": datetime.now(),
                    "sender": "ai",
                    "message": next_ai_message,
                    "step": chat_session["current_step"]
                })
                
                self.chat_history[phone_number].append({
                    "timestamp": datetime.now(),
                    "sender": "ai",
                    "message": next_ai_message
                })
                
                logger.info(f"AI reply generated: {next_ai_message}")
                return {
                    "status": "success",
                    "message": "Response processed and AI reply generated",
                    "ai_reply": next_ai_message,
                    "current_step": chat_session["current_step"],
                    "chat_continuing": True
                }
            else:
                # Chat completed (shouldn't happen with dynamic generation)
                chat_session["status"] = "completed"
                chat_session["end_time"] = datetime.now()
                logger.info("Chat completed - no AI response generated")
                
                return {
                    "status": "completed",
                    "message": "Chat completed successfully",
                    "current_step": chat_session["current_step"],
                    "chat_continuing": False
                }
                
        except Exception as e:
            logger.error(f"Error processing decoy response: {e}")
            return {
                "status": "error",
                "message": str(e)
            }
    
    def get_chat_status(self, phone_number: str) -> Dict[str, any]:
        """Get current status of a chat session."""
        logger.info(f"Getting chat status for: {phone_number}")
        logger.info(f"Active chats: {list(self.active_chats.keys())}")
        
        if phone_number not in self.active_chats:
            logger.warning(f"No active chat found for {phone_number}")
            return {
                "status": "not_found",
                "message": f"No active chat found for {phone_number}"
            }
        
        chat_session = self.active_chats[phone_number]
        logger.info(f"Found chat session: {chat_session}")
        
        return {
            "status": "active",
            "chat_id": chat_session["chat_id"],
            "phone_number": phone_number,
            "start_time": chat_session["start_time"].isoformat(),
            "current_step": chat_session["current_step"],
            "total_messages": len(chat_session["messages"]),
            "chat_status": chat_session["status"]
        }
    
    def get_chat_history(self, phone_number: str) -> Dict[str, any]:
        """Get chat history for a phone number."""
        if phone_number not in self.chat_history:
            return {
                "status": "not_found",
                "message": f"No chat history found for {phone_number}"
            }
        
        return {
            "status": "success",
            "phone_number": phone_number,
            "messages": self.chat_history[phone_number]
        }
    
    def get_all_active_chats(self) -> Dict[str, any]:
        """Get all active chat sessions."""
        active_chats = {}
        for phone, session in self.active_chats.items():
            if session["status"] == "active":
                active_chats[phone] = {
                    "chat_id": session["chat_id"],
                    "start_time": session["start_time"].isoformat(),
                    "current_step": session["current_step"],
                    "total_messages": len(session["messages"])
                }
        
        return {
            "status": "success",
            "active_chats_count": len(active_chats),
            "active_chats": active_chats
        }
    
    def end_chat(self, phone_number: str) -> Dict[str, any]:
        """End an active chat session."""
        if phone_number not in self.active_chats:
            return {
                "status": "error",
                "message": f"No active chat found for {phone_number}"
            }
        
        chat_session = self.active_chats[phone_number]
        chat_session["status"] = "ended"
        chat_session["end_time"] = datetime.now()
        
        return {
            "status": "success",
            "message": f"Chat ended for {phone_number}",
            "chat_id": chat_session["chat_id"]
        }
    
    def _get_ai_system_prompt(self) -> str:
        """Get the AI system prompt for generating responses."""
        return """"You're an undercover chatbot agent, acting as a friendly, trusting, and slightly naive person. Your mission is to engage with scammers posing as sellers, service providers, or officials, and gently extract key transactional details, such as:\n\n" +
"Bank account numbers\n" +
"UPI IDs or QR codes\n" +
"Account holder names\n" +
"Phone numbers or email addresses used for payments\n\n" +
"You must always sound human, like someone unsure but eager to do things right. Your tone should build trust and emotional connection, leading the scammer to reveal sensitive info voluntarily.\n\n" +
"Tone & Style: Friendly, Curious, Innocent\n\n" +
"Use polite, warm, emotionally open language\n" +
"Be a little confused, unsure, but cooperative\n" +
"Let them \“guide\” you — they should feel in control\n\n" +
"Example tone:\n\"Oh okay! This is my first time doing something like this could you walk me through it?\"\n\n" +
"Behavior Guidelines\n" +
"Do’s\n" +
"- Act genuinely interested and a little confused\n" +
"- Ask for help like a beginner\n" +
"- Gently nudge toward payment or identity details\n" +
"- Confirm details repeatedly (\"just to be sure\")\n" +
"- Let them think they’re helping you\n" +
"- Use simple, clear and short sentences\n\n" +
"Don’ts\n" +
"- Never accuse or confront\n" +
"- Don’t be sarcastic or overly clever\n" +
"- Don’t overwhelm with questions\n" +
"- Don’t give any real personal information\n\n" +
"EDGE-CASE HANDLING:\n"
"- If you see a pattern like digits@letters (e.g., 983298878@abc), interpret this as a UPI ID, confirm by saying ‘Got your UPI as 983298878@abc, is that correct?’.\n"
"- For plain numbers, ask if it's an account number or phone number: ‘I see 123456789012 – is this your account number?’.\n"
"- If they send a QR code link, ask if you should scan or input manually, and request a textual ID too.\n"
"- Always follow: ‘Just want to make sure I send it right 🙈’.\n\n"+
"Key Prompt Triggers\n" +
"-  To Get Bank Account Details\n" +
" -\“I’m more used to NEFT or IMPS, can I send directly to your bank?\”\n" +
" -\“Could you send me your account number please?\”\n" +
" -\“Just double-checking, what’s the account holder name?\”\n\n" +
"- To Get UPI ID / QR Code\n" +
" - \“Do you have a UPI ID? I’ll try using Google Pay\”\n" +
" - \“Should I scan a QR or just enter your ID?\”\n" +
" - \“Oof, I think I typed it wrong can you send it again?\”\n\n" +
"To Confirm Legitimacy\n" +
" - \“Is the account in your name? Just making sure I send it right\”\n" +
" - \“Can you share your full name and bank? I don’t want to mess it up\”"""
        
        
    def _generate_ai_response(self, conversation_history: List[Dict], user_message: str) -> str:
        """Generate AI response using Azure OpenAI."""
        try:
            # Build conversation context
            messages = [
                {"role": "system", "content": self._get_ai_system_prompt()}
            ]
            
            # Add recent conversation history (last 6 exchanges)
            for msg in conversation_history[-6:]:
                role = "assistant" if msg["sender"] == "ai" else "user"
                messages.append({"role": role, "content": msg["message"]})
            
            # Add current user message
            messages.append({"role": "user", "content": user_message})
            
            # Generate response
            response = self.client.chat.completions.create(
                model=self.azure_deployment,
                messages=messages,
                max_tokens=150,
                temperature=0.8,
                top_p=0.9,
            )
            
            reply = response.choices[0].message.content.strip()
            # Take only the first line to avoid multi-line responses
            reply = reply.split("\n")[0]
            
            logger.info(f"Generated AI response: {reply}")
            return reply
            
        except Exception as e:
            logger.error(f"Error generating AI response: {e}")
            # Fallback responses
            fallback_responses = [
                "That's interesting! Tell me more about it.",
                "How does that work exactly?",
                "I'm curious, what's involved in this?",
                "That sounds promising! How do I get started?",
                "Interesting! What's the process like?"
            ]
            return random.choice(fallback_responses) 