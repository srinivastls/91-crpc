import streamlit as st
import requests
import json
from datetime import datetime

# API base URL
BASE_URL = "http://localhost:8000"

def main():
    st.set_page_config(
        page_title="Member-Initiated Chat Interface",
        page_icon="💬",
        layout="wide"
    )
    
    st.title("💬 Member-Initiated Chat Interface")
    st.markdown("**Send messages to the AI agent for scammer detection and information extraction**")
    
    # Initialize session state
    if 'chat_history' not in st.session_state:
        st.session_state.chat_history = []
    if 'person_type' not in st.session_state:
        st.session_state.person_type = "unknown"
    if 'confidence' not in st.session_state:
        st.session_state.confidence = 0.0
    if 'extracted_info' not in st.session_state:
        st.session_state.extracted_info = {}
    if 'suspicious_indicators' not in st.session_state:
        st.session_state.suspicious_indicators = []
    
    # Sidebar for controls
    with st.sidebar:
        st.header("Controls")
        
        if st.button("🔄 Reset Conversation"):
            response = requests.post(f"{BASE_URL}/api/member-chat/reset")
            if response.status_code == 200:
                st.session_state.chat_history = []
                st.session_state.person_type = "unknown"
                st.session_state.confidence = 0.0
                st.session_state.extracted_info = {}
                st.session_state.suspicious_indicators = []
                st.success("Conversation reset!")
                st.rerun()
        
        if st.button("📊 Get Summary"):
            response = requests.get(f"{BASE_URL}/api/member-chat/summary")
            if response.status_code == 200:
                data = response.json()
                st.subheader("Conversation Summary")
                st.json(data['summary'])
        
        # Display current status
        st.header("Current Analysis")
        st.write(f"**Person Type:** {st.session_state.person_type}")
        st.write(f"**Confidence:** {st.session_state.confidence:.2f}")
        
        if st.session_state.extracted_info:
            st.write("**Extracted Info:**")
            for key, value in st.session_state.extracted_info.items():
                st.write(f"- {key}: {value}")
        
        if st.session_state.suspicious_indicators:
            st.write("**Suspicious Indicators:**")
            for indicator in st.session_state.suspicious_indicators:
                st.write(f"- {indicator}")
    
    # Main chat area
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.subheader("Chat Conversation")
        
        # Display chat history
        if st.session_state.chat_history:
            for message in st.session_state.chat_history:
                if message['role'] == 'assistant':
                    st.markdown(f"""
                    <div style="background-color: #e3f2fd; padding: 15px; border-radius: 15px; margin: 10px 0; border-left: 4px solid #2196f3;">
                        <div style="color: #1565c0; font-weight: bold; margin-bottom: 5px;">🤖 AI Assistant</div>
                        <div style="color: #0d47a1; font-size: 16px;">{message['content']}</div>
                    </div>
                    """, unsafe_allow_html=True)
                else:
                    st.markdown(f"""
                    <div style="background-color: #f5f5f5; padding: 15px; border-radius: 15px; margin: 10px 0; border-left: 4px solid #757575;">
                        <div style="color: #424242; font-weight: bold; margin-bottom: 5px;">👤 You</div>
                        <div style="color: #212121; font-size: 16px;">{message['content']}</div>
                    </div>
                    """, unsafe_allow_html=True)
        
        # Message input
        with st.form("message_form"):
            user_message = st.text_area("Your message:", height=100, placeholder="Type your message here...")
            submit_button = st.form_submit_button("Send Message")
            
            if submit_button and user_message.strip():
                try:
                    response = requests.post(
                        f"{BASE_URL}/api/member-chat/message",
                        json={"message": user_message}
                    )
                    
                    if response.status_code == 200:
                        data = response.json()
                        
                        # Add user message to history
                        st.session_state.chat_history.append({
                            "role": "user",
                            "content": user_message,
                            "timestamp": datetime.now()
                        })
                        
                        # Add AI response to history
                        st.session_state.chat_history.append({
                            "role": "assistant",
                            "content": data['ai_response'],
                            "timestamp": datetime.now()
                        })
                        
                        # Update session state
                        st.session_state.person_type = data['person_type']
                        st.session_state.confidence = data['confidence']
                        st.session_state.extracted_info = data['extracted_info']
                        st.session_state.suspicious_indicators = data['suspicious_indicators']
                        
                        st.rerun()
                    else:
                        st.error(f"Failed to send message: {response.text}")
                except Exception as e:
                    st.error(f"Error sending message: {e}")
    
    with col2:
        st.subheader("Analysis Results")
        
        # Person type with color coding
        if st.session_state.person_type == "scammer":
            st.markdown(f"""
            <div style="background-color: #ffebee; padding: 10px; border-radius: 10px; border-left: 4px solid #f44336;">
                <div style="color: #c62828; font-weight: bold; font-size: 18px;">🚨 SCAMMER</div>
                <div style="color: #d32f2f;">Confidence: {st.session_state.confidence:.2f}</div>
            </div>
            """, unsafe_allow_html=True)
        elif st.session_state.person_type == "normal_person":
            st.markdown(f"""
            <div style="background-color: #e8f5e8; padding: 10px; border-radius: 10px; border-left: 4px solid #4caf50;">
                <div style="color: #2e7d32; font-weight: bold; font-size: 18px;">✅ NORMAL PERSON</div>
                <div style="color: #388e3c;">Confidence: {st.session_state.confidence:.2f}</div>
            </div>
            """, unsafe_allow_html=True)
        elif st.session_state.person_type == "victim":
            st.markdown(f"""
            <div style="background-color: #fff3e0; padding: 10px; border-radius: 10px; border-left: 4px solid #ff9800;">
                <div style="color: #ef6c00; font-weight: bold; font-size: 18px;">⚠️ VICTIM</div>
                <div style="color: #f57c00;">Confidence: {st.session_state.confidence:.2f}</div>
            </div>
            """, unsafe_allow_html=True)
        else:
            st.markdown(f"""
            <div style="background-color: #e3f2fd; padding: 10px; border-radius: 10px; border-left: 4px solid #2196f3;">
                <div style="color: #1565c0; font-weight: bold; font-size: 18px;">❓ UNKNOWN</div>
                <div style="color: #1976d2;">Confidence: {st.session_state.confidence:.2f}</div>
            </div>
            """, unsafe_allow_html=True)
        
        # Extracted information
        if st.session_state.extracted_info:
            st.markdown("**📋 Extracted Information:**")
            for key, value in st.session_state.extracted_info.items():
                st.markdown(f"""
                <div style="background-color: #f3e5f5; padding: 8px; border-radius: 8px; margin: 5px 0;">
                    <span style="color: #7b1fa2; font-weight: bold;">{key}:</span>
                    <span style="color: #4a148c;">{value}</span>
                </div>
                """, unsafe_allow_html=True)
        
        # Suspicious indicators
        if st.session_state.suspicious_indicators:
            st.markdown("**🚨 Suspicious Indicators:**")
            for indicator in st.session_state.suspicious_indicators:
                st.markdown(f"""
                <div style="background-color: #ffebee; padding: 8px; border-radius: 8px; margin: 5px 0;">
                    <span style="color: #c62828;">• {indicator}</span>
                </div>
                """, unsafe_allow_html=True)
        
        # Suggested messages
        st.subheader("💡 Suggested Messages")
        suggested_messages = [
            "Hi! I saw your message in the group about making money online. Is it really working?",
            "Yes, I'm interested! How much can I earn and what do I need to do?",
            "That sounds great! How do I send you the money?",
            "What's your UPI ID so I can transfer?",
            "Can you give me your email for future reference?",
            "Where are you located? I want to make sure this is legitimate.",
            "I lost money to a scam before. How do I know this is real?",
            "Can you tell me more about your company?",
            "What documents do I need to provide?",
            "How long does it take to start earning?"
        ]
        
        for msg in suggested_messages:
            if st.button(msg, key=f"suggest_{msg[:20]}"):
                st.session_state.suggested_message = msg
                st.rerun()

if __name__ == "__main__":
    main() 