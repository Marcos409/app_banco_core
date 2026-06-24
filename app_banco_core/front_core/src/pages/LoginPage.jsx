import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  ShieldCheck, User, Lock, LogIn,
} from 'lucide-react'
import Alert from '../components/ui/Alert.jsx'
import { useAuth } from '../context/AuthContext.jsx'
import { extractError } from '../utils/format.js'

const VALORES = [
  { label: 'Integridad', color: '#003366' },
  { label: 'Respeto', color: '#10B981' },
  { label: 'Servicio', color: '#F59E0B' },
]

export default function LoginPage() {
  const { login, isAuthenticated } = useAuth()
  const navigate = useNavigate()
  const [codigo, setCodigo] = useState('')
  const [password, setPassword] = useState('')
  const [recordar, setRecordar] = useState(true)
  const [error, setError] = useState(null)
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    if (isAuthenticated) navigate('/inicio', { replace: true })
  }, [isAuthenticated, navigate])

  const onSubmit = async (e) => {
    e.preventDefault()
    setError(null)
    if (!codigo.trim() || !password) {
      setError('Ingresa tu DNI y contraseña.')
      return
    }
    setLoading(true)
    try {
      await login(codigo.trim(), password)
      navigate('/inicio', { replace: true })
    } catch (err) {
      setError(extractError(err, 'No se pudo iniciar sesión.'))
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="fc-login-page">
      <div className="fc-login-bg" />

      <div className="fc-login-card">
        <div className="fc-login-card-inner">
          <div className="fc-login-header">
            <div className="fc-login-img-frame">
              <img src="/logo_financiera.png" alt="Financiera Confianza" className="fc-login-img" />
            </div>
          </div>

          <div className="fc-login-valores">
            <h3 className="fc-login-valores-title">Valores</h3>
            <div className="fc-login-valores-list">
              {VALORES.map((v) => (
                <span
                  key={v.label}
                  className="fc-login-badge"
                  style={{ background: v.color, color: '#fff' }}
                >
                  {v.label}
                </span>
              ))}
            </div>
          </div>

          <div className="fc-login-divider" />

          <h2 className="fc-login-title">Inicia sesión</h2>

          {error && <Alert tipo="error">{error}</Alert>}

          <form onSubmit={onSubmit}>
            <div className="fc-field">
              <label htmlFor="codigo">Número de DNI</label>
              <div className="fc-input-wrap">
                <User size={18} className="fc-input-icon" />
                <input
                  id="codigo"
                  placeholder="Ej. 12345678"
                  autoComplete="username"
                  inputMode="numeric"
                  value={codigo}
                  onChange={(e) => setCodigo(e.target.value)}
                  autoFocus
                />
              </div>
            </div>

            <div className="fc-field">
              <label htmlFor="password">
                Contraseña <span className="fc-field-hint">(en desarrollo: tu DNI)</span>
              </label>
              <div className="fc-input-wrap">
                <Lock size={18} className="fc-input-icon" />
                <input
                  id="password"
                  type="password"
                  placeholder="••••••••"
                  autoComplete="current-password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                />
              </div>
            </div>

            <div className="fc-row">
              <label className="fc-check">
                <input type="checkbox" checked={recordar} onChange={(e) => setRecordar(e.target.checked)} />
                Recordarme
              </label>
              <button type="button" className="fc-link" onClick={(e) => e.preventDefault()}>
                ¿Olvidó su contraseña?
              </button>
            </div>

            <button type="submit" className="fc-btn-primary" disabled={loading}>
              <LogIn size={18} />
              {loading ? 'Ingresando…' : 'Iniciar sesión'}
            </button>
          </form>

          <p className="fc-login-demo">
            Demo · DNI/código <strong>0001</strong> · clave <strong>1234</strong>
          </p>
        </div>
      </div>
    </div>
  )
}
