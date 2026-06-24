import api from './api.js'

/** Historial / tablero de solicitudes del asesor. GET /solicitudes */
export async function listarSolicitudes() {
  const { data } = await api.get('/solicitudes')
  return data
}

/** Crea una solicitud de crédito. POST /solicitudes */
export async function crearSolicitud(payload) {
  const { data } = await api.post('/solicitudes', payload)
  return data
}

/** Notas internas de una solicitud. GET /solicitudes/{id}/notas */
export async function listarNotas(solicitudId) {
  const { data } = await api.get(`/solicitudes/${solicitudId}/notas`)
  return data
}

/** Agrega una nota interna. POST /solicitudes/{id}/notas */
export async function agregarNota(solicitudId, contenido) {
  const { data } = await api.post(`/solicitudes/${solicitudId}/notas`, { contenido })
  return data
}

/** Lista de oficiales de crédito (para asignación). GET /asesores */
export async function listarAsesores() {
  const { data } = await api.get('/asesores')
  return data
}

/** Detalle de un oficial. GET /asesores/{id} */
export async function obtenerAsesor(asesorId) {
  const { data } = await api.get(`/asesores/${asesorId}`)
  return data
}

/** Asignación manual. POST /solicitudes/asignar */
export async function asignarSolicitud(solicitudId, asesorId) {
  const { data } = await api.post('/solicitudes/asignar', { solicitud_id: solicitudId, asesor_id: asesorId })
  return data
}

/** Asignación automática (balanceo de carga). POST /solicitudes/asignacion-automatica */
export async function asignacionAutomatica() {
  const { data } = await api.post('/solicitudes/asignacion-automatica')
  return data
}

/** Solicitudes para evaluación del comité. GET /solicitudes/comite */
export async function listarComite() {
  const { data } = await api.get('/solicitudes/comite')
  return data
}

/** Aprobar solicitud (comité). PUT /solicitudes/{id}/aprobar */
export async function aprobarSolicitud(solicitudId, montoAprobado) {
  const { data } = await api.put(`/solicitudes/${solicitudId}/aprobar`, { monto_aprobado: montoAprobado })
  return data
}

/** Rechazar solicitud (comité). PUT /solicitudes/{id}/rechazar */
export async function rechazarSolicitud(solicitudId, motivo) {
  const { data } = await api.put(`/solicitudes/${solicitudId}/rechazar`, { estado: 'rechazado', motivo })
  return data
}

/** Desembolsar crédito aprobado. PUT /solicitudes/{id}/desembolsar */
export async function desembolsarSolicitud(solicitudId) {
  const { data } = await api.put(`/solicitudes/${solicitudId}/desembolsar`)
  return data
}
