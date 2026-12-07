# D1 & D2 — Preflight Read-Only e Higiene de Secretos

## 1. Preflight Read-Only (Cero Mutaciones)
El preflight nunca instala paquetes globales, nunca crea proyectos ni escribe variables. Debe poder re-ejecutarse de forma idempotente tras cualquier falla.

1. **Verificar binario real del CLI**:
   - Consultar `<cli> --version` y `<cli> --help` (y subcomandos de env/secrets/status).
   - La salida de `--help` del binario instalado prevalece sobre cualquier documentación o referencia estática.
2. **Verificar cuenta y equipo activo**:
   - Comprobar sesión (`whoami` / `auth status`) y listar organizaciones/equipos; si hay más de uno, confirmar destino antes de crear recursos.
3. **Detectar stack, build y persistencia desde el código**:
   - Lockfile real del gestor de paquetes, script de `build` (si corre migraciones en build, la BD debe existir antes) y motor de BD.

### Matriz de Compatibilidad de Persistencia
| Persistencia / Runtime | Fly.io | Docker / VPS | Render | Vercel |
|---|---|---|---|---|
| **SQLite WAL (ARQ-01)** | Compatible (Volumen persistente) | Compatible (Volumen nombrado) | Solo plan pago (Persistent Disk) | **Incompatible** (disco efímero; requiere migrar a Postgres/Turso) |
| **Go / Python / Rust / Workers 24-7** | Nativo (Micro-VMs) | Nativo (Compose / Coolify) | Nativo (Web Service + Worker) | Limitado (timeouts serverless) |
| **Next.js / Frontend stateless + Postgres** | Compatible | Compatible | Compatible | Nativo |

> Si se detecta SQLite WAL y el destino elegido es Vercel (u otro serverless efímero), **detener en D1** y presentar la disyuntiva al usuario antes de aprovisionar nada.

---

## 2. Clasificación e Higiene de Variables (`.env` NO se copia)
Nunca ejecutar bucles ciegos que copien `.env` a producción. Clasificar cada variable en una de cuatro acciones:

| Categoría | Ejemplos típicos | Acción obligatoria |
|---|---|---|
| **Local / Peligrosa** | `DATABASE_URL=sqlite://...` o `localhost`, `STRIPE_TEST_BYPASS=1`, `DISABLE_WEBHOOK_VERIFY=true` | **Rechazar** — jamás subir a producción |
| **Secretos de firma / sesión** | `SESSION_SECRET`, `AUTH_SECRET`, `JWT_SECRET`, `COOKIE_SECRET` | **Regenerar** en producción (`openssl rand -base64 32`) — nunca reutilizar el secreto dev |
| **Derivadas de URL** | `APP_URL`, `AUTH_URL`, `OAUTH_CALLBACK_URL`, `CORS_ORIGIN` | **Transformar** usando la URL pública reportada por la plataforma |
| **Credenciales externas** | API keys de email, storage, pagos (en test mode por defecto) | **Copiar** desde fuente segura sin imprimir en pantalla |

### Regla de Inyección Limpia (`printf '%s'`)
- En POSIX/Bash, enviar secretos por `stdin` usando `printf '%s' "$VALUE"`, **nunca `echo`** (añade `\n`) ni pipelines PowerShell (añaden `\r\n`).
- Un `\r` o `\n` al final de un signing secret o connection string corrompe firmas y conexiones de forma silenciosa y no puede diagnosticarse leyendo valores en hosts que ocultan secretos.
- Nunca imprimir valores, ni siquiera parciales (`sk-...abc4`), en chat, logs o archivos de bitácora.
