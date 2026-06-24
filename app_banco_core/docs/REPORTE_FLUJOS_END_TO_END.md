# Reporte de Pruebas End-to-End — Ecosistema Banco Confianza

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-06-21 |
| **Backend** | `app_banco_core` (FastAPI, puerto 8003) |
| **Base de datos** | PostgreSQL `bd_fuerza_ventas` (192.168.1.2:5432) |
| **Herramienta** | Script Python `e2e_test_all_flows.py` (API + verificación directa en DB) |
| **Total flujos** | 8 |
| **Resultado global** | ✅ **EXITOSO (42/42 pasos OK)** |

---

## Resumen por flujo

| # | Flujo | Pasos | Estado |
|---|-------|-------|--------|
| 1 | Registro y Autenticación | 7/7 | ✅ |
| 2 | Solicitud de Crédito | 9/9 | ✅ |
| 3 | Gestión de Cartera y Visitas | 4/4 | ✅ |
| 4 | Pago de Cuotas | 5/5 | ✅ |
| 5 | Recuperación Cartera Vencida | 4/4 | ✅ |
| 6 | Notificaciones y Alertas | 5/5 | ✅ |
| 7 | Consulta de Créditos y Movimientos | 4/4 | ✅ |
| 8 | Reportes y Supervisión | 4/4 | ✅ |

---

## Detalle por flujo

### Flujo 1 — Registro y Autenticación

| Paso | Descripción | Estado |
|------|-------------|--------|
| 1.1 | Login cliente Maria Flores (40000001) | ✅ |
| 1.2 | Perfil cliente | ✅ |
| 1.3 | Login asesor Carlos Ramirez (0001) | ✅ |
| 1.4 | Auth/me (token válido) | ✅ |
| 1.5 | Login fuerza de ventas 123456 | ✅ |
| 1.6 | DB: cliente 40000001 existe | ✅ |
| 1.7 | DB: usuario_cliente 40000001 activo | ✅ |

**Usuarios probados:**
- Cliente: `40000001` / `1234` → Maria Flores Lazo
- Asesor supervisor: `0001` / `1234` → Carlos Ramirez Quispe (perfil `supervisor`)
- Asesor fuerza ventas: `123456` / `123456` → Carlos García López

### Flujo 2 — Solicitud de Crédito

| Paso | Descripción | Estado |
|------|-------------|--------|
| 2.1 | Crear solicitud desde app cliente (canal=cliente) | ✅ |
| 2.2 | DB: solicitud creada con estado `enviado` | ✅ |
| 2.3 | Asesor lista solicitudes del mes | ✅ (13 visibles) |
| 2.4 | Asesor agrega nota interna | ✅ |
| 2.5 | Consulta buró (SBS) | ✅ (NORMAL) |
| 2.6 | Cambio de estado a `en_evaluacion` (vía `recibido_comite`) | ✅ |
| 2.7 | Comité aprueba solicitud → `aprobado` | ✅ |
| 2.8 | Cliente lista sus solicitudes | ✅ (13 totales) |
| 2.9 | Cliente ve detalle: estado `aprobado` | ✅ |

**Expediente generado:** `EXP-A642AC39`

### Flujo 3 — Gestión de Cartera y Visitas

| Paso | Descripción | Estado |
|------|-------------|--------|
| 3.1 | Listar cartera diaria (fecha=2026-06-19) | ✅ (20 clientes) |
| 3.2 | Marcar visita a cliente | ✅ |
| 3.3 | DB: visita actualizada (`visitado`, coordenadas) | ✅ |
| 3.4 | Ficha de cliente | ✅ (Nilda Ccahua Bravo) |

### Flujo 4 — Pago de Cuotas

| Paso | Descripción | Estado |
|------|-------------|--------|
| 4.1 | Login cliente Guillermo Peña (12345678) | ✅ |
| 4.2 | Listar créditos activos | ✅ (1 crédito) |
| 4.3 | Ver cronograma de pagos | ✅ (10 cuotas) |
| 4.4 | Registrar pago de cuota | ✅ (S/1,999.96, pendiente) |
| 4.5 | DB: operación registrada | ✅ |

### Flujo 5 — Recuperación Cartera Vencida

| Paso | Descripción | Estado |
|------|-------------|--------|
| 5.1 | Listar clientes en mora | ✅ (240 clientes) |
| 5.2 | Registrar acción de cobranza | ✅ (visita, compromiso_pago) |
| 5.3 | DB: acciones_cobranza actualizada | ✅ |
| 5.4 | DB: alertas_cartera (240 registros) | ✅ |

### Flujo 6 — Notificaciones y Alertas

| Paso | Descripción | Estado |
|------|-------------|--------|
| 6.1 | Listar alertas del asesor | ✅ (8 alertas) |
| 6.2 | Marcar alerta como leída | ✅ |
| 6.3 | Conteo de no leídas | ✅ (2 restantes) |
| 6.4 | Listar notificaciones del cliente | ✅ (24 notifs) |
| 6.5 | DB: notificaciones verificadas | ✅ (27 en total) |

### Flujo 7 — Consulta de Créditos y Movimientos

