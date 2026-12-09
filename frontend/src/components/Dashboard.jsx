import React, { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import AnimatedMascot from './AnimatedMascot';
import './Dashboard.css';

const GENDER_LABELS = {
  male: 'He/Him',
  female: 'She/Her',
  'non-binary': 'They/Them',
  'prefer-not': 'Prefer not to say',
  other: 'Other',
};

function getGenderLabel(raw) {
  if (!raw) return 'Prefer not to say';
  const key = raw.toLowerCase().replace(/\s+/g, '-');
  return GENDER_LABELS[key] || raw;
}

// Custom hook for scroll-triggered fade-in animations
function useScrollReveal(threshold = 0.15) {
  const ref = useRef(null);
  const [visible, setVisible] = useState(false);

  useEffect(() => {
    const observer = new IntersectionObserver(
      ([entry]) => {
        if (entry.isIntersecting) {
          setVisible(true);
          observer.disconnect(); // Only animate once
        }
      },
      { threshold }
    );
    if (ref.current) observer.observe(ref.current);
    return () => observer.disconnect();
  }, [threshold]);

  return [ref, visible];
}

export default function Dashboard({ authToken, currentUser, onLogout }) {
  const navigate = useNavigate();
  const [scrolled, setScrolled] = useState(false);
  const [activeSection, setActiveSection] = useState('hero');
  const [profileOpen, setProfileOpen] = useState(false);
  const profileDropdownRef = useRef(null);

  // Close dropdown when clicking outside
  useEffect(() => {
    function handleClickOutside(e) {
      if (profileDropdownRef.current && !profileDropdownRef.current.contains(e.target)) {
        setProfileOpen(false);
      }
    }
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  // User profile
  const [profile, setProfile] = useState({
    nickname: 'Friend',
    gender: 'Prefer not to say',
    answers: {}
  });

  useEffect(() => {
    const fetchProfile = async () => {
      if (!authToken) {
        const mockProfile = localStorage.getItem('mockProfile');
        if (mockProfile) {
          const data = JSON.parse(mockProfile);
          setProfile({
            nickname: data.nickname || 'Friend',
            gender: data.gender || 'Prefer not to say',
            answers: data.answers || {}
          });
        }
        return;
      }
      try {
        const res = await fetch('/api/user/profile', {
          headers: { 'Authorization': `Bearer ${authToken}` }
        });
        if (res.ok) {
          const data = await res.json();
          console.log('📊 Profile data received from backend:', data);
          setProfile({
            nickname: data.nickname || data.name || 'Friend',
            gender: data.gender || 'Prefer not to say',
            answers: data.answers || {}
          });
          console.log('✅ Profile state updated:', {
            nickname: data.nickname || data.name || 'Friend',
            gender: data.gender || 'Prefer not to say'
          });
        } else {
          console.error('❌ Failed to fetch profile, status:', res.status);
        }
      } catch (err) {
        console.error('❌ Profile fetch error:', err);
        console.warn("Operating in mock mode.");
      }
    };
    fetchProfile();
  }, [authToken]);

  // Navbar scroll shadow effect + active section detection
  useEffect(() => {
    const handleScroll = () => {
      setScrolled(window.scrollY > 20);

      // Detect active section for nav highlight
      const sections = ['hero', 'insights', 'blogs'];
      for (const id of sections) {
        const el = document.getElementById(`section-${id}`);
        if (el) {
          const rect = el.getBoundingClientRect();
          if (rect.top <= 100 && rect.bottom >= 100) {
            setActiveSection(id);
            break;
          }
        }
      }
    };
    window.addEventListener('scroll', handleScroll, { passive: true });
    return () => window.removeEventListener('scroll', handleScroll);
  }, []);

  const scrollTo = (id) => {
    const el = document.getElementById(`section-${id}`);
    if (el) {
      el.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  };

  // ---------- Blogs Section ----------
  const [activeBlog, setActiveBlog] = useState(null);

  const blogsData = [
    {
      id: 'imposter-syndrome',
      title: 'The Imposter in the Lecture Hall: Overcoming Academic Self-Doubt',
      author: 'Dr. Liam Peterson (University Counselor)',
      readTime: '5 mins',
      category: 'Self Doubt',
      image: '/blog_imposter.png',
      summary: 'Surrounded by highly ambitious peers, it is easy to feel like an academic fraud. Learn why this happens and how to overcome it.',
      content: [
        'Walking into a crowded university lecture hall can trigger a silent, heavy question: "Do I really belong here, or did the admissions office make a mistake?" If you have ever felt like an academic fraud waiting to be unmasked, you are experiencing Imposter Syndrome. Despite earning your place through hard work and capability, self-doubt whispers that your successes are merely the result of luck or timing.',
        'Psychologists explain that imposter syndrome is especially rampant in high-achievement environments. College brings together top students who are used to being at the head of their class. When surrounded by equally talented peers, it is easy to compare your internal insecurities ("the behind-the-scenes footage") with their polished outer achievements ("the highlight reel"). This cognitive distortion breeds the belief that everyone else is navigating the academic rigor effortlessly while you are barely keeping your head above water.',
        'Overcoming this mindset begins with externalizing your thoughts. Sharing these feelings of self-doubt with trusted friends or campus counselors usually reveals a freeing truth: almost everyone is experiencing similar feelings. Additionally, shifting your mindset from "proving your intelligence" to "growing your capabilities" turns academic challenges from threats into opportunities. Documenting your achievements, accepting constructive criticism without taking it as personal failure, and letting go of the need for perfect grades are crucial steps toward feeling confident in your academic skin.'
      ]
    },
    {
      id: 'campus-loneliness',
      title: "Beyond the Perfect Feed: Navigating 'FOMO' and Campus Loneliness",
      author: 'Priya Nair (Student Wellness Coordinator)',
      readTime: '6 mins',
      category: 'Connection',
      image: '/blog_fomo.png',
      summary: 'It is common to feel isolated even on a crowded campus. Here is how to navigate social anxiety and build authentic relationships.',
      content: [
        'College is often marketed as the most social, exciting four years of your life, filled with friendships, events, and endless laughter. However, the reality for many students is a quiet room, a glowing smartphone, and a heavy sense of isolation. Standing in the middle of a bustling campus plaza and feeling entirely alone is a paradox that millions of students experience each semester, yet rarely speak about.',
        'Social media acts as a powerful multiplier for the Fear of Missing Out (FOMO). Scrolling through Instagram or Snapchat shows peers attending parties, study groups, and weekend trips, creating the illusion of a flawless, high-energy lifestyle. What these feeds exclude is the quiet downtime, the homesickness, and the effort required to build those relationships. When you measure your daily life against these curated digital snapshots, a deep feeling of exclusion and loneliness sets in.',
        'Building meaningful connections requires swapping surface-level digital interactions for low-pressure real-life connections. Authentic friendships aren\'t built overnight; they grow through shared vulnerability and repeated, small interactions. Try joining a student club, attending a wellness workshop, or simply asking a classmate to grab coffee. Reclaim your focus by limiting screen time and acknowledging that everyone is searching for connection. You don\'t need a massive social circle—just a few genuine, supportive connections.'
      ]
    },
    {
      id: 'perfectionism-trap',
      title: "The Perfectionism Trap: Why Your GPA Doesn't Define You",
      author: 'Dr. Elizabeth Thorne (Clinical Psychologist)',
      readTime: '5 mins',
      category: 'Self-Worth',
      image: 'https://images.unsplash.com/photo-1516321318423-f06f85e504b3?auto=format&fit=crop&q=80&w=800',
      summary: 'When academic success becomes your sole identity, setbacks feel catastrophic. Discover how to practice healthy self-worth.',
      content: [
        'For many college students, self-worth is directly tied to their grade point average. A bad test score or a critical essay review doesn\'t just feel like a minor setback; it feels like a total failure of character. This is the perfectionism trap—a toxic mindset that tells you that you must be flawless in every academic pursuit to be considered valuable or worthy of respect.',
        'There is a critical difference between healthy striving and toxic perfectionism. Healthy striving is internally motivated; it focuses on personal growth, curiosity, and the satisfaction of learning. Perfectionism, on the other hand, is externally driven by a fear of failure, judgment, and the need to protect a fragile sense of self-worth. When your entire identity is built on a series of A\'s, you live in constant state of threat-response, which floods your system with cortisol and paralyzes your potential.',
        'To break free, you must practice separating your performance from your identity. Work on adopting the "good enough" rule: doing your best within a reasonable time limit and then moving on. Cultivate hobbies and interests that have no grades or evaluation metrics associated with them—like painting, playing a casual sport, or cooking. Most importantly, practice self-compassion: when you make a mistake, treat yourself with the same kindness and understanding you would offer a friend.'
      ]
    },
    {
      id: 'midterm-meltdown',
      title: 'Mastering the Midterm Meltdown: Science-Backed Study Rhythms',
      author: 'Prof. Derek Cho (Learning Sciences Researcher)',
      readTime: '4 mins',
      category: 'Study Habits',
      image: 'https://images.unsplash.com/photo-1513258496099-48168024aec0?auto=format&fit=crop&q=80&w=800',
      summary: 'All-nighters and constant cramming spike stress and reduce recall. Learn how to optimize study sessions with mental calm.',
      content: [
        'As midterms approach, campus libraries fill up, coffee sales skyrocket, and sleep schedules collapse. The traditional response to academic stress is to pull all-nighters, cramming information into your brain in high-intensity marathons. While this might feel productive, neuroscience reveals that sleep deprivation and stress hormones like cortisol actively block memory consolidation and critical thinking.',
        'A smarter, healthier approach is to work in harmony with your brain\'s natural cognitive cycles. The brain can only maintain high levels of focus for about 45 to 60 minutes before its attention span declines. Incorporating structured study sessions, such as the Pomodoro Technique (25 minutes of work followed by 5 minutes of rest), prevents burnout and keeps your mental pathways clear. During rest intervals, walk away from screens to let your default mode network process the information.',
        'Additionally, swap passive reviewing (like rereading highlighted textbooks) for active retrieval practices, such as flashcards, self-quizzing, and explaining concepts to a friend. These active recall methods build stronger neural pathways. Finally, manage test anxiety by integrating simple breathing exercises, like box breathing, before an exam. Spaced study habits, combined with restful sleep and stress management, lead to far better results than any coffee-fueled all-nighter ever could.'
      ]
    },
    {
      id: 'digital-detox',
      title: 'The Quiet Power of Logging Off: A Student\'s Guide to Digital Detox',
      author: 'Maya Fernandez (Digital Wellness Coach)',
      readTime: '5 mins',
      category: 'Digital Wellness',
      image: 'https://images.unsplash.com/photo-1512941937669-90a1b58e7e9c?auto=format&fit=crop&q=80&w=800',
      summary: 'Constant notifications and endless scrolling are silently draining your focus and mental health. Here\'s how to reclaim your calm.',
      content: [
        'The average college student spends over seven hours a day staring at screens — lectures on laptops, notes on tablets, social media on phones. While technology is undeniably useful, this relentless digital saturation is quietly eroding attention spans, disrupting sleep patterns, and amplifying anxiety. The pings, notifications, and infinite scroll features are not accidental; they are engineered to keep you hooked.',
        'A digital detox does not mean throwing your phone into a river. It means setting intentional boundaries with technology to protect your mental bandwidth. Start small: designate the first 30 minutes after waking up as a no-phone zone. Replace that morning scroll session with something grounding — a short walk, journaling, or simply enjoying your breakfast without a screen. Research shows that checking social media first thing floods the brain with stimulation before it has had a chance to settle, priming you for a reactive and anxious day.',
        'Longer detox periods, like a full weekend offline, can produce profound results. Students who have experimented with 48-hour digital breaks report feeling more present, more creative, and significantly less anxious. The world will not fall apart while you are offline. Your emails will wait. Your story views can wait. What cannot wait is your mental health. Practice logging off with the same intention you bring to logging in.'
      ]
    },
    {
      id: 'grief-and-change',
      title: 'Grieving the Life You Planned: Coping with Unexpected Change',
      author: 'Dr. Amara Singh (Counseling Psychologist)',
      readTime: '6 mins',
      category: 'Resilience',
      image: 'https://images.unsplash.com/photo-1499728603263-13726abce5fd?auto=format&fit=crop&q=80&w=800',
      summary: 'When life takes an unexpected turn, it is okay to mourn what could have been. Learning to grieve change is a path to true resilience.',
      content: [
        'College is built on a foundation of plans — planned majors, planned friendships, planned futures. But life rarely follows the script. A failed exam, a broken relationship, a sudden family crisis, or a forced change of direction can shatter the vision you held for yourself. What many students do not realize is that this experience is a form of grief. You are mourning a version of your life that will no longer exist, and that loss deserves to be acknowledged.',
        'Psychologists recognize that grief is not limited to the death of a person. We grieve identities, opportunities, relationships, and futures. The stages of grief — denial, anger, bargaining, depression, and acceptance — apply just as powerfully to life transitions as they do to bereavement. When a student switches their major under pressure, loses a scholarship, or ends a long-term relationship, the emotional fallout can be just as complex and disorienting as any traditional loss.',
        'Processing this kind of grief begins with giving yourself explicit permission to feel it. Resist the cultural pressure to "move on quickly" or "look on the bright side." Allow yourself to sit with the disappointment fully, ideally with a trusted friend, mentor, or therapist. Then, gradually, begin to explore what new possibilities exist within the changed landscape of your life. Resilience is not about pretending the loss did not hurt — it is about slowly, gently, building something meaningful in its wake.'
      ]
    }
  ];



  // Scroll reveal refs
  const [aboutRef, aboutVisible] = useScrollReveal();
  const [featuresRef, featuresVisible] = useScrollReveal();
  const [insightsRef, insightsVisible] = useScrollReveal();
  const [blogsRef, blogsVisible] = useScrollReveal();



  return (
    <div className="hub-wrapper">

      {/* ──────── Sticky Nav Bar ──────── */}
      <nav className={`hub-navbar ${scrolled ? 'scrolled' : ''}`}>
        <div className="hub-logo">
          <img src="/mascot-transparent.png" alt="Elora mascot" className="hub-logo-icon-img" />
          <span className="hub-logo-text">Elora</span>
        </div>

        <div className="hub-nav-links">
          {[
            { id: 'hero', label: 'Home' },
            { id: 'insights', label: 'My Insights' },
            { id: 'blogs', label: 'Blogs to Read' }
          ].map(({ id, label }) => (
            <button
              key={id}
              className={`nav-link-btn ${activeSection === id ? 'active' : ''}`}
              onClick={() => scrollTo(id)}
            >
              {label}
            </button>
          ))}
        </div>

        <div className="hub-nav-actions">
          <div className="profile-menu-wrapper" ref={profileDropdownRef}>
            <button
              className="hub-auth-btn profile-trigger-btn"
              onClick={() => setProfileOpen((prev) => !prev)}
            >
              <span className="profile-avatar-dot">👤</span>
              <span className="profile-btn-name">{profile.nickname}</span>
              <span className={`profile-chevron ${profileOpen ? 'open' : ''}`}>▾</span>
            </button>

            {profileOpen && (
              <div className="profile-dropdown">
                <div className="profile-dropdown-header">
                  <div className="profile-dropdown-avatar">
                    {profile.nickname.charAt(0).toUpperCase()}
                  </div>
                  <div className="profile-dropdown-info">
                    <span className="profile-dropdown-name">{profile.nickname}</span>
                    <span className="profile-dropdown-gender">{getGenderLabel(profile.gender)}</span>
                  </div>
                </div>
                <div className="profile-dropdown-divider" />
                <button
                  className="profile-dropdown-logout"
                  onClick={async () => {
                    setProfileOpen(false);
                    if (onLogout) await onLogout();
                    navigate('/');
                  }}
                >
                  🚪 Log Out
                </button>
              </div>
            )}
          </div>
        </div>
      </nav>

      {/* ──────── HERO SECTION ──────── */}
      <section id="section-hero" className="hub-section section-hero">
        <div className="hero-bg-blobs">
          <div className="blob blob-1" />
          <div className="blob blob-2" />
          <div className="blob blob-3" />
        </div>
        <div className="hero-content">
          <h1 className="hero-title">
            <span className="hero-brand">Elora</span>
          </h1>
          <h2 className="hero-subtitle">Your AI Companion for Mental & Emotional Health</h2>

          <div className="hero-mascot-container">
            <AnimatedMascot showBubble={false} showWaveEmoji={false} size={240} />
          </div>

          <button className="hero-cta-btn" onClick={() => navigate('/chat?tab=chat')}>
            💬 Talk to me
          </button>

          <p className="hero-tagline">
            Elora is here for you <strong>24/7</strong> — like a friend who listens, a coach who guides, and a bridge to support when you need one. Private and judgment-free!
          </p>

          <div className="hero-stats">
            <div className="hero-stat">
              <span className="stat-num">24/7</span>
              <span className="stat-label">Always here</span>
            </div>
            <div className="hero-stat-divider" />
            <div className="hero-stat">
              <span className="stat-num">100%</span>
              <span className="stat-label">Judgment-free</span>
            </div>
            <div className="hero-stat-divider" />
            <div className="hero-stat">
              <span className="stat-num stat-icon">
                <svg viewBox="0 0 24 24" fill="currentColor" width="32" height="32" xmlns="http://www.w3.org/2000/svg">
                  <path d="M18 8h-1V6A5 5 0 0 0 7 6v2H6a2 2 0 0 0-2 2v10a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V10a2 2 0 0 0-2-2zm-6 9a2 2 0 1 1 0-4 2 2 0 0 1 0 4zm3.1-9H8.9V6a3.1 3.1 0 0 1 6.2 0v2z"/>
                </svg>
              </span>
              <span className="stat-label">Private & safe</span>
            </div>
          </div>

          <div className="scroll-indicator" onClick={() => scrollTo('insights')}>
            <span>Scroll to explore</span>
            <div className="scroll-arrow">↓</div>
          </div>
        </div>
      </section>

      {/* ──────── ABOUT VIDEO SECTION ──────── */}
      <section id="section-about" className="hub-section section-about">
        <div ref={aboutRef} className={`reveal-wrapper ${aboutVisible ? 'revealed' : ''}`}>
          <h2 className="about-title">Meet Elora</h2>
          <p className="about-desc">
            I've been through tough times—feeling alone, overwhelmed and stuck in patterns that didn't help.<br />
            With the right support, I learned to understand myself and heal. Now, I'm here for you. To listen, to<br />
            guide and to be by your side—anytime, anywhere.
          </p>
          <h3 className="about-subtitle">Your AI-Powered Mental Health Companion.</h3>
          
          <div className="about-video-container">
            {/* Video Placeholder */}
            <div className="video-placeholder">
              <span className="play-icon">▶</span>
              <p>Video coming soon</p>
            </div>
          </div>
        </div>
      </section>

      {/* ──────── PLATFORM FEATURES ──────── */}
      <section id="section-features" className="hub-section section-features">
        <div ref={featuresRef} className={`reveal-wrapper ${featuresVisible ? 'revealed' : ''}`}>
          <h2 className="section-title">Our mental health wellness platform provides you </h2>
          
          <div className="features-grid">
            <div className="feature-card" onClick={() => navigate('/chat?tab=chat')}>
              <span className="feature-icon">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" width="40" height="40">
                  <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>
                  <circle cx="12" cy="10" r="1" fill="currentColor"/><circle cx="8" cy="10" r="1" fill="currentColor"/><circle cx="16" cy="10" r="1" fill="currentColor"/>
                </svg>
              </span>
              <h3>Chat with AI</h3>
              <p>Deep empathy and smart insights, available 24/7.</p>
            </div>
            <div className="feature-card" onClick={() => navigate('/chat?tab=self-tests')}>
              <span className="feature-icon">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" width="40" height="40">
                  <path d="M9 5H7a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V7a2 2 0 0 0-2-2h-2"/>
                  <rect x="9" y="3" width="6" height="4" rx="1"/>
                  <line x1="9" y1="12" x2="15" y2="12"/><line x1="9" y1="16" x2="13" y2="16"/>
                </svg>
              </span>
              <h3>Self Tests</h3>
              <p>Discover insights about your habits and mental health.</p>
            </div>
            <div className="feature-card" onClick={() => navigate('/chat?tab=counselor')}>
              <span className="feature-icon">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" width="40" height="40">
                  <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/>
                  <circle cx="12" cy="7" r="4"/>
                  <path d="M16 3.13a4 4 0 0 1 0 7.75"/>
                </svg>
              </span>
              <h3>Talk to counsellor</h3>
              <p>Match with experts aligned to your personality.</p>
            </div>
            <div className="feature-card" onClick={() => navigate('/chat?tab=self-care')}>
              <span className="feature-icon">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" width="40" height="40">
                  <path d="M12 2a9 9 0 0 1 6.219 2.5C19.943 7.5 20 12 20 12c0 4-2 7-8 9-6-2-8-5-8-9 0 0 .057-4.5 1.781-7.5A9 9 0 0 1 12 2z"/>
                  <path d="M12 7v5l3 3"/>
                </svg>
              </span>
              <h3>Wellness corner</h3>
              <p>Tools to improve concentration and help you feel in control.</p>
            </div>
            <div className="feature-card" onClick={() => scrollTo('blogs')}>
              <span className="feature-icon">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" width="40" height="40">
                  <path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/>
                  <path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/>
                  <line x1="8" y1="7" x2="16" y2="7"/><line x1="8" y1="11" x2="16" y2="11"/><line x1="8" y1="15" x2="12" y2="15"/>
                </svg>
              </span>
              <h3>Read our blogs</h3>
              <p>Thought-provoking articles, advice, and stories curated for college students.</p>
            </div>
            <div className="feature-card" onClick={() => navigate('/chat?tab=plan')}>
              <span className="feature-icon">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" width="40" height="40">
                  <rect x="3" y="4" width="18" height="18" rx="2"/>
                  <line x1="16" y1="2" x2="16" y2="6"/>
                  <line x1="8" y1="2" x2="8" y2="6"/>
                  <line x1="3" y1="10" x2="21" y2="10"/>
                  <line x1="8" y1="14" x2="8.01" y2="14"/><line x1="12" y1="14" x2="12.01" y2="14"/><line x1="16" y1="14" x2="16.01" y2="14"/>
                  <line x1="8" y1="18" x2="8.01" y2="18"/><line x1="12" y1="18" x2="12.01" y2="18"/>
                </svg>
              </span>
              <h3>Plan ur day</h3>
              <p>Organise your tasks, set priorities and build healthy daily routines.</p>
            </div>
          </div>
        </div>
      </section>

      {/* ──────── INSIGHTS SECTION ──────── */}
      <section id="section-insights" className="hub-section section-insights">
        <div ref={insightsRef} className={`reveal-wrapper ${insightsVisible ? 'revealed' : ''}`}>
          <div className="section-label">Personalized for You</div>
          <h2 className="section-title">Your Wellness Insights</h2>
          <p className="section-sub">Curated based on your onboarding answers</p>

          <div className="insights-grid">
            {profile.answers[1] && profile.answers[1].choice === 'Yes' && (
              <div className="insight-card">
                <span className="insight-tag tag-amber">Energy</span>
                <h3>Boost Your Vitality</h3>
                <p>Since you've been feeling low on energy, try micro-movements — a 5-minute walk every hour can dramatically lift your mood and energy levels.</p>
              </div>
            )}
            {profile.answers[5] && profile.answers[5].choice === 'Yes' && (
              <div className="insight-card">
                <span className="insight-tag tag-red">Compassion</span>
                <h3>Quiet Your Inner Critic</h3>
                <p>Practice the <em>Self-Compassion Pause</em>: treat yourself with the exact same kindness you would show a dear friend in this moment.</p>
              </div>
            )}
            {profile.answers[6] && profile.answers[6].choice === 'Yes' && (
              <div className="insight-card">
                <span className="insight-tag tag-blue">Mindfulness</span>
                <h3>Break Rumination Loops</h3>
                <p>For looping overthinking, try <em>Cognitive Shifting</em>: write the thoughts down, close the journal, then do a brief physical task to reset.</p>
              </div>
            )}
            <div className="insight-card">
              <span className="insight-tag tag-green">Rest</span>
              <h3>Improve Your Sleep Rhythm</h3>
              <p>Protect your biological clock by turning off screens 45 minutes before bed. Swap scrolling for simple stretching or light reading.</p>
            </div>
            <div className="insight-card">
              <span className="insight-tag tag-purple">Focus</span>
              <h3>Bite-Sized Goal Setting</h3>
              <p>Keep goals incredibly low-pressure. Break each item into tiny 10-minute sprints — this prevents overwhelm and builds momentum.</p>
            </div>
          </div>
        </div>
      </section>

      {/* ──────── BLOGS TO READ SECTION ──────── */}
      <section id="section-blogs" className="hub-section section-blogs">
        <div ref={blogsRef} className={`reveal-wrapper ${blogsVisible ? 'revealed' : ''}`}>
          <div className="section-label">Read and Reflect</div>
          <h2 className="section-title">Blogs to Read</h2>
          <p className="section-sub">Thought-provoking resources to support your mental health and college journey</p>

          <div className="blogs-grid">
            {blogsData.map((blog) => (
              <div key={blog.id} className="blog-card" onClick={() => setActiveBlog(blog)}>
                <div className="blog-card-image-wrapper">
                  <img src={blog.image} alt={blog.title} className="blog-card-img" />
                  <div className="blog-card-image-overlay" />
                </div>
                <div className="blog-card-content">
                  <span className="blog-category-tag">{blog.category}</span>
                  <h3 className="blog-card-title">{blog.title}</h3>
                  <p className="blog-card-summary">{blog.summary}</p>
                  <div className="blog-card-footer">
                    <span className="blog-author">{blog.author}</span>
                    <span className="blog-readtime">⏱️ {blog.readTime}</span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ──────── BLOG READER MODAL ──────── */}
      {activeBlog && (
        <div className="blog-modal-overlay" onClick={() => setActiveBlog(null)}>
          <div className="blog-modal-content" onClick={(e) => e.stopPropagation()}>
            <button className="blog-modal-close-btn" onClick={() => setActiveBlog(null)}>×</button>
            <div 
              className="blog-modal-header-hero" 
              style={{ backgroundImage: `url(${activeBlog.image})` }}
            >
              <div className="blog-modal-hero-overlay" />
              <div className="blog-modal-hero-text">
                <span className="blog-modal-category">{activeBlog.category}</span>
                <h1 className="blog-modal-title">{activeBlog.title}</h1>
                <div className="blog-modal-meta">
                  <span>Written by {activeBlog.author}</span>
                  <span className="meta-dot">•</span>
                  <span>{activeBlog.readTime} read</span>
                </div>
              </div>
            </div>
            <div className="blog-modal-body">
              {activeBlog.content.map((paragraph, index) => (
                <p key={index} className="blog-modal-paragraph">{paragraph}</p>
              ))}
            </div>
            <div className="blog-modal-footer">
              <button className="blog-modal-back-btn" onClick={() => setActiveBlog(null)}>
                Close Article
              </button>
            </div>
          </div>
        </div>
      )}

      {/* ──────── FOOTER ──────── */}
      <footer className="hub-footer">
        <div className="hub-footer-logo">🌿 Elora</div>
        <p className="hub-footer-tagline">Made with ❤️ for your mental wellness journey</p>
      </footer>

    </div>
  );
}
