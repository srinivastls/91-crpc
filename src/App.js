import React, { createContext, useContext, useState } from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import './App.css';

// Import pages
import LandingPage from './LandingPage';
import IntermediatePage from './IntermediatePage';
import UserProfile from './components/UserProfile';
import ChatbotPage from './ChatbotPage';
import MemberChatPage from './pages/MemberChatPage';
import AIChatPage from './pages/AIChatPage';
import ChatDashboardPage from './pages/ChatDashboardPage';
import ChatLandingPage from './pages/ChatLandingPage';

// Create context for processing state
const ProcessingContext = createContext();

export const useProcessing = () => {
  const context = useContext(ProcessingContext);
  if (!context) {
    throw new Error('useProcessing must be used within a ProcessingProvider');
  }
  return context;
};

function App() {
  const [isProcessed, setIsProcessed] = useState(false);

  return (
    <ProcessingContext.Provider value={{ isProcessed, setIsProcessed }}>
      <Router>
        <div className="App">
        <Routes>
          <Route path="/" element={<LandingPage />} />
            <Route path="/intermediate" element={<IntermediatePage />} />
          <Route path="/dashboard" element={<UserProfile />} />
            <Route path="/chat" element={<ChatbotPage />} />
            <Route path="/chat-landing" element={<ChatLandingPage />} />
            <Route path="/chat-dashboard" element={<ChatDashboardPage />} />
            <Route path="/member-chat" element={<MemberChatPage />} />
            <Route path="/ai-chat" element={<AIChatPage />} />
        </Routes>
        </div>
      </Router>
    </ProcessingContext.Provider>
  );
}

export default App; 