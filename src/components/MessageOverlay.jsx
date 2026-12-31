import { useEffect } from 'react'
import { gerberaMessages } from '../message.js'

function GerberaIcon({ color }) {
  const petals = Array.from({ length: 18 }, (_, i) => i * 20)
  return (
    <svg className="message-flower-crest" viewBox="-50 -50 100 100" width="54" height="54" aria-hidden="true">
      {petals.map((deg) => (
        <ellipse
          key={`outer-${deg}`}
          cx="0"
          cy="-26"
          rx="4.6"
          ry="16"
          fill={color}
          opacity="0.9"
          transform={`rotate(${deg})`}
        />
      ))}
      {petals.map((deg) => (
        <ellipse
          key={`inner-${deg}`}
          cx="0"
          cy="-18"
          rx="3.2"
          ry="10"
          fill="#fff5e6"
          opacity="0.6"
          transform={`rotate(${deg + 10})`}
        />
      ))}
      <circle cx="0" cy="0" r="10.5" fill="#d99a3d" />
      <circle cx="0" cy="0" r="6.4" fill="#8b4d24" />
    </svg>
  )
}

export default function MessageOverlay({ index, readIds, onSelect, onClose }) {
  const open = index !== null
  const current = open ? gerberaMessages[index] : gerberaMessages[0]

  useEffect(() => {
    if (!open) return
    const onKey = (e) => {
      if (e.key === 'Escape') onClose()
      if (e.key === 'ArrowRight') onSelect((index + 1) % gerberaMessages.length)
      if (e.key === 'ArrowLeft') onSelect((index - 1 + gerberaMessages.length) % gerberaMessages.length)
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [open, index, onSelect, onClose])

  return (
    <div
      className={`letter-backdrop${open ? ' is-open' : ''}`}
      onClick={onClose}
      aria-hidden={!open}
    >
      <article
        key={current.id}
        className="letter"
        style={{ '--flower-accent': current.accent, '--flower-accent-soft': current.accentSoft }}
        role="dialog"
        aria-modal="true"
        aria-label={current.greeting}
        onClick={(e) => e.stopPropagation()}
      >
        <button type="button" className="letter-close" onClick={onClose} aria-label="Close message">
          ×
        </button>

        <div className="letter-kicker">
          <GerberaIcon color={current.accent} />
          <span className="letter-flower-tag">{current.flowerName}</span>
        </div>

        <h2 className="letter-greeting">{current.greeting}</h2>

        <div className="letter-body">
          {current.paragraphs.map((text, i) => (
            <p className="letter-line" key={i} style={{ animationDelay: `${0.2 + i * 0.35}s` }}>
              {text}
            </p>
          ))}
        </div>

        <p className="letter-closing" style={{ animationDelay: `${0.45 + current.paragraphs.length * 0.35}s` }}>
          {current.closing}
        </p>

        <nav className="letter-nav" aria-label="Switch between the 3 Gerberas">
          <button
            type="button"
            className="letter-nav-btn"
            onClick={() => onSelect((index - 1 + gerberaMessages.length) % gerberaMessages.length)}
          >
            ← Prev
          </button>

          <div className="letter-dots">
            {gerberaMessages.map((m, i) => (
              <button
                key={m.id}
                type="button"
                className={`letter-dot${i === index ? ' is-current' : ''}${readIds.has(m.id) ? ' is-read' : ''}`}
                style={{ '--dot-accent': m.accent }}
                onClick={() => onSelect(i)}
                aria-label={m.flowerName}
                title={m.flowerName}
              />
            ))}
          </div>

          <button
            type="button"
            className="letter-nav-btn"
            onClick={() => onSelect((index + 1) % gerberaMessages.length)}
          >
            Next →
          </button>
        </nav>
      </article>
    </div>
  )
}
