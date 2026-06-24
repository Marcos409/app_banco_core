export default function Logo({
  size = 44,
  wordmark = true,
  variant = 'dark',
  subtitle = 'APP FUERZA DE VENTAS',
}) {
  const textColor = variant === 'light' ? '#ffffff' : '#003366'
  const subColor = variant === 'light' ? 'rgba(255,255,255,.85)' : '#6B7280'
  const bgColor = variant === 'light' ? 'rgba(255,255,255,0.12)' : '#003366'
  const fgColor = variant === 'light' ? '#ffffff' : '#ffffff'
  const accentColor = '#00A3B2'
  const nameSize = Math.round(size * 0.5)
  const subSize = Math.max(9, Math.round(size * 0.23))

  return (
    <span style={{ display: 'inline-flex', alignItems: 'center', gap: 12 }}>
      <svg width={size} height={size} viewBox="0 0 48 48" xmlns="http://www.w3.org/2000/svg" aria-label="Financiera Confianza" role="img">
        <rect x="2" y="2" width="44" height="44" rx="12" fill={bgColor} />
        <rect x="2" y="2" width="44" height="44" rx="12" fill="none" stroke={accentColor} strokeWidth="2.5" />
        <path d="M14 33V15L24 27L34 15V33" fill="none" stroke={fgColor} strokeWidth="3.5" strokeLinecap="round" strokeLinejoin="round" />
        <circle cx="24" cy="15" r="3.5" fill={accentColor} />
      </svg>

      {wordmark && (
        <span style={{ display: 'flex', flexDirection: 'column', lineHeight: 1.04 }}>
          <span style={{ fontWeight: 800, fontSize: nameSize, color: textColor, letterSpacing: '-0.5px' }}>
            Financiera Confianza
          </span>
          {subtitle && (
            <span style={{ fontSize: subSize, fontWeight: 700, color: subColor, letterSpacing: '1.2px' }}>
              {subtitle}
            </span>
          )}
        </span>
      )}
    </span>
  )
}