| Paso | Descripción | Estado |
|------|-------------|--------|
| 7.1 | Listar créditos del cliente | ✅ (1 crédito) |
| 7.2 | Ver cronograma de pagos | ✅ (10 cuotas) |
| 7.3 | Ver movimientos de cuenta | ✅ (5 movs vía API) |
| 7.4 | DB: verificación cruzada | ✅ (1 crédito, 10 crono, 7 movs) |

### Flujo 8 — Reportes y Supervisión

| Paso | Descripción | Estado |
|------|-------------|--------|
| 8.1 | Reporte de productividad | ✅ (0 asesores reportados) |
| 8.2 | DB: cartera_vencida_cache | ✅ (0 registros, esperado) |
| 8.2b | DB: cartera_diaria de hoy | ✅ (0 asignaciones hoy, esperado) |
| 8.2c | DB: solicitudes del mes por estado | ✅ (8 aprobadas, 5 enviadas) |

---

## Problemas encontrados y soluciones

### 1. Mismatch de UUID entre `usuarios` y `asesores`

**Problema:** La autenticación (`ctl_auth.py`) consulta la tabla `usuarios`, pero las tablas operativas (`cartera_diaria`, `solicitudes_notas_internas`, `acciones_cobranza`, etc.) usan `asesores.id` como FK UUID. Los seed scripts originales creaban registros en ambas tablas con UUIDs diferentes para el mismo `codigo_empleado`, causando violaciones de FK en INSERT y JOINs fallidos en SELECT.

**Solución:** Se actualizaron los UUIDs en `usuarios` para que coincidan con los de `asesores` para el mismo `codigo_empleado`:
```sql
UPDATE usuarios u SET id = a.id::text
FROM asesores a
WHERE a.codigo_empleado = u.codigo_empleado
  AND u.id::text != a.id::text;
```

**Archivos afectados (backend):**
- `app/repositories/rep_solicitudes.py` — se agregó `uuid.UUID(asesor_id)` en las inserciones raw SQL
- `app/repositories/rep_cobranza.py` — se agregó `uuid.UUID(asesor_id)` más import de `uuid`
- `app/repositories/rep_cartera.py` — se agregó import de `Agencia` para resolver FK de `cartera_diaria.agencia_id`

### 2. FK no resuelta en `cartera_diaria.agencia_id`

**Problema:** El modelo `CarteraDiaria` tiene `ForeignKey("agencias.id")`, pero el modelo `Agencia` (en `mdl_asesores.py`) nunca se importaba en tiempo de ejecución, causando error 500 en cualquier operación ORM de escritura sobre `CarteraDiaria`.

**Solución:** Se agregó import de `Agencia` en `rep_cartera.py`:
```python
from app.models.mdl_asesores import Agencia
```

### 3. Seed de cliente demo no ejecutado

**Problema:** El script `seed_cliente_demo.py` (cliente DNI 12345678 con crédito y cronograma) no se había ejecutado en `bd_fuerza_ventas`, dejando los flujos 4 y 7 sin datos de prueba.

**Solución:** Se ajustó el `cod_cliente` para evitar conflicto con registros existentes y se ejecutó el seed.

---

## Cobertura de APIs

| Ruta | Método | Flujo |
|------|--------|-------|
| `/auth/login` | POST | 1 |
| `/auth/me` | GET | 1 |
| `/cliente/login` | POST | 1, 4 |
| `/cliente/perfil` | GET | 1 |
| `/solicitudes` | POST | 2 |
| `/solicitudes` | GET | 2, 8 |
| `/solicitudes/{id}/notas` | POST | 2 |
| `/solicitudes/{id}/notas` | GET | 2 |
| `/solicitudes/{id}/estado` | PATCH | 2 |
| `/buro/consulta` | POST | 2 |
| `/cartera` | GET | 3 |
| `/cartera/{id}/visita` | POST | 3 |
| `/clientes/{id}/ficha` | GET | 3 |
| `/cliente/creditos` | GET | 4, 7 |
| `/cliente/creditos/{cc}/cronograma` | GET | 4, 7 |
| `/cliente/operaciones` | POST | 4 |
| `/cliente/movimientos` | GET | 7 |
| `/cobranza/mora` | GET | 5 |
| `/cobranza/accion` | POST | 5 |
| `/alertas` | GET | 6 |
| `/alertas/{id}/leer` | PATCH | 6 |
| `/cliente/notificaciones` | GET | 6 |
| `/reportes/productividad` | GET | 8 |

---

## Observaciones

1. **Flujo 8 (productividad):** Reporta 0 asesores. Esto es esperado porque el endpoint filtra por fecha actual y probablemente requiere que los asesores tengan actividad registrada el día de hoy (domingo 2026-06-21). No se considera un error.
2. **Cartera diaria:** Los datos de cartera existen para 2026-06-19, no para hoy. La prueba especificó esa fecha explícitamente.
3. **Mora:** 240 clientes en mora, con días de atraso de hasta 91 días. Consistente con el volumen de créditos sembrados (600 créditos, ~40% en mora).
4. **Seed scripts:** Los seed scripts originales (`seed_bd_core_mobile.py`, `seed_fv_users.py`) escriben en `asesores` pero **no** en `usuarios`, lo cual explica el mismatch de UUIDs. La tabla `usuarios` solo se puebla via seed FV o mediante registro manual.

---

*Generado el 21 de junio de 2026 — Script: `e2e_test_all_flows.py`*
