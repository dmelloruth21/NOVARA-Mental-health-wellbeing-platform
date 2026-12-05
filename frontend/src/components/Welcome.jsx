import React, { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import './Welcome.css';

const HEADING        = "Hey! Good to have you here.";
const TYPE_SPEED     = 90;    // ms per character while typing
const DELETE_SPEED   = 50;    // ms per character while deleting
const PAUSE_AFTER_FULL  = 1800; // ms hold when fully typed
const PAUSE_AFTER_EMPTY = 600;  // ms pause before retyping

/**
 * Typewriter hook — driven by a single recursive setTimeout inside a ref.
 * Using a ref-based loop instead of useEffect on [displayed, phase] makes it
 * completely immune to React Strict Mode's double-invoke of effects, which
 * was causing the animation to never start.
 */
function useTypewriter(text) {
  const [displayed, setDisplayed] = useState('');
  const stateRef   = useRef({ index: 0, deleting: false });
  const timerRef   = useRef(null);
  const mountedRef = useRef(true);

  const prefersReduced =
    typeof window !== 'undefined' &&
    window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  useEffect(() => {
    mountedRef.current = true;

    if (prefersReduced) {
      setDisplayed(text);
      return;
    }

    function tick() {
      if (!mountedRef.current) return;
      const s = stateRef.current;

      if (!s.deleting) {
        // — Typing phase —
        if (s.index < text.length) {
          s.index += 1;
          setDisplayed(text.slice(0, s.index));
          timerRef.current = setTimeout(tick, TYPE_SPEED);
        } else {
          // Fully typed — pause then start deleting
          timerRef.current = setTimeout(() => {
            if (!mountedRef.current) return;
            s.deleting = true;
            tick();
          }, PAUSE_AFTER_FULL);
        }
      } else {
        // — Deleting phase —
        if (s.index > 0) {
          s.index -= 1;
          setDisplayed(text.slice(0, s.index));
          timerRef.current = setTimeout(tick, DELETE_SPEED);
        } else {
          // Fully deleted — pause then restart
          timerRef.current = setTimeout(() => {
            if (!mountedRef.current) return;
            s.deleting = false;
            tick();
          }, PAUSE_AFTER_EMPTY);
        }
      }
    }

    // Small initial delay so the page paints before animation starts
    timerRef.current = setTimeout(tick, 400);

    return () => {
      mountedRef.current = false;
      if (timerRef.current) clearTimeout(timerRef.current);
    };
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []); // runs once on mount — the loop is self-contained in refs

  return displayed;
}

export default function Welcome() {
  const navigate  = useNavigate();
  const displayed = useTypewriter(HEADING);

  return (
    <div className="welcome-wrapper">

      {/* ── Full-screen video background ── */}
      <video
        className="welcome-video-bg"
        autoPlay
        muted
        loop
        playsInline
        disablePictureInPicture
      >
        {/* path matches exact folder name in public/ */}
        <source src="/Start Page Video/starting vid.mp4" type="video/mp4" />
      </video>

      {/* ── Dark overlay on top of video ── */}
      <div className="welcome-overlay" />

      {/* ── Subtle green blobs ── */}
      <div className="welcome-blob welcome-blob--1" />
      <div className="welcome-blob welcome-blob--2" />

      {/* ── Main content ── */}
      <div className="welcome-content">

        {/* Heart outline icon — no background, just white stroke */}
        <div className="welcome-icon">
          <svg className="welcome-icon-svg" viewBox="0 0 24 24" fill="none" strokeLinecap="round" strokeLinejoin="round">
            <path d="M12 21.35l-1.45-1.32C5.4 15.36 2 12.28 2 8.5
                     2 5.42 4.42 3 7.5 3c1.74 0 3.41.81 4.5 2.09
                     C13.09 3.81 14.76 3 16.5 3 19.58 3 22 5.42 22 8.5
                     c0 3.78-3.4 6.86-8.55 11.54L12 21.35z" />
          </svg>
        </div>

        {/* Typewriter heading */}
        <h1 className="welcome-heading" aria-label={HEADING}>
          <span className="welcome-heading-text">{displayed}</span>
          <span className="welcome-cursor" aria-hidden="true">|</span>
        </h1>

        {/* Description — static */}
        <p className="welcome-description">
          Elora is your personal mental wellness companion — a safe,
          judgment-free space to express yourself, track your feelings,
          and discover tools that help you thrive every day.
        </p>

        {/* CTA */}
        <button
          id="welcome-get-started-btn"
          className="welcome-cta"
          onClick={() => navigate('/auth')}
        >
          <span>
            Let's get started
            <span className="welcome-cta-arrow">→</span>
          </span>
        </button>

        {/* Privacy footer */}
        <p className="welcome-footer">
          Your privacy matters — all conversations stay confidential.
        </p>

      </div>
    </div>
  );
}
