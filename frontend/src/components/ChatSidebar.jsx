import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import './ChatSidebar.css';

/* ── Clean outline SVG icons ── */
const IconHome = () => (
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" width="18" height="18">
    <path d="M3 9.5L12 3l9 6.5V20a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V9.5z"/><path d="M9 21V12h6v9"/>
  </svg>
);
const IconChat = () => (
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" width="18" height="18">
    <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>
  </svg>
);
const IconPlus = () => (
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" width="16" height="16">
    <line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/>
  </svg>
);
const IconClipboard = () => (
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" width="18" height="18">
    <path d="M9 5H7a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V7a2 2 0 0 0-2-2h-2"/>
    <rect x="9" y="3" width="6" height="4" rx="1"/>
    <line x1="9" y1="12" x2="15" y2="12"/><line x1="9" y1="16" x2="13" y2="16"/>
  </svg>
);
const IconUser = () => (
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" width="18" height="18">
    <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/>
    <circle cx="12" cy="7" r="4"/>
  </svg>
);
const IconLeaf = () => (
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" width="18" height="18">
    <path d="M17 8C8 10 5.9 16.17 3.82 19.5c-.19.33.12.7.5.6C8 19 15 17 18 12c1-1.5 1.5-3.5.5-5.5"/>
    <path d="M3 21c2-4 4-8 8-10"/>
  </svg>
);
const IconCalendar = () => (
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" width="18" height="18">
    <rect x="3" y="4" width="18" height="18" rx="2"/><line x1="16" y1="2" x2="16" y2="6"/>
    <line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/>
  </svg>
);
const IconHeart = () => (
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" width="16" height="16">
    <path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z"/>
  </svg>
);
const IconMusic = () => (
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" width="16" height="16">
    <path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/>
  </svg>
);
const IconMoon = () => (
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" width="16" height="16">
    <path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/>
  </svg>
);

export default function ChatSidebar({ activeTab = 'chat', setActiveTab }) {
  const navigate = useNavigate();
  const [wellnessOpen, setWellnessOpen] = useState(
    activeTab === 'self-care' || activeTab === 'music' || activeTab === 'sleep'
  );

  useEffect(() => {
    if (activeTab === 'self-care' || activeTab === 'music' || activeTab === 'sleep') {
      setWellnessOpen(true);
    }
  }, [activeTab]);

  return (
    <aside className="chat-sidebar">
      {/* ── Logo ── */}
      <div className="sidebar-logo">
        <img src="/mascot-transparent.png" alt="Elora mascot" className="sidebar-mascot-logo" />
        <span className="sidebar-logo-text">Elora</span>
      </div>

      <nav className="sidebar-nav">

        {/* Home */}
        <button className="sidebar-nav-item" onClick={() => navigate('/dashboard')}>
          <span className="icon"><IconHome /></span>
          <span>Home</span>
        </button>

        {/* Chat With Elora */}
        <button
          className={`sidebar-nav-item ${activeTab === 'chat' ? 'active' : ''}`}
          onClick={() => setActiveTab('chat')}
        >
          <span className="icon"><IconChat /></span>
          <span>Chat With Elora</span>
        </button>

        {/* New Chat */}
        <div className="sidebar-sub-section">
          <button className="sidebar-sub-item" onClick={() => setActiveTab('chat')}>
            <span className="icon"><IconPlus /></span>
            <span>New Chat</span>
          </button>
        </div>

        {/* Self Tests */}
        <button
          className={`sidebar-nav-item ${activeTab === 'self-tests' ? 'active' : ''}`}
          onClick={() => setActiveTab('self-tests')}
        >
          <span className="icon"><IconClipboard /></span>
          <span>Self Tests</span>
        </button>

        {/* Talk to Counsellor */}
        <button
          className={`sidebar-nav-item ${activeTab === 'counselor' ? 'active' : ''}`}
          onClick={() => setActiveTab('counselor')}
        >
          <span className="icon"><IconUser /></span>
          <span>Talk to Counsellor</span>
        </button>

        {/* Wellness Corner dropdown */}
        <div className="sidebar-dropdown-group">
          <button
            className={`sidebar-nav-item wellness-btn ${wellnessOpen ? 'open' : ''}`}
            onClick={() => setWellnessOpen(!wellnessOpen)}
          >
            <span className="icon"><IconLeaf /></span>
            <span>Wellness Corner</span>
            <span className="dropdown-arrow">▼</span>
          </button>

          {wellnessOpen && (
            <div className="sidebar-dropdown-list">
              <button
                className={`sidebar-dropdown-item ${activeTab === 'self-care' ? 'active' : ''}`}
                onClick={() => setActiveTab('self-care')}
              >
                <span className="icon"><IconHeart /></span> Self Care
              </button>
              <button
                className={`sidebar-dropdown-item ${activeTab === 'music' ? 'active' : ''}`}
                onClick={() => setActiveTab('music')}
              >
                <span className="icon"><IconMusic /></span> Music
              </button>
              <button
                className={`sidebar-dropdown-item ${activeTab === 'sleep' ? 'active' : ''}`}
                onClick={() => setActiveTab('sleep')}
              >
                <span className="icon"><IconMoon /></span> Unwind and Sleep
              </button>
            </div>
          )}
        </div>

        {/* Plan ur day */}
        <button
          className={`sidebar-nav-item ${activeTab === 'plan' ? 'active' : ''}`}
          onClick={() => setActiveTab('plan')}
        >
          <span className="icon"><IconCalendar /></span>
          <span>Plan ur day</span>
        </button>

      </nav>

      <div className="sidebar-footer">
        <button className="sos-btn" onClick={() => window.open('tel:112')}>SOS Helpline</button>
      </div>
    </aside>
  );
}
