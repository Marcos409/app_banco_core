import { useState, useEffect, useCallback } from 'react'
import {
  ClipboardCheck, ThumbsUp, ThumbsDown, RefreshCw, Search,
} from 'lucide-react'
import PageHead from '../components/layout/PageHead.jsx'
import Loader from '../components/ui/Loader.jsx'
import Alert from '../components/ui/Alert.jsx'
import Badge from '../components/ui/Badge.jsx'
import Money from '../components/ui/Money.jsx'
import Modal from '../components/ui/Modal.jsx'
import Snackbar from '../components/ui/Snackbar.jsx'
import { listarComite, aprobarSolicitud, rechazarSolicitud } from '../services/solicitudesService.js'
import { extractError, formatDate, formatDateTime } from '../utils/format.js'
import { useAuth } from '../context/AuthContext.jsx'

const ROLES_COMITE = ['administrador', 'supervisor', 'jefe', 'comite', 'super_operador']

const DOC_BASE_URL = import.meta.env.VITE_BASE_URL || 'http://localhost:8003'

export default function EvaluacionComitePage() {
  const { user } = useAuth()
  const esComite = ROLES_COMITE.includes(user?.perfil)
  const [items, setItems] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [snack, setSnack] = useState(null)

  const [aprobando, setAprobando] = useState(null)
  const [montoAp, setMontoAp] = useState('')

  const [rechazando, setRechazando] = useState(null)
  const [motivoRz, setMotivoRz] = useState('')

  const [accionando, setAccionando] = useState(false)

  const cargar = useCallback(() => {
    setLoading(true); setError(null)
    listarComite()
      .then((data) => setItems(data || []))
      .catch((err) => setError(extractError(err)))
      .finally(() => setLoading(false))
  }, [])

  useEffect(() => { cargar() }, [cargar])

  const ejecutarAprobacion = async () => {
    if (!aprobando || !montoAp || parseFloat(montoAp) <= 0) return
    setAccionando(true)
    try {
      await aprobarSolicitud(aprobando.id, parseFloat(montoAp))
      setSnack({ tipo: 'success', message: `Solicitud ${aprobando.numero_expediente} aprobada por S/ ${parseFloat(montoAp).toFixed(2)}` })
      setAprobando(null); setMontoAp('')
      cargar()
    } catch (err) {
      setSnack({ tipo: 'error', message: extractError(err) })
    } finally { setAccionando(false) }
  }

  const ejecutarRechazo = async () => {
    if (!rechazando || !motivoRz.trim()) return
    setAccionando(true)
    try {
      await rechazarSolicitud(rechazando.id, motivoRz.trim())
      setSnack({ tipo: 'success', message: `Solicitud ${rechazando.numero_expediente} rechazada.` })
      setRechazando(null); setMotivoRz('')
      cargar()
    } catch (err) {
      setSnack({ tipo: 'error', message: extractError(err) })
    } finally { setAccionando(false) }
  }

  const pendientes = items.filter((s) => s.estado === 'recibido_comite')
  const enEval = items.filter((s) => s.estado === 'en_evaluacion')

  return (
    <>
      <PageHead
        title="Solicitudes en evaluación"
        subtitle="Comité de evaluación crediticia"
        icon={ClipboardCheck}
        actions={
          <button className="hb-btn hb-btn-gray hb-btn-sm" onClick={cargar}>
            <RefreshCw size={15} /> Actualizar
          </button>
        }
      />

      {error && <Alert tipo="error">{error}</Alert>}
      <Snackbar tipo={snack?.tipo} visible={!!snack} onClose={() => setSnack(null)}>
        {snack?.message}
      </Snackbar>

      <div style={{ display: 'flex', gap: 12, marginBottom: 16 }}>
        <div className="hb-stat">
          <span className="hb-stat-value">{pendientes.length}</span>
          <span className="hb-stat-label">Pendientes</span>
        </div>
        <div className="hb-stat">
          <span className="hb-stat-value">{enEval.length}</span>
          <span className="hb-stat-label">En evaluación</span>
        </div>
        <div className="hb-stat">
          <span className="hb-stat-value">{items.length}</span>
          <span className="hb-stat-label">Total</span>
        </div>
      </div>

      {loading ? (
        <Loader text="Cargando solicitudes…" />
      ) : items.length === 0 ? (
        <div className="hb-card hb-table-empty">
          <Search size={32} style={{ opacity: 0.3, marginBottom: 8 }} />
          <div>No hay solicitudes pendientes de evaluación.</div>
          <div style={{ fontSize: 13, color: 'var(--hb-muted)', marginTop: 4 }}>
            Las solicitudes aparecerán aquí cuando el asesor las envíe al comité.
          </div>
        </div>
      ) : (
        <div className="hb-card" style={{ padding: 0 }}>
          <div className="hb-table-wrap">
            <table className="hb-table">
              <thead>
                <tr>
                  <th>Expediente</th>
                  <th>Cliente</th>
                  <th>Documento</th>
                  <th className="num">Solicitado</th>
                  <th>Estado</th>
                  <th>Oficial</th>
                  <th>Fecha</th>
                  {esComite && <th></th>}
                </tr>
              </thead>
              <tbody>
                {items.map((s) => (
                  <tr key={s.id}>
                    <td><strong>{s.numero_expediente}</strong></td>
                    <td>{s.cliente_nombre}</td>
                    <td>{s.cliente_documento}</td>
                    <td className="num"><Money value={s.monto_solicitado} /></td>
                    <td><Badge estado={s.estado} /></td>
                    <td>{s.asesor_nombre || <span className="hb-badge hb-badge-gray">Sin asignar</span>}</td>
                    <td>{formatDate(s.created_at)}</td>
                    {esComite && (
                      <td style={{ display: 'flex', gap: 6, justifyContent: 'flex-end' }}>
                        <button
                          className="hb-btn hb-btn-sm"
                          style={{ background: '#10B981', borderColor: '#10B981', color: '#fff' }}
                          onClick={() => { setAprobando(s); setMontoAp(String(s.monto_solicitado)) }}
                        >
                          <ThumbsUp size={14} /> Aprobar
                        </button>
                        <button
                          className="hb-btn hb-btn-sm"
                          style={{ background: '#EF4444', borderColor: '#EF4444', color: '#fff' }}
                          onClick={() => { setRechazando(s); setMotivoRz('') }}
                        >
                          <ThumbsDown size={14} /> Rechazar
                        </button>
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {aprobando && (
        <Modal
          title={`Aprobar · ${aprobando.numero_expediente}`}
          icon={ThumbsUp}
          onClose={() => setAprobando(null)}
          footer={
            <>
              <button className="hb-btn hb-btn-gray" onClick={() => setAprobando(null)}>Cancelar</button>
              <button
                className="hb-btn"
                style={{ background: '#10B981', borderColor: '#10B981' }}
                onClick={ejecutarAprobacion}
                disabled={accionando || !montoAp || parseFloat(montoAp) <= 0}
              >
                {accionando ? 'Aprobando…' : 'Confirmar aprobación'}
              </button>
            </>
          }
        >
          <div className="cm-result apto" style={{ marginBottom: 16 }}>
            <span className="cm-result-ico" style={{ background: '#D1FAE5', color: '#10B981' }}>
              <ThumbsUp size={24} />
            </span>
            <div>
              <h3 style={{ margin: 0 }}>{aprobando.cliente_nombre}</h3>
              <p style={{ margin: '4px 0 0' }}>
                Solicitó <strong><Money value={aprobando.monto_solicitado} /></strong>
              </p>
            </div>
          </div>
          <div className="hb-field">
            <label>Monto aprobado (S/)</label>
            <input
              className="hb-input"
              type="number"
              step="0.01"
              min="0"
              value={montoAp}
              onChange={(e) => setMontoAp(e.target.value)}
              autoFocus
            />
          </div>
        </Modal>
      )}

      {rechazando && (
        <Modal
          title={`Rechazar · ${rechazando.numero_expediente}`}
          icon={ThumbsDown}
          onClose={() => setRechazando(null)}
          footer={
            <>
              <button className="hb-btn hb-btn-gray" onClick={() => setRechazando(null)}>Cancelar</button>
              <button
                className="hb-btn"
                style={{ background: '#EF4444', borderColor: '#EF4444' }}
                onClick={ejecutarRechazo}
                disabled={accionando || !motivoRz.trim()}
              >
                {accionando ? 'Rechazando…' : 'Confirmar rechazo'}
              </button>
            </>
          }
        >
          <div className="cm-result rechazo" style={{ marginBottom: 16 }}>
            <span className="cm-result-ico" style={{ background: '#FEE2E2', color: '#EF4444' }}>
              <ThumbsDown size={24} />
            </span>
            <div>
              <h3 style={{ margin: 0 }}>{rechazando.cliente_nombre}</h3>
              <p style={{ margin: '4px 0 0' }}>
                Solicitó <strong><Money value={rechazando.monto_solicitado} /></strong>
              </p>
            </div>
          </div>
          <div className="hb-field">
            <label>Motivo de rechazo</label>
            <textarea
              className="hb-textarea"
              placeholder="Indique la razón del rechazo…"
              value={motivoRz}
              onChange={(e) => setMotivoRz(e.target.value)}
              autoFocus
            />
          </div>
        </Modal>
      )}
    </>
  )
}
