# D4 — Adaptadores por Plataforma

Elegir el adaptador según la arquitectura del proyecto y validar primero `<cli> --help`.

---

## 1. Fly.io (Recomendado para Go, Python, Docker y SQLite WAL)
- **Preflight**: `fly version`, `fly auth whoami`, `fly deploy --help`, `fly secrets set --help`, `fly volumes --help`.
- **Persistencia SQLite WAL**:
  - Declarar `[mounts]` en `fly.toml` apuntando al directorio de la BD (ej. `/data`).
  - Confirmar `strategy = "rolling"` o `immediate` con `processes` en 1 máquina cuando haya 1 único escritor SQLite local.
- **Secretos (antes del deploy)**:
  - `printf '%s' "$VAL" | fly secrets set KEY=- --stage` (o en lote sin imprimir en stdout/history).
- **Deploy y URL real**:
  - `fly deploy --ha=false` (si single-instance SQLite) o `fly deploy`.
  - Leer URL real con `fly status --json` (campo `Hostname`).

---

## 2. Docker / VPS Propio (Compose, Coolify o Dokploy)
- **Preflight**: verificar acceso SSH / contexto Docker (`docker info`, `docker compose version`), espacio en disco (`df -h`) y proxy inverso (Caddy/Traefik/Nginx) para TLS.
- **Persistencia**:
  - Usar volúmenes nombrados o bind mounts dedicados para datos/SQLite (`chmod` restrictivo al UID del contenedor).
- **Secretos**:
  - Escribir `.env.prod` con permisos `0600` (nunca en repo Git, nunca vía `echo` con saltos extra) y validar variables requeridas con `docker compose config --quiet`.
- **Deploy y Healthcheck**:
  - Construir y recrear sin downtime evitable: `docker compose pull && docker compose up -d --build --wait`.
  - Confirmar estado sano con `docker compose ps` y logs iniciales (`--tail 50`).

---

## 3. Render
- **Preflight**: verificar `render.yaml` (Blueprint) o servicio existente en dashboard/CLI; validar `--help` del CLI si está instalado.
- **Advertencias críticas de plataforma**:
  - El tier gratuito web **se suspende tras 15 min de inactividad** (~1 min cold start) y **no incluye disco persistente** (SQLite se pierde en cada redeploy).
  - La BD Postgres gratuita expira a los 30 días. Para producción con SQLite WAL o disponibilidad continua, usar plan pago con Persistent Disk o migrar BD a servicio gestionado.
- **Deploy**: confirmar health check path configurado (`healthCheckPath`) y variables de entorno cargadas antes del primer build.

---

## 4. Vercel (Next.js / Frontends Stateless + DB Externa)
- **Preflight**: invocar sin instalación global (`npx --yes vercel@latest --version` y `--help`); verificar `whoami` y `teams ls`.
- **Restricción dura**: sistema de archivos serverless de solo lectura/efímero. **No desplegar SQLite local aquí**; exige Postgres/Turso/Neon externo y Blob/S3 para archivos.
- **Variables antes del build**:
  - `printf '%s' "$VAL" | npx --yes vercel@latest env add NAME production` (separado para `preview` / `development`).
  - Muchos clientes SDK se inicializan al importar módulos en `next build`; todas las vars requeridas deben existir antes de correr el deploy.
- **Deploy y URL real**:
  - Capturar la URL devuelta por `vercel deploy --prod` antes de configurar callbacks OAuth o `APP_URL` y re-verificar si se asigna dominio custom.
