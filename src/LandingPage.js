import React, { useState } from 'react';
import { ShieldCheck, Lock } from 'lucide-react';
import { useNavigate } from 'react-router-dom';

const LandingPage = () => {
  const navigate = useNavigate();
  const [clickCount, setClickCount] = useState(0);
  
  const handleDashboardClick = () => {
    console.log('Dashboard button clicked - attempt', clickCount + 1);
    setClickCount(prev => prev + 1);
    
    try {
      console.log('Attempting to navigate to /dashboard');
      navigate('/dashboard');
      console.log('Navigation call completed');
    } catch (error) {
      console.error('Navigation error:', error);
      alert('Navigation failed: ' + error.message);
    }
  };

  const handleIntermediateClick = () => {
    console.log('Intermediate button clicked - attempt', clickCount + 1);
    setClickCount(prev => prev + 1);
    
    try {
      console.log('Attempting to navigate to /intermediate');
      navigate('/intermediate');
      console.log('Navigation call completed');
    } catch (error) {
      console.error('Navigation error:', error);
      alert('Navigation failed: ' + error.message);
    }
  };

  // Test if navigate function is available
  console.log('Navigate function available:', typeof navigate);
  console.log('Current click count:', clickCount);

  return (
    <div className="min-h-screen flex flex-col items-center font-sans">
      {/* Hero Section */}
      <div className="w-full max-w-3xl mx-auto text-center px-6">
        <img
          src="/image.png"
          alt="Police Logo"
          className="h-180 w-auto mx-auto -mb-64 relative z-10"
        />
        <h1 className="text-4xl md:text-5xl font-extrabold text-red-700 mb-2 tracking-tight drop-shadow-lg">Combat Cyber Threats — <span className="text-blue-700">Report. Investigate. Prevent.</span></h1>
        <p className="text-lg md:text-xl text-gray-700 mb-8">Empowering law enforcement to fight cyber crime with intelligence, technology, and secure collaboration.</p>
        
        {/* Debug info */}
        <div className="mb-4 p-2 bg-white-100 border border-transparent rounded">
          <p className="text-sm text-transparent">Debug: Click count: {clickCount}</p>
          <p className="text-sm text-transparent">Navigate function: {typeof navigate}</p>
        </div>
        
        <div className="flex flex-col md:flex-row gap-4 justify-center items-center">

          <button
            onClick={handleDashboardClick}
            className="inline-block px-8 py-4 rounded-xl bg-white hover:bg-gray-100 text-blue-700 font-bold text-lg shadow transition border border-blue-700"
            style={{ cursor: 'pointer' }}
          >
            Go to Dashboard 
          </button>
          <button
            onClick={handleIntermediateClick}
            className="inline-block px-8 py-4 rounded-xl bg-white hover:bg-gray-100 text-green-700 font-bold text-lg shadow transition border border-green-700"
            style={{ cursor: 'pointer' }}
          >
            Go to Decoy Detection Page 
          </button>
        </div>
      </div>

      {/* Security Badges & Info */}
      <div className="flex flex-wrap justify-center gap-8 mt-12 mb-4">
        <div className="flex flex-col items-center">
          <Lock className="w-8 h-8 text-blue-600 mb-2" />
          <span className="text-gray-700 font-semibold">SSL Secured</span>
        </div>
        <div className="flex flex-col items-center">
          <ShieldCheck className="w-8 h-8 text-blue-600 mb-2" />
          <span className="text-gray-700 font-semibold">Data Encryption</span>
        </div>
        <div className="flex flex-col items-center">
          <Lock className="w-8 h-8 text-blue-600 mb-2" />
          <span className="text-gray-700 font-semibold">Privacy Policy</span>
        </div>
      </div>
      <footer className="text-center text-gray-400 text-xs py-4">© {new Date().getFullYear()} Police Cyber Crime Intelligence Portal. All rights reserved.</footer>
    </div>
  );
};

export default LandingPage;