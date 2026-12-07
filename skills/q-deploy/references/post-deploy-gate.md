# D5 — Gate Post-Deploy en Vivo

> **Regla Dura:** El gate se pasa corrigiendo el despliegue, nunca relajando aserciones. Un chequeo que no pudo correrse se **nombra explícitamente**, jamás se reporta como aprobado.

## 1. Matriz de Verificación Obligatoria (3 Estados)
Cada verificación sobre la URL pública real reportada en D4 recibe exactamente uno de tres estados:
- `VERIFIED`: Comando real ejecutado contra producción con evidencia observable esperada.
- `UNREACHABLE`: No pudo probarse (ej. falta cuenta de prueba, webhook requiere evento externo, DNS aún propagando). Debe quedar explícito en el reporte.
- `FAILED`: Falló contra producción; detiene el cierre como `[FAILED]`.

| Chequeo | Qué prueba (y qué NO prueba) | Ejemplo de sonda |
|---|---|---|
| **1. URL Canónica y TLS** | El dominio público responde HTTPS válido sin redirect loop hacia `localhost` | `curl -fsSIL --max-time 15 https://<url>` |
| **2. Conectividad Real a BD** | Un HTTP 200 en `/` estático **NO** prueba la BD. Probar endpoint `/health` o lectura dinámica real | `curl -fsS --max-time 15 https://<url>/health` |
| **3. Frontera de Auth (Fail-Closed)** | Rutas protegidas rechazan peticiones anónimas con `401`/`403`/redirect a login | `curl -s -o /dev/null -w "%{http_code}" https://<url>/api/private` |
| **4. Integraciones y Jobs** | Webhooks registrados sin duplicados, colas activas, modo test de pagos confirmado | Inspección vía CLI del proveedor / endpoint de estado |
| **5. Cero Secretos Expuestos** | Ni el HTML, ni `/settings/system`, ni headers filtran claves o connection strings | Revisar payload devuelto por rutas públicas/estado |

## 2. Reporte Final de Entrega al Usuario
Al cerrar `q-deploy`, entregar un resumen corto con:
1. **Estado final**: `[COMPLETE]` / `[BLOCKED - ...]` / `[FAILED - ...]`.
2. **URL pública real** y **plataforma**.
3. **Tabla de chequeos D5** (`VERIFIED` / `UNREACHABLE` / `FAILED`) con comando resumido.
4. **Pendientes humanos** (si los hay: verificación de dominio email, paso manual a pagos live, DNS).
5. **Ruta al ledger**: `.q-agent/deploy-ledger.md`.
