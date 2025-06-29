import React, { useState, useRef, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';

const MemberChatPage = () => {
  const navigate = useNavigate();
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [apiStatus, setApiStatus] = useState('checking'); // 'checking', 'connected', 'error'
  const [chatActive, setChatActive] = useState(false);
  const [conversationSummary, setConversationSummary] = useState(null);
  const [showSummary, setShowSummary] = useState(false);
  const [currentPersonType, setCurrentPersonType] = useState('unknown');
  const [currentConfidence, setCurrentConfidence] = useState(0.0);
  const [extractedInfo, setExtractedInfo] = useState({});
  const [suspiciousIndicators, setSuspiciousIndicators] = useState([]);
  const chatEndRef = useRef(null);

  // API base URL
  const API_BASE_URL = 'http://127.0.0.1:8000';

  // Member chat test messages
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

  // Auto-start chat when API is connected
  useEffect(() => {
    if (apiStatus === 'connected' && !chatActive && !isLoading) {
      startMemberChat();
    }
  }, [apiStatus, chatActive, isLoading]);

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

  // Start member chat conversation
  const startMemberChat = async () => {
    try {
      setIsLoading(true);
      
      // Hardcoded starting message from agent
      const openingMessage = {
        sender: 'bot',
        text: "Hi! I saw your number in the group members of Work From Home-Hiring Now!",
        timestamp: new Date().toLocaleString(),
        metadata: {
          personType: 'unknown',
          confidence: 0.0,
          reasoning: 'Initial conversation start',
          extractedInfo: {},
          suspiciousIndicators: [],
          conversationLength: 1
        }
      };
      
      setMessages([openingMessage]);
      setChatActive(true);
      
      // Update person profile with initial data
      updatePersonProfile({
        person_type: 'unknown',
        confidence: 0.0,
        reasoning: 'Initial conversation start',
        extracted_info: {},
        suspicious_indicators: [],
        conversation_length: 1
      });
      
    } catch (error) {
      console.error('Error starting member chat:', error);
    } finally {
      setIsLoading(false);
    }
  };

  // Update person profile from response
  const updatePersonProfile = (data) => {
    setCurrentPersonType(data.person_type || 'unknown');
    setCurrentConfidence(data.confidence || 0.0);
    if (data.extracted_info) {
      setExtractedInfo(prev => ({ ...prev, ...data.extracted_info }));
    }
    if (data.suspicious_indicators) {
      setSuspiciousIndicators(prev => [...new Set([...prev, ...data.suspicious_indicators])]);
    }
  };

  // Send member chat test message
  const sendMemberChatTest = async (testMessage) => {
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
        updatePersonProfile(data);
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

  const handleSend = () => {
    sendMemberChatMessage(input);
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
    setConversationSummary(null);
    setShowSummary(false);
    setCurrentPersonType('unknown');
    setCurrentConfidence(0.0);
    setExtractedInfo({});
    setSuspiciousIndicators([]);
  };

  // Get person type color
  const getPersonTypeColor = (personType) => {
    switch (personType) {
      case 'scammer': return 'text-red-600 bg-red-100';
      case 'victim': return 'text-orange-600 bg-orange-100';
      case 'normal_person': return 'text-green-600 bg-green-100';
      default: return 'text-gray-600 bg-gray-100';
    }
  };

  return (
    <div className="min-h-screen w-full py-8 px-2 bg-gradient-to-br from-blue-50 to-purple-50">
      <div className="w-full max-w-6xl mx-auto">
        
        <div className="bg-white rounded-xl shadow-lg p-8 flex flex-col" style={{ minHeight: 600 }}>
          {/* Header */}
          <div className="flex items-center justify-between mb-6">
            <div>
              <h1 className="text-3xl font-bold text-purple-700">🧪 Member Chat Analysis</h1>
              <p className="text-gray-600 mt-1">Advanced scammer detection and person classification system</p>
            </div>
            
          </div>

         

          

          {/* Auto-start Status */}
          {!chatActive && apiStatus === 'connected' && (
            <div className="mb-6 text-center">
              <div className="flex items-center justify-center space-x-2 text-gray-600">
                <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-purple-700"></div>
                <span>Starting chat automatically...</span>
              </div>
            </div>
          )}

          

          {/* Chat Messages */}
          <div className="flex-1 overflow-y-auto mb-6 space-y-3 border rounded-lg p-4 bg-gray-50" style={{ minHeight: 400 }}>
            {messages.length === 0 && (
              <div className="text-center text-gray-500 py-12">
                <div className="text-4xl mb-4">🔍</div>
                <div className="text-lg font-semibold">Ready to Start Analysis</div>
                <div className="text-sm">Click "Start Member Chat Analysis" to begin testing</div>
              </div>
            )}
            {messages.map((msg, idx) => {
              return (
                <div key={idx} className={`flex ${msg.sender === 'user' ? 'justify-end' : 'justify-start'}`}>
                  <div className={`px-4 py-3 rounded-lg max-w-md ${msg.sender === 'user' ? 'bg-purple-100 text-right' : 'bg-white border shadow-sm text-left'}`}>
                    <div className="text-sm font-semibold mb-2">
                      {msg.sender === 'user' ? '👤 You' : '🤖 Agent'}
                    </div>
                    <div className="text-gray-800">{msg.text}</div>
                    <div className="text-xs text-gray-500 mt-2">{msg.timestamp}</div>
                    
                  
                  </div>
                </div>
              );
            })}
            {isLoading && (
              <div className="flex justify-start">
                <div className="px-4 py-3 rounded-lg bg-white border shadow-sm">
                  <div className="flex items-center space-x-2">
                    <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-purple-700"></div>
                    <span className="text-sm text-gray-600">Typing...</span>
                  </div>
                </div>
              </div>
            )}
            <div ref={chatEndRef} />
          </div>

          {/* Conversation Summary Modal */}
          {showSummary && conversationSummary && (
            <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
              <div className="bg-white p-6 rounded-lg max-w-2xl w-full mx-4 max-h-96 overflow-y-auto">
                <button
                  onClick={() => setShowSummary(false)}
                  className="mt-4 px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700"
                >
                  Close
                </button>
              </div>
            </div>
          )}

          {/* Input and Controls */}
          <div className="space-y-4">
            <div className="flex gap-3">
              <input
                type="text"
                className="flex-1 px-4 py-3 rounded-lg border border-gray-300 focus:outline-none focus:ring-2 focus:ring-purple-400"
                placeholder={isLoading ? "Please wait..." : "Type your message..."}
                value={input}
                onChange={e => setInput(e.target.value)}
                onKeyDown={handleKeyDown}
                disabled={isLoading || !chatActive}
              />
              <button
                onClick={handleSend}
                disabled={isLoading || input.trim() === '' || !chatActive}
                className="px-6 py-3 rounded-lg bg-purple-700 text-white font-bold hover:bg-purple-800 transition disabled:opacity-50 disabled:cursor-not-allowed"
              >
                Send
              </button>
            </div>
            
            <div className="flex gap-3 flex-wrap">
              <button
                onClick={handleExportChat}
                className="px-6 py-2 rounded-lg bg-red-600 text-white font-bold hover:bg-red-700 transition"
              >
                📄 Export Chat
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default MemberChatPage; 