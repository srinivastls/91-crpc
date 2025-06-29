import React from 'react';
import { useNavigate } from 'react-router-dom';

const ChatDashboardPage = () => {
  const navigate = useNavigate();

 
  const getColorClasses = (color) => {
    const colorMap = {
      purple: {
        bg: 'bg-purple-50',
        border: 'border-purple-200',
        text: 'text-purple-700',
        hover: 'hover:bg-purple-100',
        button: 'bg-purple-600 hover:bg-purple-700'
      },
      green: {
        bg: 'bg-green-50',
        border: 'border-green-200',
        text: 'text-green-700',
        hover: 'hover:bg-green-100',
        button: 'bg-green-600 hover:bg-green-700'
      }
    };
    return colorMap[color] || colorMap.purple;
  };

  return (
    <div className="min-h-screen w-full py-8 px-2 bg-gradient-to-br from-blue-50 via-purple-50 to-green-50">
      <div className="w-full max-w-6xl mx-auto">
        {/* Header */}
        <div className="text-center mb-12">
          <h1 className="text-4xl font-bold text-gray-800 mb-4">💬 Chat System Dashboard</h1>
          <p className="text-xl text-gray-600 max-w-2xl mx-auto">
            Choose your chat mode to test different functionalities of our advanced AI system
          </p>
        </div>

        

        {/* System Status */}
        <div className="bg-white rounded-xl shadow-lg p-8">
          <h3 className="text-2xl font-bold text-gray-800 mb-6 text-center">🔧 System Status</h3>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <div className="text-center p-4 bg-blue-50 rounded-lg">
              <div className="text-2xl mb-2">🚀</div>
              <h4 className="font-semibold text-blue-700">Backend API</h4>
              <p className="text-sm text-gray-600">FastAPI Server</p>
              <div className="mt-2">
                <span className="inline-block w-3 h-3 bg-green-500 rounded-full mr-2"></span>
                <span className="text-sm text-green-600">Running</span>
              </div>
            </div>
            <div className="text-center p-4 bg-purple-50 rounded-lg">
              <div className="text-2xl mb-2">🧠</div>
              <h4 className="font-semibold text-purple-700">AI Models</h4>
              <p className="text-sm text-gray-600">Azure OpenAI</p>
              <div className="mt-2">
                <span className="inline-block w-3 h-3 bg-green-500 rounded-full mr-2"></span>
                <span className="text-sm text-green-600">Connected</span>
              </div>
            </div>
            <div className="text-center p-4 bg-green-50 rounded-lg">
              <div className="text-2xl mb-2">⚡</div>
              <h4 className="font-semibold text-green-700">Frontend</h4>
              <p className="text-sm text-gray-600">React App</p>
              <div className="mt-2">
                <span className="inline-block w-3 h-3 bg-green-500 rounded-full mr-2"></span>
                <span className="text-sm text-green-600">Active</span>
              </div>
            </div>
          </div>
        </div>

        {/* Quick Actions */}
        <div className="mt-8 bg-white rounded-xl shadow-lg p-8">
          <h3 className="text-2xl font-bold text-gray-800 mb-6 text-center">⚡ Quick Actions</h3>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            <button
              onClick={() => navigate('/member-chat')}
              className="p-4 bg-purple-100 hover:bg-purple-200 rounded-lg transition-colors text-center"
            >
              <div className="text-2xl mb-2">🧪</div>
              <div className="font-semibold text-purple-700">Member Chat</div>
              <div className="text-xs text-gray-600">Scammer Detection</div>
            </button>
            <button
              onClick={() => navigate('/ai-chat')}
              className="p-4 bg-green-100 hover:bg-green-200 rounded-lg transition-colors text-center"
            >
              <div className="text-2xl mb-2">🤖</div>
              <div className="font-semibold text-green-700">AI Chat</div>
              <div className="text-xs text-gray-600">Dynamic Conversations</div>
            </button>
            <button
              onClick={() => navigate('/dashboard')}
              className="p-4 bg-blue-100 hover:bg-blue-200 rounded-lg transition-colors text-center"
            >
              <div className="text-2xl mb-2">📊</div>
              <div className="font-semibold text-blue-700">Dashboard</div>
              <div className="text-xs text-gray-600">Main Dashboard</div>
            </button>
            <button
              onClick={() => window.open('http://localhost:8501', '_blank')}
              className="p-4 bg-orange-100 hover:bg-orange-200 rounded-lg transition-colors text-center"
            >
              <div className="text-2xl mb-2">📈</div>
              <div className="font-semibold text-orange-700">Streamlit</div>
              <div className="text-xs text-gray-600">Alternative Interface</div>
            </button>
          </div>
        </div>

        {/* Footer Info */}
        <div className="mt-8 text-center text-gray-600">
          <p className="text-sm">
            Both chat modes are powered by Azure OpenAI and provide different testing capabilities.
            <br />
            Choose the mode that best fits your testing needs.
          </p>
        </div>
      </div>
    </div>
  );
};

export default ChatDashboardPage; 