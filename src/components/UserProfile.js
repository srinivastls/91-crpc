import React, { useState, useEffect } from 'react';
import styled from 'styled-components';
import { motion, AnimatePresence } from 'framer-motion';
import HeroSection from './HeroSection';
import ProfileChatbot from './ProfileChatbot';
import jsPDF from 'jspdf';
import autoTable from 'jspdf-autotable';
import * as XLSX from 'xlsx';
import { useNavigate } from 'react-router-dom';

const ProfileContainer = styled(motion.div)`
  width: 100%;
  max-width: 1200px;
  margin: 0 auto;
  position: relative;
`;

const ContentArea = styled(motion.div)`
  margin-top: 20px;
`;

const ProfileGrid = styled.div`
  display: flex;
  flex-direction: row;
  gap: 1.5rem;
  margin-bottom: 2rem;
  overflow-x: auto;
  padding-bottom: 0.5rem;
  scrollbar-width: thin;
  scrollbar-color: #1e40af #e0e7ff;

  &::-webkit-scrollbar {
    height: 8px;
  }
  &::-webkit-scrollbar-thumb {
    background: #1e40af;
    border-radius: 4px;
  }
  &::-webkit-scrollbar-track {
    background: #e0e7ff;
  }
`;

const profileCardGradients = [
  'linear-gradient(135deg, #1e40af 0%, #3b82f6 100%)', // professional blue
  'linear-gradient(135deg, #059669 0%, #10b981 100%)', // professional green
  'linear-gradient(135deg, #7c3aed 0%, #8b5cf6 100%)', // professional purple
  'linear-gradient(135deg, #dc2626 0%, #ef4444 100%)', // professional red
];

const ProfileCard = styled(motion.div)`
  min-width: 320px;
  max-width: 340px;
  flex: 0 0 320px;
  background: rgba(255, 255, 255, 0.98);
  color: #1f2937;
  border-radius: 16px;
  padding: 1.5rem;
  border: 1px solid rgba(229, 231, 235, 0.5);
  position: relative;
  overflow: hidden;
  backdrop-filter: blur(16px);
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.08);
  transition: all 0.3s ease;

  &:hover {
    transform: translateY(-4px);
    box-shadow: 0 8px 30px rgba(0, 0, 0, 0.12);
    border-color: rgba(59, 130, 246, 0.3);
  }

  &.selected {
    box-shadow: 0 0 0 2px #3b82f6, 0 8px 30px rgba(59, 130, 246, 0.2);
    border-color: #3b82f6;
  }

  &::before {
    content: "";
    position: absolute;
    width: 140px;
    height: 140px;
    background: ${props => {
      const gradients = [
        'linear-gradient(white)', // professional blue
        'linear-gradient(white)', // professional green
        'linear-gradient(white)', // professional purple
        'linear-gradient(white)', // professional red
      ];
      return gradients[props.index % 4];
    }};
    border-radius: 50%;
    top: -40px;
    right: -40px;
    opacity: 0.08;
    pointer-events: none;
  }

  &::after {
    content: "";
    position: absolute;
    width: 100px;
    height: 100px;
    background: ${props => {
      const gradients = [
        'linear-gradient(white)', // professional blue
        'linear-gradient(white)', // professional green
        'linear-gradient(white)', // professional purple
        'linear-gradient(white)', // professional red
      ];
      return gradients[(props.index + 2) % 4];
    }};
    border-radius: 50%;
    bottom: -30px;
    left: -30px;
    opacity: 0.06;
    pointer-events: none;
  }

  h1, h2, h3, .heading {
    color: #1f2937;
  }
`;

const ProfileHeader = styled.div`
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  margin-bottom: 1rem;
`;

const ProfileId = styled.div`
  background: linear-gradient(135deg, #1e40af, #3b82f6);
  color: white;
  padding: 0.4rem 1rem;
  border-radius: 12px;
  font-weight: 600;
  font-size: 0.8rem;
  align-self: flex-start;
  box-shadow: 0 2px 8px rgba(30, 64, 175, 0.2);
`;

const ProfileName = styled.h3`
  color: #1f2937;
  margin: 0;
  font-size: 1.1rem;
  font-weight: 700;
  line-height: 1.3;
`;

