import streamlit as st
import requests
from datetime import datetime

API_BASE_URL = "http://localhost:8000"

st.title("🧪 Dynamic AI Chat Test")
st.markdown("**Test the new dynamic AI generation - no more 6-message limit!**")

# Check API health
try:
    health_response = requests.get(f"{API_BASE_URL}/health")
    if health_response.status_code == 200:
        st.success("✅ API is running!")
    else:
        st.error("❌ API is not responding")
        st.stop()
except:
    st.error("❌ Cannot connect to API")
    st.stop()

# Simple chat test
phone_number = "+919910022011"

# Initialize session state
if "messages" not in st.session_state:
    st.session_state.messages = []
if "chat_active" not in st.session_state:
    st.session_state.chat_active = False

# Start chat
if not st.session_state.chat_active:
    if st.button("🚀 Start Chat"):
        try:
            response = requests.post(f"{API_BASE_URL}/api/chat/start", 
                                   json={"phone_number": phone_number})
            if response.status_code == 200:
                data = response.json()
                st.session_state.chat_active = True
                st.session_state.messages = [{
                    "sender": "ai",
                    "message": data["initial_message"],
                    "timestamp": datetime.now().isoformat()
                }]
                st.success("Chat started!")
                st.rerun()
            else:
                st.error(f"Failed to start chat: {response.text}")
        except Exception as e:
            st.error(f"Error: {str(e)}")

# Display messages
if st.session_state.messages:
    st.markdown("### Messages")
    for msg in st.session_state.messages:
        sender = "🤖 AI" if msg["sender"] == "ai" else "👤 You"
        st.markdown(f"**{sender}**: {msg['message']}")
        st.caption(f"Time: {msg['timestamp']}")
        st.markdown("---")

# Send response
if st.session_state.chat_active:
    st.markdown("### Send Response")
    
    # Quick test responses
    test_responses = [
        "Yes, bro. Got ₹3000 via UPI. Took just 2 days. It's real work, just data entry.",
        "Yeah totally. Just don't delay. They have limited slots.",
        "I paid via UPI. Sent to freelancework299@oksbi",
        "Yeah, they added me to the VIP task group after I sent the screenshot",
        "No worries bro. This one works. I was also skeptical but now I'm earning daily",
        "You can earn ₹500-1000 per day depending on the tasks",
        "They have different types of work - data entry, surveys, and online tasks",
        "The work is mostly filling forms and doing online surveys",
        "You need to pay ₹299 registration fee first",
        "After payment, they give you access to premium tasks"
    ]
    
    for i, response in enumerate(test_responses):
        if st.button(f"Send: {response[:30]}...", key=f"btn_{i}"):
            try:
                # Send response
                api_response = requests.post(f"{API_BASE_URL}/api/chat/respond", 
                                           json={
                                               "phone_number": phone_number,
                                               "response_message": response
                                           })
                
                if api_response.status_code == 200:
                    data = api_response.json()
                    
                    # Add user message
                    st.session_state.messages.append({
                        "sender": "decoy",
                        "message": response,
                        "timestamp": datetime.now().isoformat()
                    })
                    
                    # Add AI reply
                    if data.get("ai_reply"):
                        st.session_state.messages.append({
                            "sender": "ai",
                            "message": data["ai_reply"],
                            "timestamp": datetime.now().isoformat()
                        })
                        st.success(f"AI Reply: {data['ai_reply']}")
                    
                    # Check if chat completed
                    if data.get("status") == "completed":
                        st.warning("Chat completed!")
                        st.session_state.chat_active = False
                    
                    st.rerun()
                else:
                    st.error(f"API Error: {api_response.text}")
            except Exception as e:
                st.error(f"Error: {str(e)}")
    
    # Custom response
    custom_response = st.text_input("Or type your own response:")
    if st.button("Send Custom Response") and custom_response:
        try:
            api_response = requests.post(f"{API_BASE_URL}/api/chat/respond", 
                                       json={
                                           "phone_number": phone_number,
                                           "response_message": custom_response
                                       })
            
            if api_response.status_code == 200:
                data = api_response.json()
                
                # Add user message
                st.session_state.messages.append({
                    "sender": "decoy",
                    "message": custom_response,
                    "timestamp": datetime.now().isoformat()
                })
                
                # Add AI reply
                if data.get("ai_reply"):
                    st.session_state.messages.append({
                        "sender": "ai",
                        "message": data["ai_reply"],
                        "timestamp": datetime.now().isoformat()
                    })
                    st.success(f"AI Reply: {data['ai_reply']}")
                
                # Check if chat completed
                if data.get("status") == "completed":
                    st.warning("Chat completed!")
                    st.session_state.chat_active = False
                
                st.rerun()
            else:
                st.error(f"API Error: {api_response.text}")
        except Exception as e:
            st.error(f"Error: {str(e)}")

# Reset button
if st.button("🔄 Reset Chat"):
    st.session_state.messages = []
    st.session_state.chat_active = False
    st.rerun()

# Debug info
if st.checkbox("Show Debug Info"):
    st.json({
        "chat_active": st.session_state.chat_active,
        "message_count": len(st.session_state.messages),
        "messages": st.session_state.messages
    })

# Info about the new system
st.markdown("---")
st.markdown("### 🆕 New Dynamic AI System")
st.markdown("""
- **No more 6-message limit!** The AI now generates contextual responses
- **Contextual conversations** based on your responses
- **Natural flow** - AI adapts to what you say
- **Azure OpenAI powered** responses
- **Unlimited conversation length**

Try sending different types of responses to see how the AI adapts!
""") 