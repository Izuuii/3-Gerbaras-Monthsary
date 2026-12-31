// Custom blooming 3-Gerbera sunlit loading screen animation.
function BloomingGerbera({ color, innerColor, className }) {
  const petals = Array.from({ length: 16 }, (_, i) => i * 22.5)
  return (
    <svg className={`loader-bloom ${className}`} viewBox="-50 -50 100 100" aria-hidden="true">
      <g className="loader-petals-outer">
        {petals.map((deg) => (
          <ellipse
            key={`o-${deg}`}
            cx="0"
            cy="-25"
            rx="4.8"
            ry="17"
            fill={color}
            opacity="0.92"
            transform={`rotate(${deg})`}
          />
        ))}
      </g>
      <g className="loader-petals-inner">
        {petals.map((deg) => (
          <ellipse
            key={`i-${deg}`}
            cx="0"
            cy="-17"
            rx="3.4"
            ry="10.5"
            fill={innerColor}
            opacity="0.82"
            transform={`rotate(${deg + 11.25})`}
          />
        ))}
      </g>
      <circle cx="0" cy="0" r="10.5" fill="#e5a63b" />
      <circle cx="0" cy="0" r="6" fill="#995224" />
    </svg>
  )
}

export default function Loader({ ready }) {
  return (
    <div className={`loader${ready ? ' is-done' : ''}`} aria-hidden={ready}>
      <div className="loader-stage" aria-hidden="true">
        <div className="loader-sun-halo" />
        <BloomingGerbera color="#ff8db8" innerColor="#ffd9e8" className="is-left" />
        <BloomingGerbera color="#ff906e" innerColor="#ffdfd0" className="is-center" />
        <BloomingGerbera color="#f4c77b" innerColor="#fff6e3" className="is-right" />
        <span className="loader-spark s1">✦</span>
        <span className="loader-spark s2">✦</span>
        <span className="loader-spark s3">♥</span>
      </div>

      <h2 className="loader-title">Happy 20th Monthsary Antine</h2>
      <div className="loader-bar" aria-hidden="true">
        <span className="loader-bar-fill" />
      </div>
      <p className="loader-caption">Growing your sunlit garden &amp; 3 gerberas…</p>
    </div>
  )
}
