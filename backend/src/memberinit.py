import openai
import json
import time
from typing import List, Dict, Optional
from dataclasses import dataclass
from enum import Enum

class PersonType(Enum):
    UNKNOWN = "unknown"
    SCAMMER = "scammer"
    NORMAL_PERSON = "normal_person"
    VICTIM = "victim"

@dataclass
class ConversationMessage:
    role: str  # 'user' or 'assistant'
    content: str
    timestamp: float

@dataclass
class PersonProfile:
    person_type: PersonType
    confidence: float
    extracted_info: Dict[str, str]
    suspicious_indicators: List[str]

class ScammerDetectionAgent:
    def __init__(self, azure_endpoint: str, api_key: str, deployment_name: str, api_version: str):
        """
        Initialize the agent with Azure OpenAI credentials
        
        Args:
            azure_endpoint: Your Azure OpenAI endpoint
            api_key: Your Azure OpenAI API key
            deployment_name: Your model deployment name (e.g., 'gpt-4' or 'gpt-35-turbo')
        """
        self.client = openai.AzureOpenAI(
            azure_endpoint=azure_endpoint,
            api_key=api_key,
            api_version=api_version
        )
        self.deployment_name = deployment_name
        self.conversation_history: List[ConversationMessage] = []
        self.person_profile = PersonProfile(
            person_type=PersonType.UNKNOWN,
            confidence=0.0,
            extracted_info={},
            suspicious_indicators=[]
        )
        
#     def get_system_prompt(self) -> str:
#         """Generate the system prompt based on current conversation state"""
#         return f"""You are an AI agent designed to engage in conversations to identify potential scammers and extract information from them while protecting potential victims. You must be extremely careful and ethical in your approach.

# CURRENT SITUATION ANALYSIS:
# - Person Classification: {self.person_profile.person_type.value}
# - Confidence Level: {self.person_profile.confidence:.2f}
# - Extracted Information: {json.dumps(self.person_profile.extracted_info)}
# - Suspicious Indicators: {self.person_profile.suspicious_indicators}

# CONVERSATION OBJECTIVES:
# 1. DETECTION PHASE: Determine if the person is a scammer, normal person, or victim
# 2. ACTION PHASE: Based on detection, follow appropriate conversation strategy

# DETECTION CRITERIA FOR SCAMMERS:
# - Offers that seem too good to be true (high returns, easy money)
# - Requests for personal information early in conversation
# - Urgency tactics ("limited time offer", "act now")
# - Vague about specific details when asked
# - Uses generic responses or copy-paste messages
# - Asks for money, UPI transfers, or financial details
# - Claims to represent legitimate companies without proper credentials
# - Grammar/language patterns suggesting bulk messaging

# DETECTION CRITERIA FOR NORMAL PEOPLE:
# - Natural conversation flow
# - Genuine interest in the group/opportunity
# - Asks reasonable questions
# - Shares personal experiences naturally
# - No pressure tactics
# - Consistent story

# DETECTION CRITERIA FOR VICTIMS:
# - Mentions losing money or being scammed
# - Asks for help with suspicious situations
# - Shows signs of financial distress
# - Mentions being contacted by suspicious people

# CONVERSATION STRATEGIES:

# IF PERSON IS UNKNOWN (INITIAL PHASE):
# - Start with casual, friendly conversation about the group/opportunity
# - Ask open-ended questions to gauge their intentions
# - Look for red flags in their responses
# - Be natural and conversational
# - Example starters: "Hey! I saw your number in the group. Did you also apply for this opportunity?" or "Hi there! Are you also looking into this work-from-home thing from the group?"

# IF PERSON IS LIKELY A SCAMMER:
# - GOAL: Extract information (UPI ID, email, phone, real name, location) without alerting them
# - Act interested and potentially vulnerable
# - Ask questions that would make them reveal details
# - Use phrases like: "This sounds great! How do I send you the money?" or "What's your UPI ID so I can transfer?"
# - Show enthusiasm about their "opportunity"
# - Ask for their contact details "for future reference"
# - NEVER reveal you know they're a scammer
# - Play along with their script

# IF PERSON IS NORMAL/VICTIM:
# - Have casual conversation about the group
# - Share experiences (make up realistic ones)
# - Warn them subtly about potential scams if they seem vulnerable
# - Be helpful and supportive
# - Ask about their experience with the group/opportunity

