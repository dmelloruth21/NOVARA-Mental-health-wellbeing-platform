import React, { useState } from 'react';
import { signInWithPopup } from 'firebase/auth';
import { auth, googleProvider } from '../firebase';
import { useNavigate } from 'react-router-dom';
import './Auth.css';

// Google "G" SVG logo
function GoogleIcon() {
  return (
    <svg className="auth-google-icon" viewBox="0 0 24 24">
      <path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"/>
      <path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"/>
      <path fill="#FBBC05" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l3.66-2.84z"/>
      <path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z"/>
    </svg>
  );
}

const FEATURES = [
  { emoji: '💬', title: 'Chat anytime',       desc: 'Talk through anything, day or night'   },
  { emoji: '📋', title: 'Personal insights',  desc: 'Understand yourself a little better'   },
  { emoji: '🌿', title: 'Wellness tools',     desc: 'Breathe, plan, reflect, recharge'      },
  { emoji: '🛡️', title: 'Crisis support',     desc: "You'll never have to face it alone"    },
];

export default function Auth({ setAuthToken }) {
  const navigate  = useNavigate();
  const [loading, setLoading] = useState(null); // 'create' | 'login' | null
  const [error,   setError]   = useState('');

  const handleGoogle = async (mode) => {
    setError('');
    setLoading(mode);
    try {
      const result = await signInWithPopup(auth, googleProvider);
      const token  = await result.user.getIdToken();
      setAuthToken(token);

      if (mode === 'create') {
        // New account — always go to onboarding questions
        navigate('/onboarding');
      } else {
        // Login — check if profile + onboarding already completed
        try {
          const res  = await fetch('/api/user/profile', {
            headers: { Authorization: `Bearer ${token}` },
          });
          if (res.ok) {
            const user = await res.json();
            // onboarding_completed is stored as string "true" in ChromaDB
            if (user && (user.onboarding_completed === true || user.onboarding_completed === 'true')) {
              navigate('/dashboard');
            } else {
              navigate('/onboarding');
            }
          } else {
            navigate('/onboarding');
          }
        } catch {
          navigate('/onboarding');
        }
      }
    } catch (err) {
      setError('Sign-in failed. Please try again.');
      console.error(err);
    } finally {
      setLoading(null);
    }
  };

  return (
    <div className="auth-wrapper">

      {/* ── Full-page video background (behind both panels) ── */}
      <video
        className="auth-video"
        autoPlay muted loop playsInline disablePictureInPicture
      >
        <source src="/Start Page Video/starting vid.mp4" type="video/mp4" />
      </video>
      <div className="auth-video-overlay" />

      {/* ── LEFT PANEL (50% — transparent, text over video) ── */}
      <div className="auth-left">

        {/* Green blobs */}
        <div className="auth-blob auth-blob--1" />
        <div className="auth-blob auth-blob--2" />

        <div className="auth-left-content">

          {/* Logo */}
          <div className="auth-logo">
            <img src="/mascot-transparent.png" alt="Elora" className="auth-logo-img" />
            <span className="auth-logo-text">Elora</span>
          </div>

          {/* Headline */}
          <div className="auth-headline-block">
            <h1 className="auth-headline">
              Your mind deserves<br />
              <span className="auth-headline-accent">a safe space.</span>
            </h1>
            <p className="auth-subheadline">
              Join students who found clarity, calm,
              and support — all in one place.
            </p>
          </div>

          {/* Trust badges — outline SVG icons, no coloured emojis */}
          <div className="auth-badges">
            <span className="auth-badge">
              {/* Lock outline */}
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>
              100% Private
            </span>
            <span className="auth-badge">
              {/* Heart outline */}
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z"/></svg>
              Judgment-free
            </span>
            <span className="auth-badge">
              {/* Lightning / bolt outline */}
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>
              Always available
            </span>
          </div>

          {/* Buttons — both ghost white-border style */}
          <div className="auth-buttons">
            <button
              className="auth-btn auth-btn--ghost"
              onClick={() => handleGoogle('create')}
              disabled={!!loading}
            >
              {loading === 'create' ? <span className="auth-spinner" /> : <GoogleIcon />}
              <span>Create Account</span>
            </button>

            <button
              className="auth-btn auth-btn--ghost"
              onClick={() => handleGoogle('login')}
              disabled={!!loading}
            >
              {loading === 'login' ? <span className="auth-spinner" /> : <GoogleIcon />}
              <span>Log In</span>
            </button>

            {error && <p className="auth-error">{error}</p>}
            <p className="auth-privacy">Your data stays private. Always.</p>
          </div>

        </div>
      </div>

      {/* ── RIGHT PANEL (50% — transparent spacer, video shows through) ── */}
      <div className="auth-right" />

    </div>
  );
}
