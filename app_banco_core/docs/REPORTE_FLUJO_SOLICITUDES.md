# Reporte de Flujo Completo de Solicitudes de Crédito

**Fecha:** 2026-06-21  
**Proyecto:** Banco Confianza — Ecosistema de Solicitudes de Crédito  
**Backend:** FastAPI (puerto 8006 para pruebas, 8003 producción)  
**Base de datos:** PostgreSQL 192.168.1.2:5432 / bd_fuerza_ventas  

---

## 1. Resumen del Flujo

```
Cliente (app_confianza_clientes)
  │ POST /cliente/solicitudes
  │ estado='pendiente', asesor_id=NULL
  ▼
Solicitud sin asignar
  │ GET /solicitudes/pendientes (supervisor)
  │ POST /solicitudes/asignar (manual)
  │ POST /solicitudes/asignacion-automatica (automática, balanceo de carga)
  ▼
Asignada a un oficial de crédito
  │ estado='en_proceso', asesor_id=<UUID>
  │ GET /solicitudes/asignadas (oficial ve sus asignadas)
  ▼
Oficial revisa y envía a comité
  │ POST /solicitudes/{id}/enviar-comite
  │ estado='recibido_comite'
  ▼
Comité evalúa
  │ PATCH /solicitudes/{id}/estado{"estado":"en_evaluacion"}
  │ PUT /solicitudes/{id}/aprobar  → estado='aprobado'
  │ PUT /solicitudes/{id}/rechazar → estado='rechazado'
  ▼
Cliente notificado
  │ Notificación en app_confianza_clientes (GET /cliente/notificaciones)
  ▼
Fin del ciclo
```

---

## 2. Endpoints Existentes (antes de los cambios)

| Método | Ruta | Propósito | Auth |
|--------|------|-----------|------|
| POST | `/solicitudes` | Crear solicitud desde asesor | Asesor |
| GET | `/solicitudes` | Listar solicitudes del mes (asesor + no asignadas) | Asesor |
| PATCH | `/solicitudes/{id}/estado` | Transición de estado | Asesor |
| POST | `/solicitudes/{id}/notas` | Agregar nota interna | Asesor |
| GET | `/solicitudes/{id}/notas` | Listar notas | Asesor |
| POST | `/solicitudes/asignar` | Asignar solicitud a asesor autenticado | Asesor |
| POST | `/cliente/solicitudes` | Crear solicitud desde app cliente | Cliente |
| GET | `/cliente/solicitudes` | Listar solicitudes del cliente | Cliente |
| GET | `/cliente/solicitudes/{id}` | Detalle de solicitud | Cliente |
| POST | `/documentos/{solicitud_id}/upload` | Subir documentos | Asesor |
| GET | `/documentos/{solicitud_id}/documentos` | Listar documentos | Asesor |

## 3. Endpoints Creados/Modificados

| Método | Ruta | Propósito | Auth | Estado |
|--------|------|-----------|------|--------|
| GET | `/solicitudes/pendientes` | Lista solicitudes sin asignar (pendientes) | Asesor (cualquiera) | ✅ |
| GET | `/solicitudes/asignadas` | Lista solicitudes asignadas al asesor autenticado | Asesor | ✅ |
| POST | `/solicitudes/asignacion-automatica` | Asignación automática por balanceo de carga | Admin/Supervisor | ✅ |
| POST | `/solicitudes/{id}/enviar-comite` | Oficial envía solicitud al comité | Asesor (dueño) | ✅ |
| PUT | `/solicitudes/{id}/aprobar` | Comité aprueba solicitud | Admin/Supervisor | ✅ |
| PUT | `/solicitudes/{id}/rechazar` | Comité rechaza solicitud | Admin/Supervisor | ✅ |

### Modificaciones a endpoints existentes:

- **`POST /cliente/solicitudes`**: Cambia a `estado='pendiente'` (antes `'enviado'`) y `asesor_id=NULL`
- **`POST /solicitudes/asignar`**: Ahora también cambia `estado` a `'en_proceso'` (antes solo asignaba)
- **`PATCH /solicitudes/{id}/estado`**: Tabla de transiciones actualizada para incluir `pendiente` y `en_proceso`

---

## 4. Estados y Transiciones

### Estados disponibles (CHECK constraint actualizado)

```
'borrador', 'pendiente', 'en_proceso', 'enviado', 'recibido_comite',
'en_evaluacion', 'aprobado', 'condicionado', 'rechazado', 'desembolsado'
```

### Mapa de transiciones válidas

```
pendiente     → en_proceso, rechazado
en_proceso    → recibido_comite, rechazado
enviado       → recibido_comite, rechazado
recibido_comite → en_evaluacion, rechazado
en_evaluacion → aprobado, condicionado, rechazado
condicionado  → aprobado, rechazado
aprobado      → desembolsado
```

---

## 5. Asignación Automática (Balanceo de Carga)

### Algoritmo (`rep_solicitudes.asignar_automaticamente`)

1. Obtiene todas las solicitudes con `estado='pendiente'` (ordenadas por fecha ASC)
2. Obtiene asesores activos con `perfil='operador'`, ordenados por carga ascendente (menor número de solicitudes `en_proceso` + `enviado`)
3. Asigna cada solicitud pendiente al siguiente asesor libre (round-robin entre los ordenados por carga)
4. Actualiza `asesor_id` y `estado='en_proceso'`

