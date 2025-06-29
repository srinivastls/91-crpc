import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useProcessing } from './App';

const IntermediatePage = () => {
  const navigate = useNavigate();
  const { setIsProcessed } = useProcessing();
  // State for uploaded files (not used for processing yet)
  const [txtFile, setTxtFile] = useState(null);
  const [jsonFile, setJsonFile] = useState(null);
  // State for sample processed files
  const [decoyData, setDecoyData] = useState(null);
  const [extractedData, setExtractedData] = useState(null);
  const [showResults, setShowResults] = useState(false);
  
  // New state for API processing
  const [isProcessing, setIsProcessing] = useState(false);
  const [apiResults, setApiResults] = useState(null);
  const [processingSteps, setProcessingSteps] = useState([]);
  const [currentStep, setCurrentStep] = useState('');
  const [robertaResults, setRobertaResults] = useState(null);
  const [emailStatus, setEmailStatus] = useState(null);
  const [isSendingEmail, setIsSendingEmail] = useState(false);

  // API base URL
  const API_BASE_URL = 'http://127.0.0.1:8000';

  // Fetch sample processed files on mount
  useEffect(() => {
    fetch('/decoy_classification_azure.json')
      .then(res => res.json())
      .then(setDecoyData);
    fetch('/extracted_info_azure.json')
      .then(res => res.json())
      .then(setExtractedData);
  }, []);

  const handleProcessFiles = async () => {
    if (!txtFile || !jsonFile) {
      alert('Please upload both TXT and JSON files');
      return;
    }

    setIsProcessing(true);
    setProcessingSteps([]);
    setApiResults(null);
    setCurrentStep('');

    try {
      // Step 1: Upload files
      setCurrentStep('Uploading files...');
      const formData = new FormData();
      formData.append('chat_file', txtFile);
      formData.append('group_info_file', jsonFile);

      const uploadResponse = await fetch(`${API_BASE_URL}/api/files/upload`, {
        method: 'POST',
        body: formData,
      });

      if (!uploadResponse.ok) {
        throw new Error(`Upload failed: ${uploadResponse.statusText}`);
      }

      const uploadResult = await uploadResponse.json();
      setProcessingSteps(prev => [...prev, { step: 'Upload', status: 'success', message: 'Files uploaded successfully' }]);

      // Step 2: Run extraction
      setCurrentStep('Running extraction...');
      const extractResponse = await fetch(`${API_BASE_URL}/api/pipeline/extract`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          input_chat: txtFile.name,
          group_info: jsonFile.name,
          skip_conversion: false
        }),
      });

      if (!extractResponse.ok) {
        throw new Error(`Extraction failed: ${extractResponse.statusText}`);
      }

      const extractResult = await extractResponse.json();
      setProcessingSteps(prev => [...prev, { step: 'Extraction', status: 'success', message: 'Information extraction completed' }]);

      // Step 3: Run classification
      setCurrentStep('Running classification...');
      const classifyResponse = await fetch(`${API_BASE_URL}/api/pipeline/classify`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          input_chat: txtFile.name,
          group_info: jsonFile.name,
          skip_conversion: false
        }),
      });

      if (!classifyResponse.ok) {
        throw new Error(`Classification failed: ${classifyResponse.statusText}`);
      }

      const classifyResult = await classifyResponse.json();
      setProcessingSteps(prev => [...prev, { step: 'Classification', status: 'success', message: 'Decoy classification completed' }]);

      // Step 4: Run RoBERTa group chat classification
      setCurrentStep('Running RoBERTa analysis...');
      const robertaResponse = await fetch(`${API_BASE_URL}/api/roberta/classify-group-chat`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          group_chat_file: txtFile.name,
          suspicious_threshold: 0.3
        }),
      });

      if (!robertaResponse.ok) {
        throw new Error(`RoBERTa analysis failed: ${robertaResponse.statusText}`);
      }

      const robertaResult = await robertaResponse.json();
      setProcessingSteps(prev => [...prev, { step: 'RoBERTa Analysis', status: 'success', message: 'Group chat analysis completed' }]);

      // Store the final results
      setApiResults(robertaResult);
      setRobertaResults(robertaResult);
      setShowResults(true);
      setIsProcessed(true);
      setCurrentStep('Processing completed successfully!');

    } catch (error) {
      console.error('Processing error:', error);
      setProcessingSteps(prev => [...prev, { step: 'Error', status: 'error', message: error.message }]);
      setCurrentStep('Processing failed');
      alert(`Processing failed: ${error.message}`);
    } finally {
      setIsProcessing(false);
    }
  };

  return (
    <div className="min-h-screen flex flex-col items-center justify-center py-12 px-4">
      <h2 className="text-2xl font-bold mb-6">Decoy Detection</h2>
      <div className="flex flex-col gap-4 mb-8 w-full max-w-md">
        <label className="font-semibold mb-2 text-gray-700">Upload TXT File:
          <input
            type="file"
            accept=".txt"
            onChange={e => setTxtFile(e.target.files[0])}
            className="block w-full mt-2 px-4 py-3 rounded-lg border border-gray-300 bg-gray-50 text-gray-700 focus:outline-none focus:ring-2 focus:ring-blue-400 transition"
          />
        </label>
        <label className="font-semibold mb-2 text-gray-700">Upload JSON File:
          <input
            type="file"
            accept=".json"
            onChange={e => setJsonFile(e.target.files[0])}
            className="block w-full mt-2 px-4 py-3 rounded-lg border border-gray-300 bg-gray-50 text-gray-700 focus:outline-none focus:ring-2 focus:ring-green-400 transition"
          />
        </label>
        <button
          className="mt-4 px-6 py-3 rounded-lg bg-blue-700 hover:bg-blue-800 text-white font-bold text-lg shadow transition disabled:opacity-50 disabled:cursor-not-allowed"
          disabled={!(txtFile && jsonFile) || isProcessing}
          onClick={handleProcessFiles}
        >
          {isProcessing ? 'Processing...' : 'Process Files'}
        </button>

        <div className="flex gap-6 flex-row justify-center items-center">
        {showResults && (
          <button
            onClick={() => navigate('/ai-chat')}
            className="group relative px-8 py-4 rounded-2xl bg-gradient-to-r from-emerald-500 to-green-600 hover:from-emerald-600 hover:to-green-700 text-white font-bold text-lg shadow-xl hover:shadow-2xl transition-all duration-300 transform hover:scale-105 border-2 border-transparent hover:border-emerald-400 overflow-hidden"
          >
            <span className="relative z-10 flex items-center gap-2">
              Go to AI Chatbot
            </span>
            <div className="absolute inset-0 bg-gradient-to-r from-white/20 to-transparent opacity-0 group-hover:opacity-100 transition-opacity duration-300"></div>
          </button>
        )}

        {showResults && (
          <button
            onClick={() => navigate('/member-chat')}
            className="group relative px-8 py-4 rounded-2xl bg-gradient-to-r from-violet-500 to-purple-600 hover:from-violet-600 hover:to-purple-700 text-white font-bold text-lg shadow-xl hover:shadow-2xl transition-all duration-300 transform hover:scale-105 border-2 border-transparent hover:border-violet-400 overflow-hidden"
          >
            <span className="relative z-10 flex items-center gap-2">
              Go to Member Chat
            </span>
            <div className="absolute inset-0 bg-gradient-to-r from-white/20 to-transparent opacity-0 group-hover:opacity-100 transition-opacity duration-300"></div>
          </button>
        )}
        
        {showResults && (
          <button
            onClick={async () => {
              setIsSendingEmail(true);
              setEmailStatus(null);
              try {
                const response = await fetch(`${API_BASE_URL}/api/mail/send-mail`, {
                  method: 'POST',
                  headers: { 'Content-Type': 'application/json' },
                  body: JSON.stringify({}), // Add payload if needed
                });
                if (!response.ok) throw new Error('Failed to send email');
                setEmailStatus('Email sent successfully!');
              } catch (err) {
                setEmailStatus('Failed to send email.');
              } finally {
                setIsSendingEmail(false);
              }
            }}
            className="group relative px-8 py-4 rounded-2xl bg-gradient-to-r from-blue-500 to-indigo-600 hover:from-blue-600 hover:to-indigo-700 text-white font-bold text-lg shadow-xl hover:shadow-2xl transition-all duration-300 transform hover:scale-105 border-2 border-transparent hover:border-blue-400 overflow-hidden"
            disabled={isSendingEmail}
          >
            <span className="relative z-10 flex items-center gap-2">
              {isSendingEmail ? 'Sending...' : 'Send Email'}
            </span>
            <div className="absolute inset-0 bg-gradient-to-r from-white/20 to-transparent opacity-0 group-hover:opacity-100 transition-opacity duration-300"></div>
          </button>
        )}
        </div>

        {/* Email status message */}
        {emailStatus && (
          <div className={`mt-2 text-sm font-semibold ${emailStatus.includes('success') ? 'text-green-600' : 'text-red-600'}`}>{emailStatus}</div>
        )}

        {/* RoBERTa Analysis Results */}
        {robertaResults && (
          <div className=" w-8xxl mt-8">
            <div className="bg-white rounded-xl shadow p-6 border border-gray-200">
              <h3 className="font-semibold mb-4 text-lg text-purple-700">Group Chat Analysis</h3>
              <div className="space-y-4">
                {/* Group Suspicious Status */}
                <div className={`p-4 rounded-lg ${
                  robertaResults.group_suspicious ? 'bg-red-50 border border-red-200' : 'bg-green-50 border border-green-200'
                }`}>
                  <h4 className="font-bold text-gray-800 mb-2 flex items-center">
                    <span className={`w-3 h-3 rounded-full mr-2 ${
                      robertaResults.group_suspicious ? 'bg-red-500' : 'bg-green-500'
                    }`}></span>
                    Group Status: {robertaResults.group_suspicious ? 'SUSPICIOUS' : 'LEGITIMATE'}
                  </h4>
                  <div className="grid grid-cols-2 md:grid-cols-3 gap-4 text-sm">
                    <div>
                      <span className="font-semibold">Total Messages:</span>
                      <span className="ml-2 px-2 py-1 rounded text-xs font-bold bg-blue-100 text-blue-800">
                        {robertaResults.total_messages || 'N/A'}
                      </span>
                    </div>
                    <div>
                      <span className="font-semibold">Suspicious Count:</span>
                      <span className={`ml-2 px-2 py-1 rounded text-xs font-bold ${
                        robertaResults.suspicious_count > 0 ? 'bg-red-100 text-red-800' : 'bg-green-100 text-green-800'
                      }`}>
                        {robertaResults.suspicious_count || 0}
                      </span>
                    </div>
                    <div>
                      <span className="font-semibold">Benign Count:</span>
                      <span className="ml-2 px-2 py-1 rounded text-xs font-bold bg-green-100 text-green-800">
                        {robertaResults.benign_count || 0}
                      </span>
                    </div>
                    
                  </div>
                </div>


        

                {/* Predictions Data */}
                {robertaResults.predictions && (
                  <div className="bg-yellow-50 p-4 rounded-lg">
                    <h4 className="font-bold text-gray-800 mb-2">Message Predictions</h4>
                    <div className="space-y-3 max-h-64 overflow-auto">
                      {robertaResults.predictions.map((prediction, index) => (
                        <div key={index} className="bg-white p-3 rounded border">
                          <div className="flex justify-between items-start mb-2">
                            <span className="font-semibold text-sm">Message {index + 1}</span>
                            <span className={`px-2 py-1 rounded text-xs font-bold ${
                              prediction.prediction === 'suspicious' ? 'bg-red-100 text-red-800' :
                              prediction.prediction === 'benign' ? 'bg-green-100 text-green-800' :
                              'bg-gray-100 text-gray-800'
                            }`}>
                              {prediction.prediction}
                            </span>
                          </div>
                          {prediction.confidence && (
                            <div className="text-xs text-gray-600 mb-1">
                              Confidence: {(prediction.confidence * 100).toFixed(1)}%
                            </div>
                          )}
                          {prediction.text && (
                            <div className="text-sm text-gray-800 bg-gray-50 p-2 rounded">
                              {prediction.text}
                            </div>
                          )}
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </div>
          </div>
        )}
      </div>
      <div className="flex flex-col md:flex-row gap-8 w-full max-w-6xl">
        {showResults && (
          <>
            {/* Decoy Classification Results */}
            <div className="flex-1 bg-white rounded-xl shadow p-6 border border-gray-200 overflow-auto max-h-[500px]">
              <h3 className="font-semibold mb-4 text-lg text-blue-700">Decoy Classification Results</h3>
              {decoyData ? (
                <div className="space-y-4">
                  {/* Summary Stats */}
                  <div className="grid grid-cols-3 gap-4 mb-4">
                    <div className="bg-green-50 p-3 rounded-lg text-center">
                      <div className="text-2xl font-bold text-green-700">
                        {Object.values(decoyData).filter(v => v === 'admin').length}
                      </div>
                      <div className="text-sm text-green-600">Admins</div>
                    </div>
                    <div className="bg-red-50 p-3 rounded-lg text-center">
                      <div className="text-2xl font-bold text-red-700">
                        {Object.values(decoyData).filter(v => v === 'decoy').length}
                      </div>
                      <div className="text-sm text-red-600">Decoys</div>
                    </div>
                    <div className="bg-blue-50 p-3 rounded-lg text-center">
                      <div className="text-2xl font-bold text-blue-700">
                        {Object.values(decoyData).filter(v => v === 'not_decoy').length}
                      </div>
                      <div className="text-sm text-blue-600">Legitimate</div>
                    </div>
                  </div>

                  {/* Admins Section */}
                  <div className="bg-green-50 p-4 rounded-lg">
                    <h4 className="font-bold text-green-700 text-base mb-3 flex items-center">
                      <span className="w-3 h-3 bg-green-500 rounded-full mr-2"></span>
                      Admins ({Object.values(decoyData).filter(v => v === 'admin').length})
                    </h4>
                    <div className="space-y-2">
                      {Object.entries(decoyData)
                        .filter(([_, classification]) => classification === 'admin')
                        .map(([phone]) => (
                          <div key={phone} className="bg-white p-2 rounded border border-green-200">
                            <span className="font-mono text-sm text-green-800">{phone}</span>
                          </div>
                        ))}
                    </div>
                  </div>

                  {/* Decoy Section */}
                  <div className="bg-red-50 p-4 rounded-lg">
                    <h4 className="font-bold text-red-700 text-base mb-3 flex items-center">
                      <span className="w-3 h-3 bg-red-500 rounded-full mr-2"></span>
                      Decoys ({Object.values(decoyData).filter(v => v === 'decoy').length})
                    </h4>
                    <div className="space-y-2">
                      {Object.entries(decoyData)
                        .filter(([_, classification]) => classification === 'decoy')
                        .map(([phone]) => (
                          <div key={phone} className="bg-white p-2 rounded border border-red-200">
                            <span className="font-mono text-sm text-red-800">{phone}</span>
                          </div>
                        ))}
                    </div>
                  </div>

                  {/* Legitimate Section */}
                  <div className="bg-blue-50 p-4 rounded-lg">
                    <h4 className="font-bold text-blue-700 text-base mb-3 flex items-center">
                      <span className="w-3 h-3 bg-blue-500 rounded-full mr-2"></span>
                      Legitimate Users ({Object.values(decoyData).filter(v => v === 'not_decoy').length})
                    </h4>
                    <div className="space-y-2">
                      {Object.entries(decoyData)
                        .filter(([_, classification]) => classification === 'not_decoy')
                        .map(([phone]) => (
                          <div key={phone} className="bg-white p-2 rounded border border-blue-200">
                            <span className="font-mono text-sm text-blue-800">{phone}</span>
                          </div>
                        ))}
                    </div>
                  </div>
                </div>
              ) : (
                <div className="text-gray-400">Loading decoy classification data...</div>
              )}
            </div>

            {/* Extracted Information Results */}
            <div className="flex-1 bg-white rounded-xl shadow p-6 border border-gray-200 overflow-auto max-h-[500px]">
              <h3 className="font-semibold mb-4 text-lg text-green-700">Extracted Information</h3>
              {extractedData ? (
                <div className="space-y-4">
                  {/* Summary Stats */}
                  <div className="grid grid-cols-2 gap-4 mb-4">
                    <div className="bg-purple-50 p-3 rounded-lg text-center">
                      <div className="text-2xl font-bold text-purple-700">
                        {extractedData.length}
                      </div>
                      <div className="text-sm text-purple-600">Total Messages</div>
                    </div>
                    <div className="bg-orange-50 p-3 rounded-lg text-center">
                      <div className="text-2xl font-bold text-orange-700">
                        {new Set(extractedData.map(item => item.mobile_number)).size}
                      </div>
                      <div className="text-sm text-orange-600">Unique Users</div>
                    </div>
                  </div>

                  {/* Messages List */}
                  <div className="space-y-3">
                    {extractedData.map((item, idx) => (
                      <div key={idx} className="border border-gray-200 rounded-lg p-4 bg-gray-50">
                        {/* Header */}
                        <div className="flex flex-wrap gap-4 items-center mb-2">
                          <span className="font-mono text-sm text-blue-700 bg-blue-100 px-2 py-1 rounded">
                            {item.mobile_number}
                          </span>
                          <span className="text-xs text-gray-500 bg-gray-100 px-2 py-1 rounded">
                            {item.timestamp}
                          </span>
                        </div>

                        {/* Message */}
                        <div className="mb-3">
                          <div className="text-sm text-gray-800 bg-white p-2 rounded border">
                            {item.message}
                          </div>
                        </div>

                        {/* Extracted Data */}
                        <div className="grid grid-cols-2 gap-2 text-xs">
                          {Object.entries(item.extracted).map(([key, arr]) => (
                            arr && arr.length > 0 ? (
                              <div key={key} className="bg-white p-2 rounded border">
                                <span className="font-semibold capitalize text-gray-700 block mb-1">
                                  {key.replace('_', ' ')}:
                                </span>
                                <div className="space-y-1">
                                  {arr.map((val, i) => (
                                    <div key={i} className="font-mono text-xs bg-gray-100 px-1 py-0.5 rounded">
                                      {val}
                                    </div>
                                  ))}
                                </div>
                              </div>
                            ) : null
                          ))}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              ) : (
                <div className="text-gray-400">Loading extracted information data...</div>
              )}
            </div>
          </>
        )}
      </div>
    </div>
  );
};

export default IntermediatePage; 