const ProfileInfo = styled.div`
  color: #4b5563;
  font-size: 0.85rem;
  margin-bottom: 1rem;
  
  div {
    margin-bottom: 0.4rem;
    display: flex;
    justify-content: space-between;
    align-items: center;
  }

  strong {
    color: #374151;
    font-weight: 600;
  }
`;

const StatusDots = styled.div`
  display: flex;
  gap: 0.4rem;
  margin-top: auto;
  justify-content: center;
  padding: 0.5rem;
  background: rgba(249, 250, 251, 0.8);
  border-radius: 12px;
`;

const StatusDot = styled.div`
  width: 12px;
  height: 12px;
  border-radius: 50%;
  background: ${props => {
    if (props.sent && props.reply) return '#059669'; // green
    if (props.sent && !props.reply) return '#d97706'; // orange
    return '#dc2626'; // red
  }};
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
  position: relative;

  &::after {
    content: attr(title);
    position: absolute;
    bottom: 20px;
    left: 50%;
    transform: translateX(-50%);
    background: #1f2937;
    color: white;
    padding: 0.25rem 0.5rem;
    border-radius: 6px;
    font-size: 0.7rem;
    white-space: nowrap;
    opacity: 0;
    pointer-events: none;
    transition: opacity 0.2s;
  }

  &:hover::after {
    opacity: 1;
  }
`;

