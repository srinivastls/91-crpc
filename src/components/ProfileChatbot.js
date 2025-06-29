import React, { useState, useRef, useEffect } from 'react';
import { createPortal } from 'react-dom';
import styled from 'styled-components';
import { motion, AnimatePresence } from 'framer-motion';

const ChatbotContainer = styled.div`
  position: fixed;
  bottom: 20px;
  right: 20px;
  z-index: 9999;
  pointer-events: auto;
`;

const ChatToggleButton = styled(motion.button)`
  width: 60px;
  height: 60px;
  border-radius: 50%;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border: none;
  color: white;
  font-size: 24px;
  cursor: pointer;
  box-shadow: 0 4px 20px rgba(102, 126, 234, 0.4);
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.3s ease;
  position: fixed;
  bottom: 20px;
  right: 20px;
  z-index: 10000;

  &:hover {
    transform: scale(1.1);
    box-shadow: 0 6px 25px rgba(102, 126, 234, 0.6);
  }
`;

const ChatWindow = styled(motion.div)`
  position: fixed;
  bottom: 100px;
  right: 20px;
  width: 350px;
  height: 500px;
  background: rgba(255, 255, 255, 0.95);
  backdrop-filter: blur(16px);
  border-radius: 20px;
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.15);
  border: 1px solid rgba(255, 255, 255, 0.2);
  display: flex;
  flex-direction: column;
  overflow: hidden;
  z-index: 9999;
`;

const ChatHeader = styled.div`
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  padding: 15px 20px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  border-radius: 20px 20px 0 0;
`;

const ChatTitle = styled.h3`
  margin: 0;
  font-size: 16px;
  font-weight: 600;
`;

const CloseButton = styled.button`
  background: none;
  border: none;
  color: white;
  font-size: 18px;
  cursor: pointer;
  padding: 0;
  width: 24px;
  height: 24px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  transition: background-color 0.2s;

  &:hover {
    background: rgba(255, 255, 255, 0.2);
  }
`;

const ChatMessages = styled.div`
  flex: 1;
  padding: 15px;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 10px;

  &::-webkit-scrollbar {
    width: 6px;
  }
  &::-webkit-scrollbar-track {
    background: #f1f1f1;
    border-radius: 3px;
  }
  &::-webkit-scrollbar-thumb {
    background: #c1c1c1;
    border-radius: 3px;
  }
  &::-webkit-scrollbar-thumb:hover {
    background: #a8a8a8;
  }
`;

const MessageBubble = styled.div`
  max-width: 80%;
  padding: 10px 15px;
  border-radius: 18px;
  font-size: 14px;
  line-height: 1.4;
  word-wrap: break-word;

  ${props => props.isUser ? `
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    color: white;
    align-self: flex-end;
    border-bottom-right-radius: 5px;
  ` : `
    background: #f0f2f5;
    color: #1c1e21;
    align-self: flex-start;
    border-bottom-left-radius: 5px;
  `}
`;

const MessageTime = styled.div`
  font-size: 11px;
  color: ${props => props.isUser ? 'rgba(255, 255, 255, 0.7)' : '#65676b'};
  margin-top: 4px;
`;

const ChatInput = styled.div`
  padding: 15px;
  border-top: 1px solid #e4e6ea;
  background: white;
  display: flex;
  gap: 10px;
  align-items: center;
`;

const InputField = styled.input`
  flex: 1;
  padding: 10px 15px;
  border: 1px solid #e4e6ea;
  border-radius: 20px;
  font-size: 14px;
  outline: none;
  transition: border-color 0.2s;

  &:focus {
    border-color: #667eea;
  }

  &:disabled {
    background: #f8f9fa;
    color: #6c757d;
  }
`;

const SendButton = styled.button`
  width: 36px;
  height: 36px;
  border-radius: 50%;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border: none;
  color: white;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.2s;

  &:hover:not(:disabled) {
    transform: scale(1.1);
  }

  &:disabled {
    opacity: 0.5;
    cursor: not-allowed;
  }
`;

