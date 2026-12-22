import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import './Onboarding.css';

export default function Onboarding({ authToken }) {
  const navigate = useNavigate();

  // ── Skip onboarding if already completed ──────────────────
  useEffect(() => {
    if (!authToken) return;
    fetch('/api/user/profile', {
      headers: { Authorization: `Bearer ${authToken}` },
    })
      .then((r) => (r.ok ? r.json() : null))
      .then((user) => {
        if (user && (user.onboarding_completed === true || user.onboarding_completed === 'true')) {
          navigate('/dashboard', { replace: true });
        }
      })
      .catch(() => {}); // fail silently — stay on onboarding
  }, [authToken, navigate]);

  const [nickname, setNickname] = useState('');
  const [gender, setGender] = useState('');
  const [saving, setSaving] = useState(false);

  const isSubmitDisabled = saving || !nickname.trim() || !gender;

  const submitOnboarding = async () => {
    if (isSubmitDisabled) return;
    setSaving(true);

    const payload = {
      nickname: nickname.trim(),
      gender,
      onboarding_completed: true,
    };

    // Always save to localStorage for offline/fallback mode
    localStorage.setItem('mockProfile', JSON.stringify(payload));

    if (authToken) {
      try {
        const response = await fetch('/api/user/onboarding', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            Authorization: `Bearer ${authToken}`,
          },
          body: JSON.stringify(payload),
        });

        if (!response.ok) {
          const errorText = await response.text();
          console.error('❌ Failed to save onboarding, status:', response.status, errorText);
        }
      } catch (e) {
        console.error('❌ Failed to save onboarding to backend:', e);
      }
    }

    setSaving(false);
    navigate('/dashboard');
  };

  return (
    <div className="onboarding-page state-neutral">
      <div className="onboarding-card">
        <div>
          <div className="onboarding-header">
            <div className="ob-hello-row">
              <img src="/mascot-transparent.png" alt="Elora" className="ob-hello-mascot" />
              <h2 className="question-number">Hello there!</h2>
            </div>
            <h1 className="question-text">We'd love to know you a little better before we begin</h1>
          </div>

          <div className="form-input-container">
            <div className="form-field">
              <label htmlFor="nickname">What should I call you?</label>
              <input
                type="text"
                id="nickname"
                placeholder="Enter your nickname..."
                value={nickname}
                onChange={(e) => setNickname(e.target.value)}
                maxLength={15}
              />
            </div>

            <div className="form-field">
              <label htmlFor="gender">Gender (for personalized pronouns)</label>
              <select
                id="gender"
                value={gender}
                onChange={(e) => setGender(e.target.value)}
              >
                <option value="">Select gender...</option>
                <option value="Male">Male</option>
                <option value="Female">Female</option>
                <option value="Prefer not to say">Prefer not to say</option>
              </select>
            </div>
          </div>

          <div className="navigation-controls" style={{ justifyContent: 'flex-end' }}>
            <button
              className="btn-nav btn-nav--next"
              onClick={submitOnboarding}
              disabled={isSubmitDisabled}
            >
              {saving ? 'Saving...' : 'Continue →'}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
