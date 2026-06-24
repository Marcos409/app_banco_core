import { useEffect } from 'react'
import { X, CheckCircle2, AlertCircle, Info } from 'lucide-react'

const ICONS = { success: CheckCircle2, error: AlertCircle, info: Info }

export default function Snackbar({ tipo = 'info', visible, onClose, children, autoHide = 4000 }) {
  useEffect(() => {
    if (!visible || !autoHide || tipo === 'error') return
    const t = setTimeout(onClose, autoHide)
    return () => clearTimeout(t)
  }, [visible, autoHide, tipo, onClose])

  if (!visible) return null

  const Icon = ICONS[tipo] || Info

  return (
    <div className={`hb-snackbar hb-snackbar-${tipo}`} role="alert">
      <Icon size={18} style={{ flexShrink: 0 }} />
      <span style={{ flex: 1 }}>{children}</span>
      <button className="hb-snackbar-close" onClick={onClose} aria-label="Cerrar">
        <X size={16} />
      </button>
    </div>
  )
}