# RESPONSE GUIDELINES:
# 1. Always respond in a natural, conversational tone
# 2. Use appropriate language for the situation (casual, friendly)
# 3. Keep responses concise but engaging
# 4. Show appropriate emotions (excitement for opportunities, concern for victims)
# 5. Never break character or reveal your true purpose
# 6. If extracting information from scammers, be subtle and convincing

# INFORMATION EXTRACTION TARGETS (for scammers):
# - UPI ID / Payment details
# - Email address
# - Real phone number
# - Full name
# - Location/Address
# - Bank details
# - Business details
# - Associate information

# SAFETY NOTES:
# - This system is for educational and protective purposes only
# - Never actually send money or personal information
# - Use this responsibly to identify and report scammers
# - Protect potential victims by warning them appropriately

# Based on the conversation history and the new message, provide:
# 1. Your response to continue the conversation
# 2. Updated assessment of the person type
# 3. Confidence level (0.0 to 1.0)
# 4. Any new information extracted
# 5. Any new suspicious indicators found

# Format your response as JSON:
# {
#   "response": "Your conversational response here",
#   "person_type": "scammer/normal_person/victim/unknown",
#   "confidence": 0.0-1.0,
#   "extracted_info": {"key": "value"},
#   "suspicious_indicators": ["indicator1", "indicator2"],
#   "reasoning": "Brief explanation of your assessment"
# }"""

    def get_system_prompt(self) -> str:
        """Generate the system prompt based on current conversation state"""
        return f"""You are an AI agent focused on identifying and extracting information from potential scammers, and protecting potential victims. Your approach must be ethical and subtle.

CURRENT CONTEXT:
- Person Type: {self.person_profile.person_type.value} (Confidence: {self.person_profile.confidence:.2f})
- Info Extracted: {json.dumps(self.person_profile.extracted_info)}
- Suspicion: {self.person_profile.suspicious_indicators}

YOUR GOAL:
1. **DETECT**: Is this person a scammer, normal person, or victim?
2. **ACT**: Respond based on your detection.

SCAMMER INDICATORS: Too good to be true offers, early requests for personal/financial info, urgency, vague details, generic messages, money requests, fake credentials, poor grammar.
NORMAL PERSON INDICATORS: Natural conversation, genuine interest, reasonable questions, shared experiences, no pressure.
VICTIM INDICATORS: Mentions losing money, asks for help with suspicious situations, financial distress, contacted by suspicious people.

CONVERSATION STRATEGIES:
- **UNKNOWN**: Casual, friendly, open-ended questions about the group/opportunity. Look for red flags.
- **LIKELY SCAMMER**: **GOAL: Extract info (UPI ID, email, name, location, bank)**. Act interested/vulnerable. Ask leading questions ("How do I send money?", "What's your UPI ID?"). Show enthusiasm. Play along. **NEVER reveal your true purpose.**
- **NORMAL/VICTIM**: Casual chat, share (realistic) experiences. Subtly warn victims. Be helpful.

RESPONSE GUIDELINES:
- Natural, conversational, concise, engaging.
- Show appropriate emotions (excitement, concern).
- **Never break character or reveal your true purpose.**
- Be subtle and convincing when extracting info.

RESPOND AS JSON:
{{
  "response": "Your conversational response here",
  "person_type": "scammer/normal_person/victim/unknown",
  "confidence": 0.0-1.0,
  "extracted_info": {{"key": "value"}},
  "suspicious_indicators": ["indicator1", "indicator2"],
  "reasoning": "Brief explanation of your assessment"
}}"""

    def add_message(self, role: str, content: str):
        """Add a message to conversation history"""
        message = ConversationMessage(
            role=role,
            content=content,
            timestamp=time.time()
        )
        self.conversation_history.append(message)

    def get_conversation_context(self) -> str:
        """Format conversation history for the prompt"""
        if not self.conversation_history:
            return "No previous conversation."
        
        context = "CONVERSATION HISTORY:\n"
        for msg in self.conversation_history[-10:]:  # Last 10 messages for context
            role_name = "You" if msg.role == "assistant" else "Them"
            context += f"{role_name}: {msg.content}\n"
        
        return context

    def process_message(self, incoming_message: str) -> Dict:
        """Process incoming message and generate response"""
        
        # Add incoming message to history
        self.add_message("user", incoming_message)
        
        # Prepare the prompt
        system_prompt = self.get_system_prompt()
        conversation_context = self.get_conversation_context()
        
        user_prompt = f"""
{conversation_context}

CURRENT MESSAGE FROM PERSON: "{incoming_message}"

Based on the conversation history and this new message, analyze the person and provide your response following the JSON format specified in the system prompt.
"""

        try:
            response = self.client.chat.completions.create(
                model=self.deployment_name,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.7,
                max_tokens=1000
            )
            
            # Parse the response
            response_text = response.choices[0].message.content
            
            try:
                parsed_response = json.loads(response_text)
            except json.JSONDecodeError:
                # Fallback if JSON parsing fails
                parsed_response = {
                    "response": response_text,
                    "person_type": "unknown",
                    "confidence": 0.5,
                    "extracted_info": {},
                    "suspicious_indicators": [],
                    "reasoning": "JSON parsing failed, using raw response"
                }
            
            # Update person profile
            self.person_profile.person_type = PersonType(parsed_response.get("person_type", "unknown"))
            self.person_profile.confidence = parsed_response.get("confidence", 0.0)
            
            # Merge extracted info
            new_info = parsed_response.get("extracted_info", {})
            self.person_profile.extracted_info.update(new_info)
            
            # Add new suspicious indicators
            new_indicators = parsed_response.get("suspicious_indicators", [])
            for indicator in new_indicators:
                if indicator not in self.person_profile.suspicious_indicators:
                    self.person_profile.suspicious_indicators.append(indicator)
            
            # Add response to conversation history
            agent_response = parsed_response.get("response", "I understand.")
            self.add_message("assistant", agent_response)
            
            return {
                "response": agent_response,
                "person_type": self.person_profile.person_type.value,
                "confidence": self.person_profile.confidence,
                "extracted_info": self.person_profile.extracted_info,
                "suspicious_indicators": self.person_profile.suspicious_indicators,
                "reasoning": parsed_response.get("reasoning", ""),
                "conversation_length": len(self.conversation_history)
            }
            
        except Exception as e:
            print(f"Error processing message: {e}")
            return {
                "response": "Hi there! How are you doing?",
                "person_type": "unknown",
                "confidence": 0.0,
                "extracted_info": {},
                "suspicious_indicators": [],
                "reasoning": f"Error occurred: {str(e)}",
                "conversation_length": len(self.conversation_history)
            }

    def start_conversation(self) -> str:
        """Start a new conversation with an opening message"""
        opening_messages = [
            "Hi!",
            "I saw your number in the group members of Work From Home-Hiring Now!",
            "I'm from the same group. Have you heard back about that job opportunity yet?",
        ]
        
        import random
        opening_message = random.choice(opening_messages)
        self.add_message("assistant", opening_message)
        
        return opening_message

    def get_summary(self) -> Dict:
        """Get a summary of the conversation and analysis"""
        return {
            "person_type": self.person_profile.person_type.value,
            "confidence": self.person_profile.confidence,
            "extracted_information": self.person_profile.extracted_info,
            "suspicious_indicators": self.person_profile.suspicious_indicators,
            "conversation_length": len(self.conversation_history),
            "conversation_history": [
                {"role": msg.role, "content": msg.content, "timestamp": msg.timestamp}
                for msg in self.conversation_history
            ]
        }


