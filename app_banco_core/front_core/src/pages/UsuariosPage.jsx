import { useState, useEffect, useCallback } from 'react'
import { Users, Trash2, Filter, RefreshCw, Search } from 'lucide-react'
import PageHead from '../components/layout/PageHead.jsx'
import Loader from '../components/ui/Loader.jsx'
import Alert from '../components/ui/Alert.jsx'
import Badge from '../components/ui/Badge.jsx'
import Modal from '../components/ui/Modal.jsx'
import Snackbar from '../components/ui/Snackbar.jsx'
import { listarUsuarios, eliminarUsuario } from '../services/usuariosService.js'
import { extractError, humanizar, iniciales } from '../utils/format.js'
import { useAuth } from '../context/AuthContext.jsx'

const ROLES = ['operador', 'super_operador', 'supervisor', 'administrador']

const ROLE_COLORS = {
  administrador: 'error',
  supervisor: 'warning',
  super_operador: 'info',
  operador: 'success',
}

export default function UsuariosPage() {
  const { user, token } = useAuth()
  const [usuarios, setUsuarios] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const [filtroRol, setFiltroRol] = useState('')
  const [filtroActivo, setFiltroActivo] = useState('activos')
  const [busqueda, setBusqueda] = useState('')

  const [eliminando, setEliminando] = useState(null)
  const [deleting, setDeleting] = useState(false)

  const [snack, setSnack] = useState(null)

  const cargar = useCallback(async (filters = {}) => {
    setLoading(true)
    setError(null)
    try {
      const data = await listarUsuarios(filters)
      setUsuarios(data)
    } catch (err) {
      setError(extractError(err))
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    const params = {}
    if (filtroRol) params.rol = filtroRol
    if (filtroActivo === 'activos') params.activo = true
    else if (filtroActivo === 'inactivos') params.activo = false
    cargar(params)
  }, [filtroRol, filtroActivo, cargar])

  const usuariosFiltrados = busqueda
    ? usuarios.filter((u) =>
        `${u.nombres} ${u.apellidos} ${u.codigo_empleado}`
          .toLowerCase()
          .includes(busqueda.toLowerCase()),
      )
    : usuarios

  const confirmarEliminar = async () => {
    if (!eliminando) return
    setDeleting(true)
    try {
      const result = await eliminarUsuario(eliminando.id)
      setSnack({ tipo: 'success', msg: result.message || 'Usuario desactivado' })
      setEliminando(null)
      cargar()
    } catch (err) {
      setSnack({ tipo: 'error', msg: extractError(err, 'Error al eliminar usuario') })
      setEliminando(null)
    } finally {
      setDeleting(false)
    }
  }

  return (
    <>
      <PageHead title="Gestión de Usuarios" subtitle="Administración del personal del sistema" />

      {snack && (
        <Snackbar
          tipo={snack.tipo}
          visible={!!snack}
          onClose={() => setSnack(null)}
        >
          {snack.msg}
        </Snackbar>
      )}

      <div className="cm-filters">
        <div className="cm-filter-group">
          <Filter size={16} />
          <select value={filtroRol} onChange={(e) => setFiltroRol(e.target.value)}>
            <option value="">Todos los roles</option>
            {ROLES.map((r) => (
              <option key={r} value={r}>{humanizar(r)}</option>
            ))}
          </select>
        </div>
        <div className="cm-filter-group">
          <select value={filtroActivo} onChange={(e) => setFiltroActivo(e.target.value)}>
            <option value="">Todos los estados</option>
            <option value="activos">Activos</option>
            <option value="inactivos">Inactivos</option>
          </select>
        </div>
        <div className="cm-filter-group" style={{ flex: 1, maxWidth: 300 }}>
          <Search size={16} />
          <input
            type="text"
            placeholder="Buscar por nombre o código…"
            value={busqueda}
            onChange={(e) => setBusqueda(e.target.value)}
          />
        </div>
        <button className="hb-btn hb-btn-secondary" onClick={() => cargar()} title="Recargar">
          <RefreshCw size={16} /> Recargar
        </button>
      </div>

      {error && <Alert tipo="error">{error}</Alert>}

      {loading ? (
        <Loader text="Cargando usuarios…" />
      ) : usuariosFiltrados.length === 0 ? (
        <div className="cm-empty">
          <Users size={48} />
          <p>No hay usuarios que coincidan con los filtros.</p>
        </div>
      ) : (
        <div className="cm-table-wrap">
          <table className="cm-table">
            <thead>
              <tr>
                <th>Usuario</th>
                <th>Código</th>
                <th>Rol</th>
                <th>Estado</th>
                <th style={{ width: 80 }}>Acción</th>
              </tr>
            </thead>
            <tbody>
              {usuariosFiltrados.map((u) => (
                <tr key={u.id}>
                  <td>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                      <span className="cm-avatar-sm">{iniciales(`${u.nombres} ${u.apellidos}`)}</span>
                      <div>
                        <strong>{u.nombres} {u.apellidos}</strong>
                        {u.email && <div style={{ fontSize: 12, color: 'var(--hb-muted)' }}>{u.email}</div>}
                      </div>
                    </div>
                  </td>
                  <td><code>{u.codigo_empleado}</code></td>
                  <td>
                    <Badge tipo={ROLE_COLORS[u.rol] || 'info'}>{humanizar(u.rol)}</Badge>
                  </td>
                  <td>
                    <Badge tipo={u.activo ? 'success' : 'error'}>
                      {u.activo ? 'Activo' : 'Inactivo'}
                    </Badge>
                  </td>
                  <td>
                    {u.activo && (
                      <button
                        className="hb-btn hb-btn-danger-sm"
                        onClick={() => setEliminando(u)}
                        title="Eliminar usuario"
                        disabled={u.id === user?.id}
                      >
                        <Trash2 size={15} />
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {eliminando && (
        <Modal
          title="Confirmar eliminación"
          icon={Trash2}
          onClose={() => !deleting && setEliminando(null)}
          footer={
            <div style={{ display: 'flex', gap: 8, justifyContent: 'flex-end' }}>
              <button
                className="hb-btn"
                onClick={() => setEliminando(null)}
                disabled={deleting}
              >
                Cancelar
              </button>
              <button
                className="hb-btn hb-btn-danger"
                onClick={confirmarEliminar}
                disabled={deleting}
              >
                {deleting ? 'Eliminando…' : 'Sí, eliminar'}
              </button>
            </div>
          }
        >
          <p>
            ¿Estás seguro de eliminar a <strong>{eliminando.nombres} {eliminando.apellidos}</strong>?
          </p>
          <p style={{ color: 'var(--hb-muted)', fontSize: 13 }}>
            Esta acción no se puede deshacer. El usuario quedará inactivo y no podrá iniciar sesión.
          </p>
        </Modal>
      )}
    </>
  )
}
