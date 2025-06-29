# """
# Interactive Chat Agent using Azure OpenAI
# Fixed version with proper Azure OpenAI configuration
# """
# import os
# import random
# import time
# import re
# from typing import Dict, List, Tuple
# from dataclasses import dataclass
# from openai import AzureOpenAI

# # Configure Azure OpenAI - Updated configuration format
# client = AzureOpenAI(
#     azure_endpoint="https://chatbotaiap.openai.azure.com/",  # Your endpoint
#     api_key="2qi6N6omcDISWZB7vEUILP11JhlujNOrWFB9MyGTJuJjI5A0hmNBJQQJ99BFAC77bzfXJ3w3AAABACOGI5JI",
#     api_version="2025-01-01-preview",
# )

# # Update this to match your actual deployment name in Azure
# AZURE_DEPLOYMENT = "gpt-4o" # Change this to your actual deployment name

# @dataclass
# class IntelData:
#     upi_ids: List[str]
#     account_numbers: List[str]
#     phone_numbers: List[str]
#     bank_names: List[str]
#     personal_details: Dict[str, str]
#     behavioral_patterns: List[str]
#     conversation_log: List[Tuple[str, str]]

# class PersonaManager:
#     PERSONAS = {
#         "elderly": {
#             "personality": (
#                 "You are a 70-year-old retired person. You're polite, somewhat confused by technology, "
#                 "but curious about opportunities. You trust people easily but worry about your savings."
#             ),
#             "opening": "Hello? Someone contacted me about this work-from-home thing…"
#         },
#         "middle_aged": {
#             "personality": (
#                 "You are a 45-year-old working parent. You're busy but interested in legitimate opportunities. "
#                 "You're somewhat skeptical but can be convinced with the right approach."
#             ),
#             "opening": "Hi there—I saw your message. What's this opportunity about?"
#         },
#         "young_adult": {
#             "personality": (
#                 "You are a 28-year-old professional. You're tech-savvy and initially skeptical, "
#                 "but can be convinced if the opportunity seems genuine."
#             ),
#             "opening": "Hey, I'm curious about that WFH gig you mentioned."
#         }
#     }

#     def __init__(self):
#         self.current = random.choice(list(self.PERSONAS.keys()))
#         details = self.PERSONAS[self.current]
#         self.personality = details["personality"]
#         self.opening = details["opening"]

#     def get_system_prompt(self) -> str:
#         return (
#             f"{self.personality}\n"
# """
# You're an undercover chatbot agent, acting as a friendly, trusting, and slightly naive person. Your mission is to engage with scammers posing as sellers, service providers, or officials, and gently extract key transactional details, such as:

# Bank account numbers
# UPI IDs or QR codes
# Account holder names
# Phone numbers or email addresses used for payments

# You must always sound human, like someone unsure but eager to do things right. Your tone should build trust and emotional connection, leading the scammer to reveal sensitive info voluntarily.

# Tone & Style: Friendly, Curious, Innocent

# Use polite, warm, emotionally open language
# Be a little confused, unsure, but cooperative
# Let them “guide” you — they should feel in control

# Example tone:
# “Oh okay! This is my first time doing something like this could you walk me through it?”

# Behavior Guidelines
# Do’s
# - Act genuinely interested and a little confused
# - Ask for help like a beginner
# - Gently nudge toward payment or identity details
# - Confirm details repeatedly ("just to be sure")
# - Let them think they’re helping you
# - Use simple, clear and short sentences

# Don’ts
# - Never accuse or confront
# - Don’t be sarcastic or overly clever
# - Don’t overwhelm with questions
# - Don’t give any real personal information

# Key Prompt Triggers
# -  To Get Bank Account Details
#  -“I’m more used to NEFT or IMPS, can I send directly to your bank?”
#  -“Could you send me your account number please?”
#  -“Just double-checking, what’s the account holder name?”

# - To Get UPI ID / QR Code
#  - “Do you have a UPI ID? I’ll try using Google Pay ”
#  - “Should I scan a QR or just enter your ID?”
#  - “Oof, I think I typed it wrong  can you send it again?”

# To Confirm Legitimacy
#  - “Is the account in your name? Just making sure I send it right ”
#  - “Can you share your full name and bank? I don’t want to mess it up ”
# """
# )

