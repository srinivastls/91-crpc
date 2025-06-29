import React, { useState, useRef, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';


const AIChatPage = () => {
  const navigate = useNavigate();
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [decoyData, setDecoyData] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [apiStatus, setApiStatus] = useState('checking'); // 'checking', 'connected', 'error'
  const [chatActive, setChatActive] = useState(false);
  const chatEndRef = useRef(null);

  // API base URL
  const API_BASE_URL = 'http://127.0.0.1:8000';

  // Quick test responses for AI chat (from simple_chat_test.py)


  // Phone number for chat (from simple_chat_test.py)
  const phoneNumber = "+919910022011";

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
      initializeAIChat();
    }
  }, [apiStatus, chatActive, isLoading]);

  // Auto-start chat on page load
  useEffect(() => {
    // Start chat automatically after a short delay to ensure API is ready
    const timer = setTimeout(() => {
      if (!chatActive && !isLoading) {
        initializeAIChat();
      }
    }, 1000);

    return () => clearTimeout(timer);
  }, []); // Run only once on component mount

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
      console.log('Checking API health...');
      const response = await fetch(`${API_BASE_URL}/health`);
      console.log('API health response:', response);
      if (response.ok) {
        const data = await response.json();
        console.log('API health data:', data);
        setApiStatus('connected');
      } else {
        console.error('API health check failed:', response.status, response.statusText);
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

  // Initialize AI chat with decoy number (using simple_chat API)
  const initializeAIChat = async () => {
    try {
      console.log('Starting AI chat with phone number:', phoneNumber);
      setIsLoading(true);
      const response = await fetch(`${API_BASE_URL}/api/chat/start`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ phone_number: phoneNumber }),
      });

      console.log('Start chat response:', response);
      if (response.ok) {
        const data = await response.json();
        console.log('Start chat data:', data);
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
        const errorText = await response.text();
        console.error('Failed to start AI chat:', response.status, errorText);
        alert(`Failed to start chat: ${response.status} - ${errorText}`);
      }
    } catch (error) {
      console.error('Error starting AI chat:', error);
      alert(`Error starting chat: ${error.message}`);
    } finally {
      setIsLoading(false);
    }
  };

  // Send quick test response (using simple_chat API)
  const sendQuickTestResponse = async (responseText) => {
    if (!chatActive) {
      alert('Please start AI chat first');
      return;
    }

    await sendMessage(responseText);
  };

  // Send message function (using simple_chat API)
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
      console.log('Sending message:', messageText);
      console.log('Request body:', { phone_number: phoneNumber, response_message: messageText });
      
      // Use the simple_chat API endpoint
      const response = await fetch(`${API_BASE_URL}/api/chat/respond`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ 
          phone_number: phoneNumber,
          response_message: messageText 
        }),
      });

      console.log('Send message response:', response);
      if (response.ok) {
        const data = await response.json();
        console.log('Send message data:', data);
        if (data.ai_reply) {
          const aiMessage = {
            sender: 'bot',
            text: data.ai_reply,
            timestamp: new Date().toLocaleString()
          };
          setMessages(prev => [...prev, aiMessage]);
        }

        // Check if chat completed
        if (data.status === 'completed') {
          console.log('Chat completed!');
          setChatActive(false);
        }
      } else {
        const errorText = await response.text();
        console.error('Failed to get AI response:', response.status, errorText);
        // Add error message
        setMessages(prev => [...prev, {
          sender: 'bot',
          text: `Error: ${response.status} - ${errorText}`,
          timestamp: new Date().toLocaleString()
        }]);
      }
    } catch (error) {
      console.error('Error sending message:', error);
      setMessages(prev => [...prev, {
        sender: 'bot',
        text: `Error: ${error.message}`,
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
    <div className="min-h-screen w-full py-8 px-2 bg-gradient-to-br from-green-50 to-blue-50">
      <div className="w-full max-w-6xl mx-auto">
        <div className="bg-white rounded-xl shadow-lg p-8 flex flex-col" style={{ minHeight: 600 }}>
          {/* Header */}
         
          <div className="flex items-center justify-between mb-6">
            <div>
              <h1 className="text-3xl font-bold text-green-700">🤖 AI Chat Assistant</h1>
              <p className="text-gray-600 mt-1">Dynamic AI conversations with unlimited message length</p>
            </div>
            
          </div>

          {/* Phone Number Info */}
          <div className="mb-4 p-4 bg-blue-50 rounded-lg">
            <div className="text-sm text-gray-600">
              <span className="font-semibold">Phone Number: </span>
              <span className="font-mono text-red-600">{phoneNumber}</span>
            </div>
          </div>

          {/* API Status Info */}
          {apiStatus === 'error' && (
            <div className="mb-4 p-4 bg-red-50 border border-red-200 rounded-lg">
              <p className="text-red-700 text-sm">
                ❌ Cannot connect to API. Make sure the backend server is running on port 8000.
              </p>
            </div>
          )}

          {/* Start Chat Button */}
          {!chatActive && (
            <div className="mb-6 text-center">
              <div className="flex items-center justify-center space-x-2 text-gray-600">
                <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-green-700"></div>
                <span>Starting chat automatically...</span>
              </div>
              <p className="text-gray-600 mt-2">Chat will begin in a moment</p>
            </div>
          )}

         

          {/* Chat Messages */}
          <div className="flex-1 overflow-y-auto mb-6 space-y-3 border rounded-lg p-4 bg-gray-50" style={{ minHeight: 400 }}>
            {messages.map((msg, idx) => {
              return (
                <div key={idx} className={`flex ${msg.sender === 'user' ? 'justify-end' : 'justify-start'}`}>
                  <div className={`px-4 py-3 rounded-lg max-w-md ${msg.sender === 'user' ? 'bg-green-100 text-right' : 'bg-white border shadow-sm text-left'}`}>
                    <div className="text-sm font-semibold mb-2">
                      {msg.sender === 'user' ? '👤 You' : '🤖 AI'}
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
                    <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-green-700"></div>
                    <span className="text-sm text-gray-600">AI is thinking...</span>
                  </div>
                </div>
              </div>
            )}
            <div ref={chatEndRef} />
          </div>

          {/* Input and Controls */}
          <div className="space-y-4">
            <div className="flex gap-3">
              <input
                type="text"
                className="flex-1 px-4 py-3 rounded-lg border border-gray-300 focus:outline-none focus:ring-2 focus:ring-green-400"
                placeholder={isLoading ? "Please wait..." : "Type your message..."}
                value={input}
                onChange={e => setInput(e.target.value)}
                onKeyDown={handleKeyDown}
                disabled={isLoading || !chatActive}
              />
              <button
                onClick={handleSend}
                disabled={isLoading || input.trim() === '' || !chatActive}
                className="px-6 py-3 rounded-lg bg-green-700 text-white font-bold hover:bg-green-800 transition disabled:opacity-50 disabled:cursor-not-allowed"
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

export default AIChatPage; 