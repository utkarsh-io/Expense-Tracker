import { useState, useEffect, type ReactNode } from 'react'
import { Brand } from '../../components/ui/Brand'

const slides = [
  {
    eyebrow: 'expense tracking',
    headline: 'Split bills\nwithout the\nawkward math.',
    sub: 'Add expenses in seconds by typing, speaking, or photographing a receipt. Hisab handles the rest.',
    illo: 0,
  },
  {
    eyebrow: 'fair splits',
    headline: 'Equal, exact,\nor percentage.\nYour call.',
    sub: 'Choose how to split any bill. Hisab calculates everyone’s share instantly.',
    illo: 1,
  },
  {
    eyebrow: 'settle up',
    headline: 'Fewest transfers\nto zero.\nAlways.',
    sub: 'Smart settlement algorithm finds the shortest path so everyone settles up quickly.',
    illo: 2,
  },
]

export function AuthLayout({
  children,
  title,
  subtitle,
  minimalHeader = false,
}: {
  children: ReactNode
  title: string
  subtitle: string
  minimalHeader?: boolean
}) {
  const [currentSlide, setCurrentSlide] = useState(0)

  useEffect(() => {
    const timer = setInterval(() => {
      setCurrentSlide((prev) => (prev + 1) % slides.length)
    }, 4500)
    return () => clearInterval(timer)
  }, [])

  const slide = slides[currentSlide]

  return (
    <div className="auth-page-wrapper">
      <div className="auth-container">
        
        {/* Left Side: Editorial Slider (Desktop) */}
        <div className="auth-feature-panel">
          <div className="auth-brand-row">
            <Brand />
          </div>

          <div className="auth-slide-body">
            {/* Vector Illustration */}
            <div className="auth-illo-stage">
              {slide.illo === 0 && (
                <svg width="150" height="120" viewBox="0 0 150 120" fill="none">
                  <rect x="42" y="16" width="66" height="92" rx="5" fill="rgba(26,18,9,0.06)" />
                  <path d="M45 10 L105 10 L105 96 L99 92 L93 96 L87 92 L81 96 L75 92 L69 96 L63 92 L57 96 L51 92 L45 96 Z" fill="#FFFFFF" stroke="#DDD5C8" strokeWidth="1.5" />
                  <rect x="53" y="20" width="30" height="5" rx="2.5" fill="var(--accent)" />
                  <rect x="53" y="32" width="44" height="4" rx="2" fill="#E8E2D8" />
                  <rect x="53" y="41" width="32" height="4" rx="2" fill="#E8E2D8" />
                  <rect x="53" y="50" width="38" height="4" rx="2" fill="#E8E2D8" />
                  <line x1="53" y1="62" x2="97" y2="62" stroke="#8C7B6A" strokeWidth="1.5" strokeDasharray="3 3" />
                  <rect x="53" y="72" width="22" height="5" rx="2.5" fill="#1A1209" />
                  <rect x="85" y="72" width="12" height="5" rx="2.5" fill="var(--accent)" />
                  <g transform="translate(98, 36)">
                    <circle cx="15" cy="15" r="13" fill="var(--accent)" stroke="#FFFFFF" strokeWidth="2" />
                    <text x="15" y="19" textAnchor="middle" fill="#FFFFFF" fontSize="11" fontWeight="800" fontFamily="system-ui">½</text>
                  </g>
                  <g transform="translate(18, 52)">
                    <circle cx="14" cy="14" r="12" fill="#1A1209" stroke="#FFFFFF" strokeWidth="2" />
                    <text x="14" y="18" textAnchor="middle" fill="#FFFFFF" fontSize="10" fontWeight="700" fontFamily="system-ui">½</text>
                  </g>
                </svg>
              )}

              {slide.illo === 1 && (
                <svg width="150" height="120" viewBox="0 0 150 120" fill="none">
                  <rect x="45" y="104" width="60" height="8" rx="4" fill="#1A1209" />
                  <path d="M58 104 L65 96 L85 96 L92 104 Z" fill="#1A1209" />
                  <rect x="72.5" y="28" width="5" height="68" rx="2.5" fill="#1A1209" />
                  <circle cx="75" cy="23" r="6" fill="var(--accent)" />
                  <circle cx="75" cy="23" r="2.5" fill="#FFFFFF" />
                  <line x1="24" y1="26" x2="126" y2="32" stroke="#1A1209" strokeWidth="3.5" strokeLinecap="round" />
                  <circle cx="75" cy="29" r="4.5" fill="#1A1209" />
                  <line x1="24" y1="26" x2="10" y2="64" stroke="#8C7B6A" strokeWidth="1.2" />
                  <line x1="24" y1="26" x2="38" y2="64" stroke="#8C7B6A" strokeWidth="1.2" />
                  <path d="M9 64 C9 79 39 79 39 64 Z" fill="#FFFFFF" stroke="#1A1209" strokeWidth="2.5" />
                  <circle cx="24" cy="62" r="6.5" fill="var(--accent)" />
                  <text x="24" y="66" textAnchor="middle" fill="#FFFFFF" fontSize="8" fontWeight="900" fontFamily="system-ui">₹</text>
                  <line x1="126" y1="32" x2="112" y2="70" stroke="#8C7B6A" strokeWidth="1.2" />
                  <line x1="126" y1="32" x2="140" y2="70" stroke="#8C7B6A" strokeWidth="1.2" />
                  <path d="M111 70 C111 85 141 85 141 70 Z" fill="#FFFFFF" stroke="#1A1209" strokeWidth="2.5" />
                  <circle cx="126" cy="68" r="6.5" fill="#1A1209" />
                  <text x="126" y="72" textAnchor="middle" fill="#FFFFFF" fontSize="8" fontWeight="900" fontFamily="system-ui">₹</text>
                </svg>
              )}

              {slide.illo === 2 && (
                <svg width="150" height="120" viewBox="0 0 150 120" fill="none">
                  <circle cx="32" cy="58" r="22" fill="var(--accent)" />
                  <text x="32" y="64" textAnchor="middle" fill="#FFFFFF" fontSize="14" fontWeight="800" fontFamily="system-ui">A</text>
                  <text x="32" y="93" textAnchor="middle" fill="#8C7B6A" fontSize="10" fontWeight="600" fontFamily="system-ui">pays</text>
                  <path d="M58 48 C68 36 82 36 92 46" stroke="var(--accent)" strokeWidth="2.5" strokeLinecap="round" fill="none" />
                  <polygon points="94,42 96,50 88,48" fill="var(--accent)" />
                  <g transform="translate(53, 56)">
                    <rect x="0" y="0" width="44" height="20" rx="10" fill="#FFFFFF" stroke="#DDD5C8" strokeWidth="1.5" />
                    <text x="22" y="14" textAnchor="middle" fill="#1A1209" fontSize="10" fontWeight="700" fontFamily="system-ui">₹ 450</text>
                  </g>
                  <circle cx="118" cy="58" r="22" fill="#1A1209" />
                  <text x="118" y="64" textAnchor="middle" fill="#FFFFFF" fontSize="14" fontWeight="800" fontFamily="system-ui">B</text>
                  <text x="118" y="93" textAnchor="middle" fill="#8C7B6A" fontSize="10" fontWeight="600" fontFamily="system-ui">settled</text>
                  <circle cx="132" cy="44" r="8" fill="#1E824C" stroke="#FFFFFF" strokeWidth="2" />
                  <path d="M129 44 L131.5 46.5 L135.5 42" stroke="#FFFFFF" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
                </svg>
              )}
            </div>

            <p className="auth-eyebrow">{slide.eyebrow}</p>
            <h2 className="auth-display-title">
              {slide.headline.split('\n').map((line, i) => (
                <span key={i}>{line}<br /></span>
              ))}
            </h2>
            <p className="auth-sub">{slide.sub}</p>
          </div>

          {/* Dots Indicator */}
          <div className="auth-dots-row">
            {slides.map((_, index) => (
              <button
                key={index}
                className={`auth-dot${index === currentSlide ? ' active' : ''}`}
                onClick={() => setCurrentSlide(index)}
                aria-label={`Slide ${index + 1}`}
                type="button"
              />
            ))}
          </div>
        </div>

        {/* Right Side: Form Card */}
        <div className="auth-form-panel">
          {!minimalHeader && (
            <div className="auth-mobile-header">
              <Brand />
            </div>
          )}

          <div className="auth-form-header">
            {!minimalHeader && <p className="auth-eyebrow">hisab account</p>}
            <h1>{title}</h1>
            <p className="auth-form-sub">{subtitle}</p>
          </div>

          {children}
        </div>

      </div>
    </div>
  )
}