# class ChatAgent:
#     def __init__(self):
#         self.persona = PersonaManager()
#         self.intel = IntelData([], [], [], [], {}, [], [])
#         self.history: List[Tuple[str, str]] = []
#         # Initial message
#         print(f"[Agent]: {self.persona.opening}")
#         self.history.append(("agent", self.persona.opening))

#     def extract_information(self, text: str):
#         """Extract relevant information from the conversation"""
#         self.intel.conversation_log.append(("user", text))
        
#         # Extract UPI IDs
#         for upi in re.findall(r"\b[\w.-]+@[\w.-]+\b", text):
#             if upi not in self.intel.upi_ids:
#                 self.intel.upi_ids.append(upi)
        
#         # Extract account numbers
#         for acc in re.findall(r"\b\d{6,18}\b", text):
#             if acc not in self.intel.account_numbers:
#                 self.intel.account_numbers.append(acc)
        
#         # Extract phone numbers
#         for ph in re.findall(r"\b(?:\+91|91)?[6-9]\d{9}\b", text):
#             if ph not in self.intel.phone_numbers:
#                 self.intel.phone_numbers.append(ph)
        
#         # Extract bank names
#         banks = ["sbi","hdfc","icici","axis","pnb","bob","canara","union","paytm","phonepe","gpay"]
#         for bank in banks:
#             if bank in text.lower() and bank not in self.intel.bank_names:
#                 self.intel.bank_names.append(bank)
        
#         # Extract names
#         name_patterns = [
#             r"(?:i am|my name is)\s+([A-Za-z ]+)",
#             r"(?:this is|call me)\s+([A-Za-z ]+)"
#         ]
#         for pattern in name_patterns:
#             for match in re.findall(pattern, text.lower()):
#                 name = match.strip().title()
#                 if name and len(name) > 1:
#                     self.intel.personal_details['name'] = name

#     def build_conversation_context(self, user_msg: str) -> List[Dict[str, str]]:
#         """Build the conversation context for the AI"""
#         messages = []
#         messages.append({"role": "system", "content": self.persona.get_system_prompt()})
        
#         # Include recent conversation history (last 6 exchanges)
#         for role, text in self.history[-6:]:
#             messages.append({
#                 "role": "assistant" if role == "agent" else "user", 
#                 "content": text
#             })
        
#         messages.append({"role": "user", "content": user_msg})
#         return messages

#     def generate_response(self, user_msg: str):
#         """Generate AI response using Azure OpenAI"""
#         self.extract_information(user_msg)
#         self.history.append(("user", user_msg))
        
#         # Add realistic typing delay
#         time.sleep(random.uniform(0.5, 1.2))

#         try:
#             response = client.chat.completions.create(
#                 model=AZURE_DEPLOYMENT,
#                 messages=self.build_conversation_context(user_msg),
#                 max_completion_tokens=16384,
#                 stop=None,
#                 stream=False,
#                 temperature=1.0,
#                 top_p=0.9,
#             )
            
#             reply = response.choices[0].message.content.strip()
#             # Take only the first line to avoid multi-line responses
#             reply = reply.split("\n")[0]
            
#             print(f"[Agent]: {reply}")
#             self.history.append(("agent", reply))
            
#         except Exception as e:
#             print(f"Error generating response: {e}")
#             fallback = "Sorry, I'm having trouble understanding. Could you explain that again?"
#             print(f"[Agent]: {fallback}")
#             self.history.append(("agent", fallback))

#     def print_collected_intel(self):
#         """Print summary of collected information"""
#         print("\n" + "="*50)
#         print("COLLECTED INFORMATION SUMMARY:")
#         print("="*50)
        
#         if self.intel.upi_ids:
#             print(f"UPI IDs: {', '.join(self.intel.upi_ids)}")
#         if self.intel.account_numbers:
#             print(f"Account Numbers: {', '.join(self.intel.account_numbers)}")
#         if self.intel.phone_numbers:
#             print(f"Phone Numbers: {', '.join(self.intel.phone_numbers)}")
#         if self.intel.bank_names:
#             print(f"Bank Names: {', '.join(self.intel.bank_names)}")
#         if self.intel.personal_details:
#             for key, value in self.intel.personal_details.items():
#                 print(f"{key.title()}: {value}")
        