const UserProfile = () => {
  const [activeTab, setActiveTab] = useState('dot');
  const [profiles, setProfiles] = useState([]);
  const [selectedProfile, setSelectedProfile] = useState(null);
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  // Professional tabs
  const tabs = [
    { id: 'dot', label: 'DOT', color: '#1e40af' },
    { id: 'bank', label: 'BANK', color: '#059669' },
    { id: 'meta', label: 'META', color: '#7c3aed' },
    { id: 'payment', label: 'PAYMENT', color: '#dc2626' }
  ];

  useEffect(() => {
    const fetchAllProfiles = async () => {
      try {
        const profileFiles = [
          '/scammer_profile_4.json',
        ];

        const profilePromises = profileFiles.map(file => 
          fetch(file).then(response => response.json())
        );

        // Fetch data.json separately to parse multiple profiles
        const dataResponse = await fetch('/data.json');
        const dataProfiles = await dataResponse.json();
        
        // Extract scammer profiles from data.json
        const extractedProfiles = dataProfiles.map((item, index) => {
          const profile = item.scammer_profile;
          return {
            id: `data_${index + 1}`,
            case_id: profile.case_id,
            investigation_date: profile.investigation_date,
            status: profile.status,
            
            // Telecom info
            platform_info: {
              mobile_number_registered: profile.telecom?.primary_phone?.phone_number,
              platform: 'Telecom',
              sim_holder_name: profile.telecom?.primary_phone?.sim_holder_name,
              date_of_activation: profile.telecom?.primary_phone?.date_of_activation,
              service_provider_name: profile.telecom?.primary_phone?.service_provider,
              registered_address: `${profile.telecom?.primary_phone?.registered_address?.street || ''}, ${profile.telecom?.primary_phone?.registered_address?.city || ''}, ${profile.telecom?.primary_phone?.registered_address?.state || ''}`,
              id_proof_submitted_during_activation: profile.telecom?.primary_phone?.id_proof?.type,
              login_location: profile.telecom?.primary_phone?.sim_last_used_area?.location,
              device_type: 'Mobile',
              ip_address: 'N/A',
              handle_profile_url: 'N/A',
              date_of_access_or_login: profile.telecom?.primary_phone?.sim_last_used_area?.timestamp,
              sim_retailer: {
                name: profile.telecom?.primary_phone?.sim_retailer?.name,
                outlet_address: profile.telecom?.primary_phone?.sim_retailer?.location
              }
            },

            // Banking info
            merchant_info: {
              merchant_id: profile.banking?.primary_account?.account_number,
              ifsc_code: profile.banking?.primary_account?.ifsc,
              bank_name: profile.banking?.primary_account?.kyc_bank,
              account_number_1: profile.banking?.primary_account?.account_number,
              account_number_2: '',
              mobile_number_registered: profile.banking?.primary_account?.phone_number,
              email_id_registered: profile.banking?.primary_account?.email_id,
              date_of_account_creation: profile.banking?.primary_account?.date_of_account_creation,
              linked_bank_accounts: profile.banking?.cross_linked_accounts?.map(acc => `${acc.bank_name} - ${acc.account_number}`) || [],
              kyc_documents_submitted: [profile.banking?.primary_account?.id_proof?.type || 'N/A']
            },

            // Account info
            account_info: {
              account_holder_full_name: profile.banking?.primary_account?.account_holder_name,
              fathers_name: profile.banking?.primary_account?.father_name,
              registered_address_as_per_kyc: `${profile.banking?.primary_account?.registered_address?.street || ''}, ${profile.banking?.primary_account?.registered_address?.city || ''}, ${profile.banking?.primary_account?.registered_address?.state || ''}`,
              mobile_number_linked: profile.banking?.primary_account?.phone_number,
              email_id_linked: profile.banking?.primary_account?.email_id,
              date_of_account_opening: profile.banking?.primary_account?.date_of_account_creation,
              mode_of_account_opening: profile.banking?.primary_account?.mode_of_creation,
              kyc_documents_submitted: [profile.banking?.primary_account?.id_proof?.type || 'N/A'],
              last_10_transactions: profile.banking?.transactions?.slice(0, 10).map(txn => `${txn.type} ${txn.amount} - ${txn.counterparty}`) || []
            },

            // Additional important info
            fraud_type: profile.additional_info?.fraud_type,
            estimated_loss_amount: profile.additional_info?.estimated_loss_amount,
            victim_count: profile.additional_info?.victim_count,
            modus_operandi: profile.additional_info?.modus_operandi,
            investigation_officer: profile.additional_info?.investigation_officer,
            case_status: profile.additional_info?.case_status,

            // Status flags (simplified)
            sent_to_dot: true,
            reply_from_dot: true,
            sent_to_bank: true,
            reply_from_bank: true,
            sent_to_meta: true,
            reply_from_meta: true,
            sent_to_payment: true,
            reply_from_payment: true
          };
        });

        const profileData = await Promise.all(profilePromises);
        const allProfiles = [...profileData, ...extractedProfiles];
        setProfiles(allProfiles);
        setSelectedProfile(allProfiles[0]); // Select first profile by default
        setLoading(false);
      } catch (error) {
        console.error('Error loading profile data:', error);
        setLoading(false);
      }
    };

    fetchAllProfiles();
  }, []);

  const handleProfileSelect = (profile) => {
    setSelectedProfile(profile);
    setActiveTab('dot'); // Reset to first tab when switching profiles
  };

  const handleTabChange = (tab) => {
    setActiveTab(tab);
  };

  // Helper to get section data for each tab
  const getSectionData = (tab) => {
    if (!selectedProfile) return null;
    switch (tab) {
      case 'dot':
        return {
          sent: selectedProfile.sent_to_dot,
          info: selectedProfile.platform_info
        };
      case 'bank':
        return {
          sent: selectedProfile.sent_to_bank,
          info: selectedProfile.merchant_info
        };
      case 'meta':
        return {
          sent: selectedProfile.sent_to_meta,
          info: selectedProfile.platform_info
        };
      case 'payment':
        return {
          sent: selectedProfile.sent_to_payment,
          info: selectedProfile.account_info
        };
      default:
        return null;
    }
  };

  const downloadAllSectionsPDF = (profile) => {
    const doc = new jsPDF();
    doc.setFontSize(18);
    doc.text(`Profile #${profile.id} - All Sections`, 14, 18);
    doc.setFontSize(12);

    const sections = [
      { label: 'DOT', sent: profile.sent_to_dot, reply: profile.reply_from_dot, info: profile.platform_info },
      { label: 'BANK', sent: profile.sent_to_bank, reply: profile.reply_from_bank, info: profile.merchant_info },
      { label: 'META', sent: profile.sent_to_meta, reply: profile.reply_from_meta, info: profile.platform_info },
      { label: 'PAYMENT', sent: profile.sent_to_payment, reply: profile.reply_from_payment, info: profile.account_info },
    ];

    let y = 28;
    sections.forEach(section => {
      doc.setFontSize(14);
      doc.text(`${section.label} Section`, 14, y);
      y += 6;
      doc.setFontSize(10);
      if (!section.sent) {
        doc.text('Mail has not been sent to concern authority', 14, y);
        y += 8;
        return;
      }
      if (section.sent && section.reply === false) {
        doc.text('Mail has been sent, waiting for reply', 14, y);
        y += 8;
        return;
      }
      // If both sent and reply, show all fields
      const fields = Object.entries(section.info || {}).map(([k, v]) => [k, Array.isArray(v) ? v.join(', ') : typeof v === 'object' && v !== null ? JSON.stringify(v) : v || 'N/A']);
      if (fields.length > 0) {
        autoTable(doc, {
          startY: y,
          head: [['Field', 'Value']],
          body: fields,
          styles: { cellPadding: 2, fontSize: 9 },
          headStyles: { fillColor: [41, 128, 185] },
          margin: { left: 14, right: 14 },
        });
        y = doc.lastAutoTable.finalY + 8;
      } else {
        doc.text('No data available', 14, y);
        y += 8;
      }
    });
    doc.save(`profile_${profile.id}_all_sections.pdf`);
  };

  const downloadExcelForTab = (profile, activeTab) => {
    let sectionData = null;
    let sectionName = '';
    switch (activeTab) {
      case 'dot':
        sectionData = profile.platform_info;
        sectionName = 'DOT';
        break;
      case 'bank':
        sectionData = profile.merchant_info;
        sectionName = 'BANK';
        break;
      case 'meta':
        sectionData = profile.platform_info;
        sectionName = 'META';
        break;
      case 'payment':
        sectionData = profile.account_info;
        sectionName = 'PAYMENT';
        break;
      default:
        sectionData = {};
        sectionName = 'Section';
    }
    if (!sectionData) return;
    // Convert object to array of { Field, Value }
    const dataArr = Object.entries(sectionData).map(([k, v]) => ({
      Field: k,
      Value: Array.isArray(v) ? v.join(', ') : typeof v === 'object' && v !== null ? JSON.stringify(v) : v || 'N/A'
    }));
    const ws = XLSX.utils.json_to_sheet(dataArr);
    const wb = XLSX.utils.book_new();
    XLSX.utils.book_append_sheet(wb, ws, sectionName);
    XLSX.writeFile(wb, `profile_${profile.id}_${sectionName}_attachments.xlsx`);
  };

  const renderTabContent = () => {
    const section = getSectionData(activeTab);
    if (!section) return <div>Loading...</div>;
    const info = section.info;
    // Get reply_from value for the current tab
    const replyFromMap = {
      dot: selectedProfile.reply_from_dot,
      bank: selectedProfile.reply_from_bank,
      meta: selectedProfile.reply_from_meta,
      payment: selectedProfile.reply_from_payment
    };
    const replyFrom = replyFromMap[activeTab];
    // Determine dot color
    let dotColor = 'bg-red-500';
    if (section.sent && replyFrom === false) {
      dotColor = 'bg-orange-500';
    } else if (section.sent && replyFrom !== false) {
      dotColor = 'bg-green-500';
    }
    const notSentMsg = (
      <div className="font-bold text-red-600 text-center py-8 text-lg bg-red-50 rounded-lg border border-red-200">
        Mail has not been sent to concern authority
      </div>
    );
    const waitingMsg = (
      <div className="font-bold text-orange-600 text-center py-8 text-lg bg-orange-50 rounded-lg border border-orange-200">
        Mail has been sent, waiting for reply
      </div>
    );
    // Helper to render a field in a card
    const renderFieldCard = (label, value) => (
      <div className="bg-white p-4 rounded-xl shadow-sm border border-gray-100 mb-3 flex flex-col items-start hover:shadow-md transition-shadow">
        <span className="text-xs font-semibold text-gray-500 uppercase mb-1 tracking-wide">{label}</span>
        <span className="text-lg font-semibold text-gray-800 break-all">{value || <span className='text-gray-400 italic'>N/A</span>}</span>
      </div>
    );

    // Helper to get fields for each section
    const getFields = () => {
      if (activeTab === 'dot' || activeTab === 'meta') {
        return [
          ['Mobile Number', info.mobile_number_registered],
          ['Platform', info.platform],
          ['Profile URL', info.handle_profile_url],
          ['Date of Access/Login', info.date_of_access_or_login],
          ['IP Address', info.ip_address],
          ['Device Type', info.device_type],
          ['Login Location', typeof info.login_location === 'object' 
            ? `${info.login_location.city || ''} ${info.login_location.state || ''}`.trim() || 'N/A'
            : info.login_location || 'N/A'],
          ['SIM Holder Name', info.sim_holder_name],
          ['ID Proof (Activation)', info.id_proof_submitted_during_activation],
          ['Registered Address', info.registered_address],
          ['Date of Activation', info.date_of_activation],
          ['Service Provider', info.service_provider_name],
          ['SIM Retailer', `${info.sim_retailer?.name || ''} ${info.sim_retailer?.outlet_address || ''}`],
        ];
      } else if (activeTab === 'bank') {
        return [
          ['Merchant ID', info.merchant_id],
          ['IFSC Code', info.ifsc_code],
          ['Bank Name', info.bank_name],
          ['Account Number 1', info.account_number_1],
          ['Account Number 2', info.account_number_2],
          ['Mobile Number', info.mobile_number_registered],
          ['Email', info.email_id_registered],
          ['Date of Account Creation', info.date_of_account_creation],
          ['Linked Bank Accounts', Array.isArray(info.linked_bank_accounts) ? info.linked_bank_accounts.join(', ') : ''],
          ['KYC Documents', Array.isArray(info.kyc_documents_submitted) ? info.kyc_documents_submitted.join(', ') : ''],
        ];
      } else if (activeTab === 'payment') {
        return [
          ['Account Holder Name', info.account_holder_full_name],
          ["Father's Name", info.fathers_name],
          ['Registered Address (KYC)', info.registered_address_as_per_kyc],
          ['Mobile Number', info.mobile_number_linked],
          ['Email', info.email_id_linked],
          ['Date of Account Opening', info.date_of_account_opening],
          ['Mode of Account Opening', info.mode_of_account_opening],
          ['KYC Documents', Array.isArray(info.kyc_documents_submitted) ? info.kyc_documents_submitted.join(', ') : ''],
          ['Last 10 Transactions', Array.isArray(info.last_10_transactions) ? info.last_10_transactions.join(', ') : ''],
        ];
      }
      return [];
    };

    return (
      <div>
        <div className="mb-6 flex items-center gap-3">
          <span className={`inline-block w-4 h-4 rounded-full ${dotColor}`}></span>
          <span className="font-semibold text-gray-700 text-lg">{section.sent ? 'Data Sent' : 'Not Sent'}</span>
        </div>
        {/* DOT Section: show only Platform Info if sent, else show message */}
        {activeTab === 'dot' && (
          !section.sent ? notSentMsg :
          (section.sent && replyFrom === false) ? waitingMsg : (
            <>
              {selectedProfile?.dot_attachment && (
                <a
                  href={`/${selectedProfile.dot_attachment}`}
                  download
                  className="mb-6 inline-block px-6 py-3 rounded-lg bg-blue-600 text-white font-semibold shadow-lg hover:bg-blue-700 transition-colors"
                >
                  Download DOT Attachment
                </a>
              )}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {getFields().map(([label, value]) => renderFieldCard(label, value))}
              </div>
            </>
          )
        )}
        {/* BANK Section: merchant_info only if sent, else show message */}
        {activeTab === 'bank' && (
          !section.sent ? notSentMsg :
          (section.sent && replyFrom === false) ? waitingMsg : (
            <>
              {selectedProfile?.bank_attachment && (
                <a
                  href={`/${selectedProfile.bank_attachment}`}
                  download
                  className="mb-6 inline-block px-6 py-3 rounded-lg bg-green-600 text-white font-semibold shadow-lg hover:bg-green-700 transition-colors"
                >
                  Download Bank Attachment
                </a>
              )}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {getFields().map(([label, value]) => renderFieldCard(label, value))}
              </div>
            </>
          )
        )}
        {/* META Section: platform_info only if sent, else show message */}
        {activeTab === 'meta' && (
          !section.sent ? notSentMsg :
          (section.sent && replyFrom === false) ? waitingMsg : (
            <>
              {selectedProfile?.meta_attachment && (
                <a
                  href={`/${selectedProfile.meta_attachment}`}
                  download
                  className="mb-6 inline-block px-6 py-3 rounded-lg bg-purple-600 text-white font-semibold shadow-lg hover:bg-purple-700 transition-colors"
                >
                  Download Meta Attachment
                </a>
              )}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {getFields().map(([label, value]) => renderFieldCard(label, value))}
              </div>
            </>
          )
        )}
        {/* PAYMENT Section: account_info only if sent, else show message */}
        {activeTab === 'payment' && (
          !section.sent ? notSentMsg :
          (section.sent && replyFrom === false) ? waitingMsg : (
            <>
              {selectedProfile?.payment_attachment && (
                <a
                  href={`/${selectedProfile.payment_attachment}`}
                  download
                  className="mb-6 inline-block px-6 py-3 rounded-lg bg-red-600 text-white font-semibold shadow-lg hover:bg-red-700 transition-colors"
                >
                  Download Payment Attachment
                </a>
              )}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {getFields().map(([label, value]) => renderFieldCard(label, value))}
              </div>
            </>
          )
        )}
      </div>
    );
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-gray-50 to-gray-100">
        <motion.div 
          className="bg-white p-8 rounded-2xl shadow-xl text-center"
          initial={{ opacity: 0, scale: 0.8 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ duration: 0.5 }}
        >
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto mb-4"></div>
          <p className="text-gray-600 font-medium">Loading profile data...</p>
        </motion.div>
      </div>
    );
  }

  return (
    <>
      <div className="min-h-screen relative overflow-hidden bg-gradient-to-br from-gray-50 via-blue-50 to-indigo-50">
        {/* 3D Floating Particles Background */}
        <div className="particles-3d">
          <div className="particle-3d"></div>
          <div className="particle-3d"></div>
          <div className="particle-3d"></div>
          <div className="particle-3d"></div>
          <div className="particle-3d"></div>
          <div className="particle-3d"></div>
        </div>

        <div className="container mx-auto px-4 py-8 relative z-10">
          <h1 className="text-4xl md:text-5xl font-extrabold text-center text-gray-800 mb-10 drop-shadow-lg tracking-tight">
            <span className="bg-gradient-to-r from-blue-600 to-indigo-600 bg-clip-text text-transparent">
              Suspected Scammers User Profile
            </span>
          </h1>
          <motion.div
            initial={{ opacity: 0, y: 50 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.8, delay: 0.2 }}
            className="max-w-6xl mx-auto"
          >
            {/* Profile Selection Grid */}
            <motion.div
              className="mb-8"
              initial={{ opacity: 0, y: -30 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.8, delay: 0.1 }}
            >
              <h2 className="text-2xl font-bold text-gray-800 mb-6 text-center drop-shadow-md">
                Select Profile
              </h2>
              <ProfileGrid>
                {profiles.map((profile, index) => (
                  <ProfileCard
                    key={profile.id}
                    index={index}
                    className={selectedProfile?.id === profile.id ? 'selected' : ''}
                    onClick={() => handleProfileSelect(profile)}
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.5, delay: index * 0.1 }}
                    whileHover={{ scale: 1.02 }}
                    whileTap={{ scale: 0.98 }}
                  >
                    <ProfileHeader>
                      <ProfileId>#{profile.id}</ProfileId>
                      <ProfileName>
                        {profile.account_info?.account_holder_full_name || 
                         profile.merchant_info?.registered_merchant_name || 
                         `Profile ${profile.id}`}
                      </ProfileName>
                    </ProfileHeader>
                    
                    <ProfileInfo>
                      <div><strong>Case ID:</strong> <span>{profile.case_id || 'N/A'}</span></div>
                      <div><strong>Fraud Type:</strong> <span>{profile.fraud_type ? profile.fraud_type.replace('_', ' ').toUpperCase() : 'N/A'}</span></div>
                      <div><strong>Platform:</strong> <span>{profile.platform_info?.platform || 'N/A'}</span></div>
                      <div><strong>Bank:</strong> <span>{profile.merchant_info?.bank_name?.toUpperCase() || 'N/A'}</span></div>
                      <div><strong>Location:</strong> <span>{
                        typeof profile.platform_info?.login_location === 'object' 
                          ? `${profile.platform_info.login_location.city || ''} ${profile.platform_info.login_location.state || ''}`.trim() || 'N/A'
                          : profile.platform_info?.login_location || 'N/A'
                      }</span></div>
                      <div><strong>Estimated Loss:</strong> <span>{profile.estimated_loss_amount ? `₹${profile.estimated_loss_amount.toLocaleString()}` : 'N/A'}</span></div>
                      <div><strong>Victims:</strong> <span>{profile.victim_count || 'N/A'}</span></div>
                      <div><strong>Status:</strong> <span>{profile.case_status || 'N/A'}</span></div>
                    </ProfileInfo>

                    <StatusDots>
                      <StatusDot 
                        sent={profile.sent_to_dot} 
                        reply={profile.reply_from_dot} 
                        title="DOT"
                      />
                      <StatusDot 
                        sent={profile.sent_to_bank} 
                        reply={profile.reply_from_bank} 
                        title="BANK"
                      />
                      <StatusDot 
                        sent={profile.sent_to_meta} 
                        reply={profile.reply_from_meta} 
                        title="META"
                      />
                      <StatusDot 
                        sent={profile.sent_to_payment} 
                        reply={profile.reply_from_payment} 
                        title="PAYMENT"
                      />
                    </StatusDots>
                  </ProfileCard>
                ))}
              </ProfileGrid>
            </motion.div>

            {/* Hero Section with 3D effects */}
            <motion.div
              className="mb-8"
              initial={{ opacity: 0, rotateX: -15, translateZ: -100 }}
              animate={{ opacity: 1, rotateX: 0, translateZ: 0 }}
              transition={{ duration: 1, delay: 0.3 }}
              style={{ transformStyle: 'preserve-3d' }}
            >
              <HeroSection 
                profileData={selectedProfile} 
                onDownloadPDF={() => downloadAllSectionsPDF(selectedProfile)}
                caseInfo={{
                  caseId: selectedProfile?.case_id,
                  fraudType: selectedProfile?.fraud_type,
                  estimatedLoss: selectedProfile?.estimated_loss_amount,
                  victimCount: selectedProfile?.victim_count,
                  modusOperandi: selectedProfile?.modus_operandi,
                  investigationOfficer: selectedProfile?.investigation_officer,
                  caseStatus: selectedProfile?.case_status,
                  investigationDate: selectedProfile?.investigation_date
                }}
              />
            </motion.div>

            {/* Tab Navigation with 3D hover effects */}
            <motion.div
              className="mb-8"
              initial={{ opacity: 0, rotateY: -15, translateZ: -50 }}
              animate={{ opacity: 1, rotateY: 0, translateZ: 0 }}
              transition={{ duration: 0.8, delay: 0.4 }}
              style={{ transformStyle: 'preserve-3d' }}
            >
              <div className="flex gap-4 justify-center items-center">
                {tabs.map(tab => (
                  <button
                    key={tab.id}
                    onClick={() => handleTabChange(tab.id)}
                    className={`px-8 py-3 rounded-xl font-semibold transition-all duration-300 shadow-lg ${
                      activeTab === tab.id 
                        ? `text-white shadow-xl transform scale-105` 
                        : 'bg-white/80 text-gray-700 hover:bg-white hover:shadow-xl'
                    }`}
                    style={{
                      backgroundColor: activeTab === tab.id ? tab.color : undefined,
                      border: activeTab === tab.id ? `2px solid ${tab.color}` : '2px solid transparent'
                    }}
                  >
                    {tab.label}
                  </button>
                ))}
              </div>
            </motion.div>

            {/* Content Sections with 3D animations */}
            <motion.div
              className="bg-white/90 backdrop-blur-lg p-8 rounded-2xl shadow-xl border border-gray-200"
              initial={{ opacity: 0, scale: 0.9, rotateX: 10 }}
              animate={{ opacity: 1, scale: 1, rotateX: 0 }}
              transition={{ duration: 0.8, delay: 0.5 }}
              style={{ transformStyle: 'preserve-3d' }}
              whileHover={{ 
                rotateX: 2, 
                rotateY: 2, 
                translateZ: 10,
                transition: { duration: 0.3 }
              }}
            >
              <AnimatePresence mode="wait">
                <motion.div
                  key={activeTab}
                  initial={{ opacity: 0, x: 50, rotateY: -15 }}
                  animate={{ opacity: 1, x: 0, rotateY: 0 }}
                  exit={{ opacity: 0, x: -50, rotateY: 15 }}
                  transition={{ duration: 0.5, ease: "easeInOut" }}
                  style={{ transformStyle: 'preserve-3d' }}
                >
                  {renderTabContent()}
                </motion.div>
              </AnimatePresence>
            </motion.div>
          </motion.div>
        </div>
      </div>

      {/* Profile Chatbot - Now outside the main container */}
      <ProfileChatbot selectedProfile={selectedProfile} />
    </>
  );
};

export default UserProfile; 