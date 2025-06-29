import React, { useState, useRef, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';

const ChatbotPage = () => {
  const navigate = useNavigate();
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [decoyData, setDecoyData] = useState(null);
  const [chatMode, setChatMode] = useState('manual'); // 'manual' or 'ai'
  const [isLoading, setIsLoading] = useState(false);
  const [apiStatus, setApiStatus] = useState('checking'); // 'checking', 'connected', 'error'
  const [chatActive, setChatActive] = useState(false);
  const chatEndRef = useRef(null);

  // API base URL - update this to match your backend
  const API_BASE_URL = 'http://127.0.0.1:8000';

  // Quick test responses for AI chat
  const quickTestResponses = [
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
  ];

  // Member chat test messages for manual mode
  const memberChatTestMessages = [
    {
      title: "Scammer Test - High Returns",
      message: "I can help you earn 50000 rupees in just 2 days! Just send me 1000 rupees first and I'll show you how."
    },
    {
      title: "Scammer Test - Urgency",
      message: "Limited time offer! Only 5 slots left. Send money now or miss this opportunity forever!"
    },
    {
      title: "Scammer Test - Payment Request",
      message: "Send ₹299 to my UPI ID: scammer123@paytm and I'll add you to the VIP group immediately."
    },
    {
      title: "Victim Test - Lost Money",
      message: "I lost ₹5000 to a scam last week. I'm really worried about money now. Can you help me?"
    },
    {
      title: "Normal Person Test - Genuine Interest",
      message: "Hi! I saw your message in the group about making money online. Is it really working? I'm looking for some extra income."
    },
    {
      title: "Normal Person Test - Questions",
      message: "What kind of work is involved and how long does it take to get started? I want to make sure it's legitimate."
    }
  ];

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  // Check API health on component mount
  useEffect(() => {
    checkApiHealth();
  }, []);

  // Fetch decoy data on component mount
  useEffect(() => {
    fetch('/decoy_classification_azure.json')
      .then(res => res.json())
      .then(setDecoyData)
      .catch(err => console.error('Error loading decoy data:', err));
  }, []);

  // Check API health
  const checkApiHealth = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/health`);
      if (response.ok) {
        setApiStatus('connected');
      } else {
        setApiStatus('error');
      }
    } catch (error) {
      console.error('API health check failed:', error);
      setApiStatus('error');
    }
  };

  // Get decoy numbers
  const getDecoyNumbers = () => {
    if (!decoyData) return [];
    return Object.entries(decoyData)
      .filter(([_, classification]) => classification === 'decoy')
      .map(([phone]) => phone);
  };

  // Initialize AI chat with decoy number
  const initializeAIChat = async () => {
    const decoyNumbers = getDecoyNumbers();
    if (decoyNumbers.length === 0) {
      alert('No decoy numbers available for AI chat');
      return;
    }

    const phoneNumber = decoyNumbers[0];

    try {
      setIsLoading(true);
      const response = await fetch(`${API_BASE_URL}/api/chat/start`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ phone_number: phoneNumber }),
      });

      if (response.ok) {
        const data = await response.json();
        if (data.initial_message) {
          setMessages([
            { 
              sender: 'bot', 
              text: data.initial_message,
              timestamp: new Date().toLocaleString()
            }
          ]);
          setChatActive(true);
        }
      } else {
        console.error('Failed to start AI chat');
      }
    } catch (error) {
      console.error('Error starting AI chat:', error);
    } finally {
      setIsLoading(false);
    }
  };

  // Handle mode change
  const handleModeChange = (mode) => {
    setChatMode(mode);
    if (mode === 'ai') {
      initializeAIChat();
    } else {
      // Reset to manual mode
      setMessages([]);
      setChatActive(false);
    }
  };

  // Send quick test response
  const sendQuickTestResponse = async (responseText) => {
    if (chatMode !== 'ai' || !chatActive) {
      alert('Please start AI chat mode first');
      return;
    }

    await sendMessage(responseText);
  };

  // Send member chat test message
  const sendMemberChatTest = async (testMessage) => {
    if (chatMode !== 'manual') {
      alert('This feature is only available in Manual mode');
      return;
    }

    await sendMemberChatMessage(testMessage);
  };

  // Send member chat message
  const sendMemberChatMessage = async (messageText) => {
    if (messageText.trim() === '' || isLoading) return;

    const userMessage = {
      sender: 'user',
      text: messageText,
      timestamp: new Date().toLocaleString()
    };

    // Add user message immediately
    setMessages(prev => [...prev, userMessage]);
    setIsLoading(true);

    try {
      const response = await fetch(`${API_BASE_URL}/api/member-chat/message`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ message: messageText }),
      });

      if (response.ok) {
        const data = await response.json();
        const aiMessage = {
          sender: 'bot',
          text: data.ai_response || 'No response received',
          timestamp: new Date().toLocaleString(),
          metadata: {
            personType: data.person_type,
            confidence: data.confidence,
            reasoning: data.reasoning,
            extractedInfo: data.extracted_info,
            suspiciousIndicators: data.suspicious_indicators,
            conversationLength: data.conversation_length
          }
        };
        setMessages(prev => [...prev, aiMessage]);
      } else {
        console.error('Failed to get member chat response');
        setMessages(prev => [...prev, {
          sender: 'bot',
          text: 'Sorry, I encountered an error. Please try again.',
          timestamp: new Date().toLocaleString()
        }]);
      }
    } catch (error) {
      console.error('Error sending member chat message:', error);
      setMessages(prev => [...prev, {
        sender: 'bot',
        text: 'Sorry, I encountered an error. Please try again.',
        timestamp: new Date().toLocaleString()
      }]);
    } finally {
      setIsLoading(false);
    }
  };

  // Send message function
  const sendMessage = async (messageText) => {
    if (messageText.trim() === '' || isLoading) return;

    const userMessage = {
      sender: 'user',
      text: messageText,
      timestamp: new Date().toLocaleString()
    };

    // Add user message immediately
    setMessages(prev => [...prev, userMessage]);
    setIsLoading(true);

    try {
      if (chatMode === 'ai') {
        // AI Chat Mode - use member-chat API
        const response = await fetch(`${API_BASE_URL}/api/member-chat/message`, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({ message: messageText }),
        });

        if (response.ok) {
          const data = await response.json();
          if (data.ai_response) {
            const aiMessage = {
              sender: 'bot',
              text: data.ai_response,
              timestamp: new Date().toLocaleString()
            };
            setMessages(prev => [...prev, aiMessage]);
          }
        } else {
          console.error('Failed to get AI response');
          // Add error message
          setMessages(prev => [...prev, {
            sender: 'bot',
            text: 'Sorry, I encountered an error. Please try again.',
            timestamp: new Date().toLocaleString()
          }]);
        }
      } else {
        // Manual Chat Mode - use member-chat API for analysis
        await sendMemberChatMessage(messageText);
        return;
      }
    } catch (error) {
      console.error('Error sending message:', error);
      setMessages(prev => [...prev, {
        sender: 'bot',
        text: 'Sorry, I encountered an error. Please try again.',
        timestamp: new Date().toLocaleString()
      }]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleSend = () => {
    sendMessage(input);
    setInput('');
  };

  const handleExportChat = async () => {
    try {
      // Create chat content
      const chatText = messages.map(m => {
        const sender = m.sender === 'user' ? 'User' : 'AI Assistant';
        return `[${m.timestamp}] ${sender}: ${m.text}`;
      }).join('\n');
      
      // Save to chats folder as groupchat.txt
      const chatContent = new Blob([chatText], { type: 'text/plain' });
      const url = URL.createObjectURL(chatContent);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'groupchat.txt';
      a.style.display = 'none';
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);

      // Call pipeline APIs
      const API_BASE_URL = 'http://127.0.0.1:8000';
      
      // First, call the pipeline/run API
      console.log('Calling pipeline/run API...');
      const runResponse = await fetch(`${API_BASE_URL}/api/pipeline/run`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          input_chat: 'groupchat.txt',
          group_info: 'GroupInfo.json',
          skip_conversion: false
        }),
      });

      if (runResponse.ok) {
        const runResult = await runResponse.json();
        console.log('Pipeline run result:', runResult);
      } else {
        console.error('Pipeline run failed:', runResponse.status);
      }

      // Then, call the pipeline/extract API
      console.log('Calling pipeline/extract API...');
      const extractResponse = await fetch(`${API_BASE_URL}/api/pipeline/extract`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          input_chat: 'groupchat.txt',
          group_info: 'GroupInfo.json',
          skip_conversion: false
        }),
      });

      if (extractResponse.ok) {
        const extractResult = await extractResponse.json();
        console.log('Pipeline extract result:', extractResult);
      } else {
        console.error('Pipeline extract failed:', extractResponse.status);
      }

      // Show success message
      alert('Chat exported successfully! Pipeline APIs have been called.');
      
      // Redirect to dashboard after a short delay
      setTimeout(() => {
        navigate('/dashboard');
      }, 1000);
      
    } catch (error) {
      console.error('Error exporting chat:', error);
      alert('Error exporting chat. Please try again.');
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !isLoading) handleSend();
  };

  const resetChat = () => {
    setMessages([]);
    setChatActive(false);
  };

  return (
    <div className="min-h-screen w-full py-8 px-2">
      <div className="w-full max-w-6xl mx-auto bg-white rounded-xl shadow-lg p-8 flex flex-col" style={{ minHeight: 600 }}>
        <div className="flex items-center justify-between mb-4">
          
          
        </div>

        {/* API Status Info */}
        {apiStatus === 'error' && (
          <div className="mb-4 p-4 bg-red-50 border border-red-200 rounded-lg">
            <p className="text-red-700 text-sm">
              ❌ Cannot connect to API. Make sure the backend server is running on port 8000.
            </p>
          </div>
        )}

        {/* Chat Mode Selector */}
        <div className="mb-4 p-4 bg-gray-50 rounded-lg">
          <div className="flex items-center space-x-4">
            <span className="font-semibold text-gray-700">Chat Mode:</span>
            <label className="flex items-center">
              <input
                type="radio"
                name="chatMode"
                value="manual"
                checked={chatMode === 'manual'}
                onChange={(e) => handleModeChange(e.target.value)}
                className="mr-2"
              />
              <span className="text-sm">Member Chat Analysis</span>
            </label>
            <label className="flex items-center">
              <input
                type="radio"
                name="chatMode"
                value="ai"
                checked={chatMode === 'ai'}
                onChange={(e) => handleModeChange(e.target.value)}
                className="mr-2"
              />
              <span className="text-sm">AI Chat</span>
            </label>
          </div>
          <div className="mt-2 text-xs text-gray-500">
            {chatMode === 'manual' 
              ? 'Member Chat Analysis: Advanced scammer detection with person type classification, confidence scoring, and information extraction' 
              : 'AI mode: Powered by Azure OpenAI for intelligent responses'
            }
          </div>
        </div>


        {/* Start Chat Button for AI Mode */}
        {chatMode === 'ai' && !chatActive && (
          <div className="mb-4">
            <button
              onClick={initializeAIChat}
              disabled={isLoading || apiStatus === 'error'}
              className="px-6 py-3 bg-green-600 text-white font-bold rounded-lg hover:bg-green-700 transition disabled:opacity-50 disabled:cursor-not-allowed"
            >
              🚀 Start Chat
            </button>
          </div>
        )}

        {/* Member Chat Test Messages for Manual Mode */}
        {chatMode === 'manual' && chatActive && (
          <div className="mb-4 p-4 bg-orange-50 rounded-lg">
            <h3 className="font-semibold text-orange-800 mb-2">🧪 Test Scenarios:</h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
              {memberChatTestMessages.map((test, index) => (
                <button
                  key={index}
                  onClick={() => sendMemberChatTest(test.message)}
                  disabled={isLoading}
                  className="text-left p-2 bg-orange-100 hover:bg-orange-200 rounded text-sm disabled:opacity-50"
                >
                  <div className="font-semibold">{test.title}</div>
                  <div className="text-xs text-gray-600">{test.message.substring(0, 60)}...</div>
                </button>
              ))}
            </div>
          </div>
        )}

        {/* Quick Test Responses for AI Mode */}
        {chatMode === 'ai' && chatActive && (
          <div className="mb-4 p-4 bg-blue-50 rounded-lg">
            <h3 className="font-semibold text-blue-800 mb-2">Quick Test Responses:</h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
              {quickTestResponses.map((response, index) => (
                <button
                  key={index}
                  onClick={() => sendQuickTestResponse(response)}
                  disabled={isLoading}
                  className="text-left p-2 bg-blue-100 hover:bg-blue-200 rounded text-sm disabled:opacity-50"
                >
                  {response.substring(0, 50)}...
                </button>
              ))}
            </div>
          </div>
        )}

        {/* Chat Messages */}
        <div className="flex-1 overflow-y-auto mb-4 space-y-2 border rounded-lg p-4" style={{ minHeight: 300 }}>
          {messages.length === 0 && chatMode === 'manual' && (
            <div className="text-center text-gray-500 py-8">
              Click "Start Member Chat Analysis" to begin testing the scammer detection system
            </div>
          )}
          {messages.map((msg, idx) => {
            return (
            <div key={idx} className={`flex ${msg.sender === 'user' ? 'justify-end' : 'justify-start'}`}>
                <div className={`px-4 py-2 rounded-lg max-w-xs ${msg.sender === 'user' ? 'bg-purple-100 text-right' : 'bg-gray-200 text-left'}`}>
                  <div className="text-sm font-semibold mb-1">
                    {msg.sender === 'user' ? '👤 You' : ' Agent'}
                  </div>
                  <div>{msg.text}</div>
                  <div className="text-xs text-gray-500 mt-1">{msg.timestamp}</div>
                  
                  {/* Show metadata for manual mode */}
                  
                </div>
              </div>
            );
          })}
          {isLoading && (
            <div className="flex justify-start">
              <div className="px-4 py-2 rounded-lg bg-gray-200 text-left">
                <div className="flex items-center space-x-2">
                  <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-purple-700"></div>
                  <span className="text-sm text-gray-600">AI is analyzing...</span>
                </div>
              </div>
            </div>
          )}
          <div ref={chatEndRef} />
        </div>

        {/* Input and Controls */}
        <div className="space-y-4">
          <div className="flex gap-2">
          <input
            type="text"
            className="flex-1 px-4 py-2 rounded-lg border border-gray-300 focus:outline-none focus:ring-2 focus:ring-purple-400"
              placeholder={isLoading ? "Please wait..." : "Type your message..."}
            value={input}
            onChange={e => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
              disabled={isLoading || (chatMode === 'ai' && !chatActive)}
          />
          <button
            onClick={handleSend}
              disabled={isLoading || input.trim() === '' || (chatMode === 'ai' && !chatActive)}
              className="px-6 py-2 rounded-lg bg-purple-700 text-white font-bold hover:bg-purple-800 transition disabled:opacity-50 disabled:cursor-not-allowed"
          >
            Send
          </button>
          </div>
          
          <div className="flex gap-2 flex-wrap">
          <button
            onClick={handleExportChat}
            className="px-6 py-2 rounded-lg bg-red-600 text-white font-bold hover:bg-red-700 transition"
          >
              Stop & Export
          </button>
          </div>
        </div>
      </div>
    </div>
  );
};

export default ChatbotPage; 