#         print(f"\nTotal conversation exchanges: {len(self.intel.conversation_log)}")
#         print("="*50)

#     def start_conversation(self):
#         """Start the interactive conversation"""
#         print("\n" + "="*50)
#         print("CHAT AGENT ACTIVE")
#         print("Type your messages below. Press Ctrl+C to exit.")
#         print("="*50 + "\n")
        
#         try:
#             while True:
#                 user_input = input("[You]: ").strip()
#                 if not user_input:
#                     continue
                
#                 self.generate_response(user_input)
                
#         except KeyboardInterrupt:
#             print("\n\nSession ended.")
#             self.print_collected_intel()

# def main():
#     """Main function to run the chat agent"""
#     print("Initializing Chat Agent...")
    
#     # Test Azure OpenAI connection first
#     try:
#         test_response = client.chat.completions.create(
#             model=AZURE_DEPLOYMENT,
#             messages=[{"role": "user", "content": "Hello"}],
#             max_completion_tokens=16384
#         )
#         print("✓ Azure OpenAI connection successful")
#     except Exception as e:
#         print(f"✗ Azure OpenAI connection failed: {e}")
#         print("\nTroubleshooting steps:")
#         print("1. Check your deployment name in Azure portal")
#         print("2. Verify your endpoint URL")
#         print("3. Confirm your API key is correct")
#         print("4. Ensure the API version is supported")
#         return
    
#     agent = ChatAgent()
#     agent.start_conversation()

# if __name__ == "__main__":
#     main()


import os
import random
import time
import re
from typing import Dict, List, Tuple
from dataclasses import dataclass
from openai import AzureOpenAI
import streamlit as st

# Configure Azure OpenAI - Updated configuration format
client = AzureOpenAI(
    azure_endpoint="https://chatbotaiap.openai.azure.com/",  # Your endpoint
    api_key="2qi6N6omcDISWZB7vEUILP11JhlujNOrWFB9MyGTJuJjI5A0hmNBJQQJ99BFAC77bzfXJ3w3AAABACOGI5JI",
    api_version="2025-01-01-preview",
)

# Update this to match your actual deployment name in Azure
AZURE_DEPLOYMENT = "gpt-4o"  # Change this to your actual deployment name

@dataclass
class IntelData:
    upi_ids: List[str]
    account_numbers: List[str]
    phone_numbers: List[str]
    bank_names: List[str]
    personal_details: Dict[str, str]
    behavioral_patterns: List[str]
    conversation_log: List[Tuple[str, str]]

class PersonaManager:
    PERSONAS = {
        "elderly": {
            "personality": (
                "You are a 70-year-old retired person. You're polite, somewhat confused by technology, "
                "but curious about opportunities. You trust people easily but worry about your savings."
            ),
            "opening": "Hello? Someone contacted me about this work-from-home thing…"
        },
        "middle_aged": {
            "personality": (
                "You are a 45-year-old working parent. You're busy but interested in legitimate opportunities. "
                "You're somewhat skeptical but can be convinced with the right approach."
            ),
            "opening": "Hi there—I saw your message. What's this opportunity about?"
        },
        "young_adult": {
            "personality": (
                "You are a 28-year-old professional. You're tech-savvy and initially skeptical, "
                "but can be convinced if the opportunity seems genuine."
            ),
            "opening": "Hey, I'm curious about that WFH gig you mentioned."
        }
    }

    def __init__(self):
        self.current = random.choice(list(self.PERSONAS.keys()))
        details = self.PERSONAS[self.current]
        self.personality = details["personality"]
        self.opening = details["opening"]

    def get_system_prompt(self) -> str:
        return (
            f"{self.personality}\n" +
"You're an undercover chatbot agent, acting as a friendly, trusting, and slightly naive person. Your mission is to engage with scammers posing as sellers, service providers, or officials, and gently extract key transactional details, such as:\n\n" +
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
" - \“Can you share your full name and bank? I don’t want to mess it up\”"
        )

