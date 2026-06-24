import api from './api.js'

export async function listarUsuarios({ rol, activo, agencia_id } = {}) {
  const params = {}
  if (rol) params.rol = rol
  if (activo !== undefined && activo !== null) params.activo = activo
  if (agencia_id) params.agencia_id = agencia_id
  const { data } = await api.get('/api/v1/usuarios', { params })
  return data
}

export async function eliminarUsuario(usuarioId) {
  const { data } = await api.delete(`/api/v1/usuarios/${usuarioId}`)
  return data
}
