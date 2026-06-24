import { useState, useEffect, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  FileText, PlusCircle, RefreshCw, StickyNote, Send,
  UserCheck, UserPlus, CheckCircle2, MapPin, IdCard, DollarSign,
} from 'lucide-react'
import PageHead from '../components/layout/PageHead.jsx'
import Loader from '../components/ui/Loader.jsx'
import Alert from '../components/ui/Alert.jsx'
import Badge from '../components/ui/Badge.jsx'
import Money from '../components/ui/Money.jsx'
import Modal from '../components/ui/Modal.jsx'
import Snackbar from '../components/ui/Snackbar.jsx'
import {
  listarSolicitudes, listarNotas, agregarNota,
  listarAsesores, asignarSolicitud, asignacionAutomatica,
  obtenerAsesor, desembolsarSolicitud,
} from '../services/solicitudesService.js'
import { extractError, formatDate, formatDateTime } from '../utils/format.js'
import { useAuth } from '../context/AuthContext.jsx'

const ROLES_ADMIN = ['administrador', 'superoperador', 'supervisor']
const ROLES_OFICIAL = ['operador', 'super_operador']

export default function SolicitudesPage() {
  const navigate = useNavigate()
  const { user } = useAuth()
  const esAdmin = ROLES_ADMIN.includes(user?.perfil)
  const [items, setItems] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  // Notas
  const [notasDe, setNotasDe] = useState(null)
  const [notas, setNotas] = useState([])
  const [notasLoading, setNotasLoading] = useState(false)
  const [nuevaNota, setNuevaNota] = useState('')
  const [savingNota, setSavingNota] = useState(false)

  // Asignación
  const [asignarTarget, setAsignarTarget] = useState(null)
  const [asesores, setAsesores] = useState([])
  const [asesoresLoading, setAsesoresLoading] = useState(false)
  const [asesorSeleccionado, setAsesorSeleccionado] = useState('')
  const [asignando, setAsignando] = useState(false)
  const [snack, setSnack] = useState(null)
  const [asigAutoLoading, setAsigAutoLoading] = useState(false)

  // Detalle del oficial asignado
  const [oficialDetalle, setOficialDetalle] = useState(null)
  const [oficialLoading, setOficialLoading] = useState(false)

  const cargar = useCallback(() => {
    setLoading(true); setError(null)
    listarSolicitudes()
      .then((data) => setItems(data || []))
      .catch((err) => setError(extractError(err)))
      .finally(() => setLoading(false))
  }, [])

  useEffect(() => { cargar() }, [cargar])

  const abrirNotas = async (sol) => {
    setNotasDe(sol)
    setNotas([])
    setNuevaNota('')
    setNotasLoading(true)
    try {
      setNotas(await listarNotas(sol.id) || [])
    } catch (err) {
      setError(extractError(err))
    } finally {
      setNotasLoading(false)
    }
  }

  const guardarNota = async () => {
    if (!nuevaNota.trim() || !notasDe) return
    setSavingNota(true)
    try {
      await agregarNota(notasDe.id, nuevaNota.trim())
      setNotas(await listarNotas(notasDe.id) || [])
      setNuevaNota('')
    } catch (err) {
      setError(extractError(err))
    } finally {
      setSavingNota(false)
    }
  }

  // --- Asignación manual ---
  const abrirAsignar = async (sol) => {
    setAsignarTarget(sol)
    setAsesorSeleccionado('')
    setError(null)
    setAsesoresLoading(true)
    try {
      const todos = await listarAsesores() || []
      const filtrados = todos.filter((a) => ROLES_OFICIAL.includes(a.perfil))
      setAsesores(filtrados)
    } catch (err) {
      setError(extractError(err))
    } finally {
      setAsesoresLoading(false)
    }
  }

  const ejecutarAsignacion = async () => {
    if (!asignarTarget || !asesorSeleccionado) return
    setAsignando(true); setError(null)
    try {
      await asignarSolicitud(asignarTarget.id, asesorSeleccionado)
      setSnack({ tipo: 'success', message: `Solicitud ${asignarTarget.numero_expediente} asignada correctamente.` })
      setAsignarTarget(null)
      setAsesorSeleccionado('')
      cargar()
    } catch (err) {
      setSnack({ tipo: 'error', message: extractError(err) })
    } finally {
      setAsignando(false)
    }
  }

  // --- Asignación automática ---
  const ejecutarAsignacionAutomatica = async () => {
    setAsigAutoLoading(true); setError(null)
    try {
      const res = await asignacionAutomatica()
      const msg = res?.mensaje || 'Asignación automática completada.'
      setSnack({ tipo: 'success', message: msg })
      cargar()
    } catch (err) {
      setSnack({ tipo: 'error', message: extractError(err) })
    } finally {
      setAsigAutoLoading(false)
    }
  }

  // --- Desembolsar ---
  const ejecutarDesembolso = async (sol) => {
    setError(null)
    try {
      const res = await desembolsarSolicitud(sol.id)
      setSnack({ tipo: 'success', message: `Crédito ${sol.numero_expediente} desembolsado exitosamente.` })
      cargar()
    } catch (err) {
      setSnack({ tipo: 'error', message: extractError(err) })
    }
  }

  // --- Ver oficial asignado ---
  const verOficial = async (asesorId) => {
    setOficialDetalle(null)
    setOficialLoading(true)
    try {
      setOficialDetalle(await obtenerAsesor(asesorId))
    } catch (err) {
      setError(extractError(err))
    } finally {
      setOficialLoading(false)
    }
  }

  const pendientes = items.filter((s) => s.estado === 'pendiente')

  return (
    <>
      <PageHead
        title="Mis solicitudes"
        subtitle="Tablero de estado de tus expedientes de crédito"
        icon={FileText}
        actions={
          <>
            {esAdmin && (
              <button
                className="hb-btn hb-btn-sm"
                style={{ background: '#00A3B2', borderColor: '#00A3B2' }}
                onClick={ejecutarAsignacionAutomatica}
                disabled={asigAutoLoading || pendientes.length === 0}
              >
                <UserPlus size={15} /> {asigAutoLoading ? 'Asignando…' : 'Asignación automática'}
              </button>
            )}
            <button className="hb-btn hb-btn-gray hb-btn-sm" onClick={cargar}><RefreshCw size={15} /> Actualizar</button>
            <button className="hb-btn" onClick={() => navigate('/solicitudes/nueva')}><PlusCircle size={16} /> Nueva</button>
          </>
        }
      />

      {error && <Alert tipo="error">{error}</Alert>}

      <Snackbar
        tipo={snack?.tipo}
        visible={!!snack}
        onClose={() => setSnack(null)}
      >
        {snack?.message}
      </Snackbar>

      {loading ? (
        <Loader text="Cargando solicitudes…" />
      ) : items.length === 0 ? (
        <div className="hb-card hb-table-empty">
          Aún no has registrado solicitudes este mes.
          <div style={{ marginTop: 14 }}>
            <button className="hb-btn" onClick={() => navigate('/solicitudes/nueva')}><PlusCircle size={16} /> Registrar la primera</button>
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
                  <th className="num">Solicitado</th>
                  <th className="num">Aprobado</th>
                  <th>Estado</th>
                  <th>Oficial</th>
                  <th>Fecha</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {items.map((s) => (
                  <tr key={s.id}>
                    <td><strong>{s.numero_expediente}</strong></td>
                    <td>{s.cliente_nombre}</td>
                    <td className="num"><Money value={s.monto_solicitado} /></td>
                    <td className="num">{s.monto_aprobado ? <Money value={s.monto_aprobado} /> : '—'}</td>
                    <td><Badge estado={s.estado} /></td>
                    <td>
                      {s.asesor_id ? (
                        <span className="hb-badge hb-badge-green">
                          Oficial: {s.asesor_nombre || 'Asignado'}
                        </span>
                      ) : (
                        <span className="hb-badge hb-badge-gray">Sin asignar</span>
                      )}
                    </td>
                    <td>{formatDate(s.created_at)}</td>
                    <td style={{ display: 'flex', gap: 6, justifyContent: 'flex-end' }}>
                      {esAdmin && s.estado === 'pendiente' && (
                        <button
                          className="hb-btn hb-btn-sm"
                          style={{ background: '#003366', borderColor: '#003366', color: '#fff' }}
                          onClick={() => abrirAsignar(s)}
                        >
                          <UserCheck size={14} /> Asignar
                        </button>
                      )}
                      {esAdmin && s.estado === 'aprobado' && (
                        <button
                          className="hb-btn hb-btn-sm"
                          style={{ background: '#1B8A2F', borderColor: '#1B8A2F', color: '#fff' }}
                          onClick={() => ejecutarDesembolso(s)}
                        >
                          <DollarSign size={14} /> Desembolsar
                        </button>
                      )}
                      {esAdmin && s.asesor_id && (
                        <button
                          className="hb-btn hb-btn-sm hb-btn-gray"
                          onClick={() => verOficial(s.asesor_id)}
                        >
                          <IdCard size={14} /> Ver oficial
                        </button>
                      )}
                      <button className="hb-btn hb-btn-ghost hb-btn-sm" onClick={() => abrirNotas(s)}>
                        <StickyNote size={14} /> Notas
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {notasDe && (
        <Modal
          title={`Notas · ${notasDe.numero_expediente}`}
          icon={StickyNote}
          onClose={() => setNotasDe(null)}
        >
          {notasLoading ? (
            <Loader text="Cargando notas…" />
          ) : (
            <>
              <div style={{ display: 'flex', flexDirection: 'column', gap: 10, marginBottom: 16, maxHeight: 240, overflowY: 'auto' }}>
                {notas.length === 0 ? (
                  <p style={{ color: 'var(--hb-muted)', margin: 0, fontSize: 14 }}>Sin notas todavía.</p>
                ) : (
                  notas.map((n, i) => (
                    <div key={i} style={{ background: 'var(--hb-bg)', borderRadius: 10, padding: '10px 12px', border: '1px solid var(--hb-border)' }}>
                      <div style={{ fontSize: 14 }}>{n.contenido}</div>
                      {n.created_at && <small style={{ color: 'var(--hb-muted)' }}>{formatDateTime(n.created_at)}</small>}
                    </div>
                  ))
                )}
              </div>
              <div className="hb-field" style={{ marginBottom: 10 }}>
                <textarea
                  className="hb-textarea"
                  placeholder="Escribe una nota interna…"
                  value={nuevaNota}
                  onChange={(e) => setNuevaNota(e.target.value)}
                />
              </div>
              <button className="hb-btn" onClick={guardarNota} disabled={savingNota || !nuevaNota.trim()}>
                <Send size={15} /> {savingNota ? 'Guardando…' : 'Agregar nota'}
              </button>
            </>
          )}
        </Modal>
      )}

      {asignarTarget && (
        <Modal
          title={`Asignar · ${asignarTarget.numero_expediente}`}
          icon={UserCheck}
          onClose={() => setAsignarTarget(null)}
          footer={
            <>
              <button className="hb-btn hb-btn-gray" onClick={() => setAsignarTarget(null)}>Cancelar</button>
              <button
                className="hb-btn"
                style={{ background: '#003366', borderColor: '#003366' }}
                onClick={ejecutarAsignacion}
                disabled={asignando || !asesorSeleccionado || asesores.length === 0}
              >
                <CheckCircle2 size={16} /> {asignando ? 'Asignando…' : 'Confirmar asignación'}
              </button>
            </>
          }
        >
          {asesoresLoading ? (
            <Loader text="Cargando oficiales…" />
          ) : asesores.length === 0 ? (
            <p style={{ color: 'var(--hb-muted)' }}>No hay oficiales de crédito disponibles. Asegúrese de que existan operadores o super operadores activos en el sistema.</p>
          ) : (
            <div className="hb-field">
              <label>Oficial de crédito</label>
              <select
                className="hb-input"
                value={asesorSeleccionado}
                onChange={(e) => setAsesorSeleccionado(e.target.value)}
              >
                <option value="">Seleccionar oficial…</option>
                {asesores.map((a) => (
                  <option key={a.id} value={a.id}>
                    {a.nombres} {a.apellidos} ({a.codigo_empleado} · {a.perfil})
                  </option>
                ))}
              </select>
            </div>
          )}
        </Modal>
      )}

      {oficialDetalle && (
        <Modal
          title={`Oficial de crédito`}
          icon={IdCard}
          onClose={() => setOficialDetalle(null)}
          footer={
            <button className="hb-btn hb-btn-gray" onClick={() => setOficialDetalle(null)}>Cerrar</button>
          }
        >
          <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
              <span className="cm-avatar" style={{ width: 44, height: 44, fontSize: 16 }}>
                {oficialDetalle.nombres?.[0]}{oficialDetalle.apellidos?.[0]}
              </span>
              <div>
                <strong style={{ fontSize: 16 }}>{oficialDetalle.nombres} {oficialDetalle.apellidos}</strong>
                <div style={{ color: 'var(--hb-muted)', fontSize: 13 }}>
                  {oficialDetalle.perfil === 'super_operador' ? 'Super operador' : 'Operador'}
                </div>
              </div>
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
              <div className="hb-field" style={{ margin: 0 }}>
                <label>Código</label>
                <div style={{ fontWeight: 600 }}>{oficialDetalle.codigo_empleado || '—'}</div>
              </div>
              <div className="hb-field" style={{ margin: 0 }}>
                <label>Ubicación</label>
                <div style={{ fontWeight: 600, display: 'flex', alignItems: 'center', gap: 4 }}>
                  <MapPin size={14} /> {oficialDetalle.agencia_nombre || `Agencia #${oficialDetalle.agencia_id || '—'}`}
                </div>
              </div>
            </div>
          </div>
        </Modal>
      )}
    </>
  )
}