const LoadingIndicator = styled.div`
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 15px;
  background: #f0f2f5;
  border-radius: 18px;
  align-self: flex-start;
  border-bottom-left-radius: 5px;
  max-width: 80%;
`;

const Spinner = styled.div`
  width: 16px;
  height: 16px;
  border: 2px solid #e4e6ea;
  border-top: 2px solid #667eea;
  border-radius: 50%;
  animation: spin 1s linear infinite;

  @keyframes spin {
    0% { transform: rotate(0deg); }
    100% { transform: rotate(360deg); }
  }
`;

const ProfileChatbot = ({ selectedProfile }) => {
  const [isOpen, setIsOpen] = useState(false);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const messagesEndRef = useRef(null);
  const inputRef = useRef(null);

  // Welcome message when chat opens
  useEffect(() => {
    if (isOpen && messages.length === 0) {
      const welcomeMessage = {
        id: Date.now(),
        text: `Hello! I'm your AI assistant for Profile #${selectedProfile?.id || 'Unknown'}. I can help you with:\n\n• Profile information and analysis\n• Case details and investigation status\n• Data extraction and insights\n• General questions about the system\n\nHow can I help you today?`,
        isUser: false,
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
      };
      setMessages([welcomeMessage]);
    }
  }, [isOpen, selectedProfile]);

  // Auto-scroll to bottom when new messages arrive
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  // Focus input when chat opens
  useEffect(() => {
    if (isOpen) {
      setTimeout(() => {
        inputRef.current?.focus();
      }, 300);
    }
  }, [isOpen]);

  const handleSendMessage = async () => {
    if (!input.trim() || isLoading) return;

    const userMessage = {
      id: Date.now(),
      text: input.trim(),
      isUser: true,
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    };

    setMessages(prev => [...prev, userMessage]);
    setInput('');
    setIsLoading(true);

    try {
      // Simulate AI response based on user input
      const response = await generateAIResponse(input.trim());
      
      const aiMessage = {
        id: Date.now() + 1,
        text: response,
        isUser: false,
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
      };

      setMessages(prev => [...prev, aiMessage]);
    } catch (error) {
      console.error('Error generating response:', error);
      const errorMessage = {
        id: Date.now() + 1,
        text: 'Sorry, I encountered an error. Please try again.',
        isUser: false,
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
      };
      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
    }
  };

  const generateAIResponse = async (userInput) => {
    // Simulate API delay
    await new Promise(resolve => setTimeout(resolve, 1000 + Math.random() * 2000));

    const input = userInput.toLowerCase();
    
    // Profile-specific responses
    if (input.includes('profile') || input.includes('case')) {
      if (selectedProfile) {
        return `Profile #${selectedProfile.id} Details:\n\n• Case ID: ${selectedProfile.case_id || 'N/A'}\n• Fraud Type: ${selectedProfile.fraud_type || 'N/A'}\n• Estimated Loss: ${selectedProfile.estimated_loss_amount ? `₹${selectedProfile.estimated_loss_amount.toLocaleString()}` : 'N/A'}\n• Victims: ${selectedProfile.victim_count || 'N/A'}\n• Status: ${selectedProfile.case_status || 'N/A'}\n• Investigation Officer: ${selectedProfile.investigation_officer || 'N/A'}`;
      }
      return "I don't have access to profile information at the moment. Please select a profile first.";
    }

    // Banking information
    if (input.includes('bank') || input.includes('account') || input.includes('merchant')) {
      if (selectedProfile?.merchant_info) {
        const bankInfo = selectedProfile.merchant_info;
        return `Banking Information:\n\n• Bank: ${bankInfo.bank_name || 'N/A'}\n• Account Number: ${bankInfo.account_number_1 || 'N/A'}\n• IFSC Code: ${bankInfo.ifsc_code || 'N/A'}\n• Mobile: ${bankInfo.mobile_number_registered || 'N/A'}\n• Email: ${bankInfo.email_id_registered || 'N/A'}\n• Account Creation: ${bankInfo.date_of_account_creation || 'N/A'}`;
      }
      return "Banking information is not available for this profile.";
    }

    // Telecom/Platform information
    if (input.includes('phone') || input.includes('mobile') || input.includes('sim') || input.includes('platform')) {
      if (selectedProfile?.platform_info) {
        const platformInfo = selectedProfile.platform_info;
        return `Platform Information:\n\n• Mobile Number: ${platformInfo.mobile_number_registered || 'N/A'}\n• Platform: ${platformInfo.platform || 'N/A'}\n• SIM Holder: ${platformInfo.sim_holder_name || 'N/A'}\n• Service Provider: ${platformInfo.service_provider_name || 'N/A'}\n• Activation Date: ${platformInfo.date_of_activation || 'N/A'}\n• Location: ${platformInfo.login_location || 'N/A'}`;
      }
      return "Platform information is not available for this profile.";
    }

    // Investigation details
    if (input.includes('investigation') || input.includes('officer') || input.includes('status')) {
      return `Investigation Details:\n\n• Investigation Date: ${selectedProfile?.investigation_date || 'N/A'}\n• Case Status: ${selectedProfile?.case_status || 'N/A'}\n• Investigation Officer: ${selectedProfile?.investigation_officer || 'N/A'}\n• Modus Operandi: ${selectedProfile?.modus_operandi || 'N/A'}`;
    }

    // General help
    if (input.includes('help') || input.includes('what can you do')) {
      return `I can help you with:\n\n• Profile information and case details\n• Banking and account information\n• Telecom and platform data\n• Investigation status and officer details\n• Data analysis and insights\n\nJust ask me about any specific aspect of the selected profile!`;
    }

    // Default response
    return "I understand you're asking about the profile. Could you please be more specific? I can help with profile details, banking information, platform data, investigation status, or general questions about the system.";
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSendMessage();
    }
  };

  const toggleChat = () => {
    setIsOpen(!isOpen);
  };

  // Use Portal to render directly to document.body
  return createPortal(
    <ChatbotContainer>
      <AnimatePresence>
        {isOpen && (
          <ChatWindow
            initial={{ opacity: 0, scale: 0.8, y: 20 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.8, y: 20 }}
            transition={{ duration: 0.3, ease: "easeOut" }}
          >
            <ChatHeader>
              <ChatTitle>Profile Assistant</ChatTitle>
              <CloseButton onClick={toggleChat}>×</CloseButton>
            </ChatHeader>

            <ChatMessages>
              {messages.map((message) => (
                <MessageBubble key={message.id} isUser={message.isUser}>
                  <div style={{ whiteSpace: 'pre-line' }}>{message.text}</div>
                  <MessageTime isUser={message.isUser}>{message.timestamp}</MessageTime>
                </MessageBubble>
              ))}
              
              {isLoading && (
                <LoadingIndicator>
                  <Spinner />
                  <span>AI is thinking...</span>
                </LoadingIndicator>
              )}
              
              <div ref={messagesEndRef} />
            </ChatMessages>

            <ChatInput>
              <InputField
                ref={inputRef}
                type="text"
                placeholder="Type your message..."
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyPress={handleKeyPress}
                disabled={isLoading}
              />
              <SendButton
                onClick={handleSendMessage}
                disabled={!input.trim() || isLoading}
              >
                ➤
              </SendButton>
            </ChatInput>
          </ChatWindow>
        )}
      </AnimatePresence>

      <ChatToggleButton
        onClick={toggleChat}
        whileHover={{ scale: 1.1 }}
        whileTap={{ scale: 0.9 }}
        initial={{ scale: 0 }}
        animate={{ scale: 1 }}
        transition={{ delay: 0.5, type: "spring", stiffness: 260, damping: 20 }}
      >
        {isOpen ? '×' : '💬'}
      </ChatToggleButton>
    </ChatbotContainer>,
    document.body
  );
};

export default ProfileChatbot; 