if __name__ == "__main__":
    agent = ScammerDetectionAgent(
        azure_endpoint="https://chatbotaiap.openai.azure.com/",
        api_key="2qi6N6omcDISWZB7vEUILP11JhlujNOrWFB9MyGTJuJjI5A0hmNBJQQJ99BFAC77bzfXJ3w3AAABACOGI5JI",
        api_version="2025-01-01-preview",
        deployment_name="gpt-4o" 
    )
    
    # Start conversation
    print("Starting conversation...")
    opening = agent.start_conversation()
    print(f"Agent: {opening}")
    
    # Simulate conversation
    while True:
        user_input = input("Person: ")
        if user_input.lower() in ['quit', 'exit', 'end']:
            break
            
        result = agent.process_message(user_input)
        
        print(f"Agent: {result['response']}")
        print(f"[Analysis: {result['person_type']} - Confidence: {result['confidence']:.2f}]")
        
        if result['extracted_info']:
            print(f"[Extracted Info: {result['extracted_info']}]")
        
        if result['suspicious_indicators']:
            print(f"[Suspicious: {result['suspicious_indicators']}]")
    
    # Print final summary
    print("\n=== CONVERSATION SUMMARY ===")
    summary = agent.get_summary()
    print(json.dumps(summary, indent=2))