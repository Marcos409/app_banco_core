# Contexto del proyecto — app_banco_core

## Resumen
Backend FastAPI del ecosistema Banco Confianza. Sirve como capa operacional para apps móviles (fuerza de ventas y clientes).

## Conexiones
- DB PostgreSQL: `192.168.1.2:5432` / `bd_fuerza_ventas`
- Servidor: puerto `8003`, host `0.0.0.0`
- Apps frontend: Flutter FV (PostgreSQL directo, sin puerto HTTP), Flutter Clientes (conecta vía REST a :8003), React (puerto 5173)

## Pruebas E2E
- Script: `C:\Users\Marcos\AppData\Local\Temp\opencode\e2e_test_all_flows.py`
- Última ejecución: 2026-06-21 — **9/9 flujos OK (54/54 pasos)**
  - FLUJO 9 (nuevo): Solicitud de crédito ciclo completo → 12/12 pasos OK
- Reportes: `docs/REPORTE_FLUJOS_END_TO_END.md`, `docs/REPORTE_FLUJO_SOLICITUDES.md`
- Resultados JSON: `docs/e2e_results.json`

## Problemas conocidos
1. **UUID mismatch:** `usuarios.id` es String, `asesores.id` es UUID. Los seed scripts crean UUIDs distintos para el mismo `codigo_empleado`. Solucionado actualizando `usuarios.id` = `asesores.id`. Para nuevos seeds, asegurar que coincidan.
2. **FK agencias:** `cartera_diaria.agencia_id` requiere importar `Agencia` de `mdl_asesores` para escrituras ORM. Ya corregido en `rep_cartera.py`.
3. **Raw SQL + UUID:** Los INSERT/UPDATE con raw SQL requieren `uuid.UUID(asesor_id)`. Ya corregido en `rep_solicitudes.py` y `rep_cobranza.py`.
4. **Asesores sin usuarios:** 34 asesores en `asesores`, solo 7 en `usuarios`. La asignación automática puede asignar a asesores sin login. Ejecutar `seed_fv_users.py` para poblarlos.
5. **Flutter FV offline-first:** La app fuerza de ventas usa base de datos local con Supabase deshabilitado. No consume endpoints REST directamente.
6. **app_confianza_clientes timeout:** La app cliente tiene la URL del backend hardcodeada en `lib/core/network/api_client.dart`. Para desarrollo local usar `http://localhost:8003`. Para USB tethering cambiar a `http://10.17.155.155:8003`. Ya corregido a `localhost`.

## Flujo de Solicitudes de Crédito
- Cliente `POST /cliente/solicitudes` → `pendiente`, `asesor_id=NULL`
- Supervisor `GET /solicitudes/pendientes` → ve sin asignar
- `POST /solicitudes/asignacion-automatica` → balanceo de carga entre operadores
- `POST /solicitudes/asignar` → manual
- Oficial `GET /solicitudes/asignadas` → ve sus asignadas (`en_proceso`)
- Oficial `POST /solicitudes/{id}/enviar-comite` → `recibido_comite`
- Admin `PATCH /solicitudes/{id}/estado` → `en_evaluacion`
- Admin `PUT /solicitudes/{id}/aprobar` → `aprobado`
- Admin `PUT /solicitudes/{id}/rechazar` → `rechazado`
- Cliente `GET /cliente/notificaciones` → notificado
- Reporte detallado: `docs/REPORTE_FLUJO_SOLICITUDES.md`

## Comandos útiles
```powershell
# Iniciar servidor
python -m uvicorn main:app --host 0.0.0.0 --port 8003 --reload

# Ejecutar tests E2E
& "venv/Scripts/python.exe" "C:\Users\Marcos\AppData\Local\Temp\opencode\e2e_test_all_flows.py"

# Seed cliente demo
python -m scripts.seed_cliente_demo
```
