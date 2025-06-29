import React from 'react';
import { useNavigate } from 'react-router-dom';

const ChatLandingPage = () => {
  const navigate = useNavigate();

  const features = [
    {
      icon: '🧪',
      title: 'Member Chat Analysis',
      description: 'Advanced scammer detection with real-time person classification',
      color: 'purple',
      path: '/member-chat'
    },
    {
      icon: '🤖',
      title: 'AI Chat Assistant',
      description: 'Dynamic conversations with unlimited message length',
      color: 'green',
      path: '/ai-chat'
    },
    {
      icon: '📊',
      title: 'Chat Dashboard',
      description: 'Overview and management of all chat functionalities',
      color: 'blue',
      path: '/chat-dashboard'
    }
  ];

  const getColorClasses = (color) => {
    const colorMap = {
      purple: {
        bg: 'bg-purple-50',
        border: 'border-purple-200',
        text: 'text-purple-700',
        button: 'bg-purple-600 hover:bg-purple-700'
      },
      green: {
        bg: 'bg-green-50',
        border: 'border-green-200',
        text: 'text-green-700',
        button: 'bg-green-600 hover:bg-green-700'
      },
      blue: {
        bg: 'bg-blue-50',
        border: 'border-blue-200',
        text: 'text-blue-700',
        button: 'bg-blue-600 hover:bg-blue-700'
      }
    };
    return colorMap[color] || colorMap.purple;
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 via-purple-50 to-green-50 py-12 px-4">
      <div className="max-w-6xl mx-auto">
        {/* Header */}
        <div className="text-center mb-12">
          <h1 className="text-5xl font-bold text-gray-800 mb-4">
            💬 Chat System
          </h1>
          <p className="text-xl text-gray-600 max-w-3xl mx-auto">
            Welcome to our advanced AI-powered chat system. Choose from different chat modes 
            to test various functionalities including scammer detection and dynamic conversations.
          </p>
        </div>

        {/* Features Grid */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-8 mb-12">
          {features.map((feature, index) => {
            const colors = getColorClasses(feature.color);
            return (
              <div
                key={index}
                className={`${colors.bg} ${colors.border} border-2 rounded-xl p-8 text-center transition-all duration-300 hover:scale-105 cursor-pointer`}
                onClick={() => navigate(feature.path)}
              >
                <div className="text-4xl mb-4">{feature.icon}</div>
                <h3 className={`text-xl font-bold ${colors.text} mb-3`}>
                  {feature.title}
                </h3>
                <p className="text-gray-600 mb-6">
                  {feature.description}
                </p>
                <button
                  className={`w-full py-3 px-6 text-white font-bold rounded-lg transition-colors ${colors.button}`}
                >
                  Get Started
                </button>
              </div>
            );
          })}
        </div>

        {/* Quick Stats */}
        <div className="bg-white rounded-xl shadow-lg p-8 mb-12">
          <h2 className="text-2xl font-bold text-gray-800 mb-6 text-center">System Overview</h2>
          <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
            <div className="text-center">
              <div className="text-3xl font-bold text-purple-600">2</div>
              <div className="text-gray-600">Chat Modes</div>
            </div>
            <div className="text-center">
              <div className="text-3xl font-bold text-green-600">∞</div>
              <div className="text-gray-600">Message Limit</div>
            </div>
            <div className="text-center">
              <div className="text-3xl font-bold text-blue-600">100%</div>
              <div className="text-gray-600">AI Powered</div>
            </div>
            <div className="text-center">
              <div className="text-3xl font-bold text-orange-600">24/7</div>
              <div className="text-gray-600">Available</div>
            </div>
          </div>
        </div>

        {/* Navigation Buttons */}
        <div className="text-center">
          <div className="flex flex-wrap gap-4 justify-center">
            <button
              onClick={() => navigate('/dashboard')}
              className="px-8 py-3 bg-gray-600 text-white font-bold rounded-lg hover:bg-gray-700 transition"
            >
              ← Back to Main Dashboard
            </button>
            <button
              onClick={() => navigate('/chat-dashboard')}
              className="px-8 py-3 bg-blue-600 text-white font-bold rounded-lg hover:bg-blue-700 transition"
            >
              🚀 Open Chat Dashboard
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

export default ChatLandingPage; 