### Permisos
Solo usuarios con perfil `admin`, `administrador`, `supervisor`, `jefe` o `super_operador` pueden ejecutar la asignación automática.

### Validación
- ✅ Sin solicitudes pendientes → `{"asignadas": 0, "mensaje": "No hay solicitudes pendientes"}`
- ✅ Sin asesores operadores activos → `{"asignadas": 0, "mensaje": "No hay asesores operadores activos"}`
- ✅ 28 asesores disponibles, 1 solicitud asignada → `"1 solicitud(es) asignadas a 28 asesor(es)"`

---

## 6. Validaciones Realizadas

### Prueba de flujo completo (6 pasos):

| Paso | Acción | Resultado Esperado | Resultado Obtenido |
|------|--------|-------------------|--------------------|
| 1 | Cliente crea solicitud (`POST /cliente/solicitudes`) | `estado='pendiente'`, `asesor_id=NULL` | ✅ `pendiente`, `asesor_id IS NULL` |
| 2 | Supervisor lista pendientes (`GET /solicitudes/pendientes`) | Ver la solicitud | ✅ 17 pendientes listadas |
| 3 | Asignación automática (`POST /solicitudes/asignacion-automatica`) | Asigna a operador, cambia a `en_proceso` | ✅ "1 solicitud(es) asignadas a 28 asesor(es)" |
| 4 | Oficial ve asignadas (`GET /solicitudes/asignadas`) | Ver solo sus asignadas | ✅ 1 solicitud en `en_proceso` |
| 5 | Oficial envía a comité (`POST /solicitudes/{id}/enviar-comite`) | `estado='recibido_comite'` | ✅ recibido_comite |
| 6 | Admin cambia a `en_evaluacion` + aprueba (`PUT /solicitudes/{id}/aprobar`) | `estado='aprobado'` | ✅ aprobado |

### Prueba de permisos:

| Escenario | Endpoint | Perfil | Resultado |
|-----------|----------|--------|-----------|
| Asignación automática | `POST /asignacion-automatica` | `operador` | ❌ 403 (esperado) |
| Asignación automática | `POST /asignacion-automatica` | `administrador` | ✅ 200 |
| Aprobar solicitud | `PUT /{id}/aprobar` | `operador` | ❌ 403 (esperado) |
| Aprobar solicitud | `PUT /{id}/aprobar` | `administrador` | ✅ 200 |

---

## 7. Notificaciones

Las notificaciones se crean automáticamente mediante `_crear_notificacion()` en cada transición de estado:

| Transición | Título | Cuerpo |
|------------|--------|--------|
| → `en_proceso` | "Solicitud en proceso" | "Su expediente {exp} ha sido asignado a un asesor." |
| → `recibido_comite` | "Solicitud recibida en comité" | "Expediente {exp} recibido en comité de evaluación." |
| → `en_evaluacion` | "Solicitud en evaluación" | "Expediente {exp} se encuentra en evaluación." |
| → `aprobado` | "¡Crédito aprobado!" | "Su crédito de S/{monto} ha sido aprobado." |
| → `rechazado` | "Solicitud rechazada" | "Su solicitud {exp} fue rechazada: {motivo}" |
| → `desembolsado` | "Crédito desembolsado" | "Su crédito de S/{monto} ha sido desembolsado..." |

Cliente consulta sus notificaciones vía `GET /cliente/notificaciones`.

---

## 8. Archivos Modificados

| Archivo | Cambio |
|---------|--------|
| `backend_core/sql/01_schema_bd_core_mobile.sql` | CHECK constraint actualizado con nuevos estados |
| `backend_core/app/models/mdl_solicitudes.py` | CHECK constraint actualizado en modelo ORM |
| `backend_core/app/repositories/rep_solicitudes.py` | `crear_desde_cliente` usa `'pendiente'`; nuevas funciones: `asignar_automaticamente`, `listar_pendientes`, `listar_asignadas`; `actualizar_estado` transiciones ampliadas; `asignar_asesor` actualiza estado |
| `backend_core/app/routes/rtr_solicitudes.py` | 6 nuevos endpoints con control de permisos |

---

## 9. Pendientes / Observaciones

1. **Seed de asesores incompleto**: La tabla `asesores` tiene 34 registros, pero solo 7 tienen entrada en `usuarios`. La asignación automática puede asignar a asesores sin login, lo que impediría que el oficial vea la solicitud. Se recomienda ejecutar `seed_fv_users.py` para crear usuarios faltantes.
2. **Flutter Fuerza de Ventas offline-first**: La app `app_cofianza_fuerzaventas_v1` usa base de datos local (PostgreSQL embebido) y tiene Supabase deshabilitado. No consume directamente los endpoints REST del backend. Los nuevos endpoints son funcionales para el frontend React (puerto 5173) y para integración futura.
3. **Frontend React (front_core)**: Ya tiene `SolicitudesPage.jsx` y `EvaluacionPage.jsx` que consumen los endpoints de solicitudes y evaluación. Se puede extender para usar los nuevos endpoints de aprobación/rechazo.
4. **Estados `borrador` y `enviado`**: Se mantienen para compatibilidad con el flujo de fuerza de ventas (el asesor crea borradores y los envía directamente).