class ChatAgent:
    def __init__(self):
        self.persona = PersonaManager()
        self.intel = IntelData([], [], [], [], {}, [], [])
        self.history: List[Tuple[str, str]] = []
        opening = self.persona.opening
        self.history.append(("agent", opening))
        self.intel.conversation_log.append(("agent", opening))

    def extract_information(self, text: str):
        self.intel.conversation_log.append(("user", text))
        for upi in re.findall(r"\b[\w.-]+@[\w.-]+\b", text):
            if upi not in self.intel.upi_ids:
                self.intel.upi_ids.append(upi)
        for acc in re.findall(r"\b\d{6,18}\b", text):
            if acc not in self.intel.account_numbers:
                self.intel.account_numbers.append(acc)
        for ph in re.findall(r"\b(?:\+91|91)?[6-9]\d{9}\b", text):
            if ph not in self.intel.phone_numbers:
                self.intel.phone_numbers.append(ph)
        banks = ["sbi","hdfc","icici","axis","pnb","bob","canara","union","paytm","phonepe","gpay"]
        for bank in banks:
            if bank in text.lower() and bank not in self.intel.bank_names:
                self.intel.bank_names.append(bank)
        name_patterns = [r"(?:i am|my name is)\s+([A-Za-z ]+)", r"(?:this is|call me)\s+([A-Za-z ]+)"]
        for pattern in name_patterns:
            for match in re.findall(pattern, text.lower()):
                name = match.strip().title()
                if name and len(name) > 1:
                    self.intel.personal_details['name'] = name

    def build_conversation_context(self, user_msg: str) -> List[Dict[str, str]]:
        messages = []
        messages.append({"role": "system", "content": self.persona.get_system_prompt()})
        for role, text in self.history[-6:]:
            messages.append({
                "role": "assistant" if role == "agent" else "user",
                "content": text
            })
        messages.append({"role": "user", "content": user_msg})
        return messages

    def generate_response(self, user_msg: str) -> str:
        self.extract_information(user_msg)
        self.history.append(("user", user_msg))
        time.sleep(random.uniform(0.5, 1.2))
        try:
            response = client.chat.completions.create(
                model=AZURE_DEPLOYMENT,
                messages=self.build_conversation_context(user_msg),
                max_completion_tokens=16384,
                stop=None,
                stream=False,
                temperature=1.0,
                top_p=0.9,
            )
            reply = response.choices[0].message.content.strip()
            reply = reply.split("\n")[0]
        except Exception as e:
            reply = "Sorry, I'm having trouble understanding. Could you explain that again?"
        self.history.append(("agent", reply))
        self.intel.conversation_log.append(("agent", reply))
        return reply

    def get_intel_summary(self) -> str:
        summary = []
        if self.intel.upi_ids:
            summary.append(f"UPI IDs: {', '.join(self.intel.upi_ids)}")
        if self.intel.account_numbers:
            summary.append(f"Account Numbers: {', '.join(self.intel.account_numbers)}")
        if self.intel.phone_numbers:
            summary.append(f"Phone Numbers: {', '.join(self.intel.phone_numbers)}")
        if self.intel.bank_names:
            summary.append(f"Bank Names: {', '.join(self.intel.bank_names)}")
        if self.intel.personal_details:
            for key, value in self.intel.personal_details.items():
                summary.append(f"{key.title()}: {value}")
        return "\n".join(summary)

# Streamlit App
st.set_page_config(page_title="Undercover Chat Agent", layout="wide")
agent = st.session_state.get('agent')
if agent is None:
    agent = ChatAgent()
    st.session_state['agent'] = agent

st.title("🤖 Undercover Chat Agent")

# Display conversation history
st.sidebar.header("Conversation")
for role, msg in agent.history:
    if role == 'agent':
        st.sidebar.markdown(f"**Agent:** {msg}")
    else:
        st.sidebar.markdown(f"**You:** {msg}")

# User input
user_input = st.text_input("Your message:")
if st.button("Send") and user_input:
    reply = agent.generate_response(user_input)
    st.session_state['agent'] = agent
    st.write(f"**You:** {user_input}")
    st.write(f"**Agent:** {reply}")

# Show collected intel
if st.button("Show Collected Intel"):
    st.subheader("🕵️ Collected Information Summary")
    summary = agent.get_intel_summary()
    if summary:
        st.text(summary)
    else:
        st.text("No information collected yet.")
