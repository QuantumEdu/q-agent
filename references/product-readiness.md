# Product Readiness — Legal, Visibilidad Operativa, OWASP 2025 y Drift de Producto

Referencia bajo demanda para **Paso 2.5 (`EXECUTIVE_BRIEF.md`)**, **P09 (`CAB-RP 2.0`)** y **`skills/q-audit-readonly`**.

---

## 1. Honestidad Legal y Consentimiento de Cookies

> **Regla Dura:** Nunca escribir una cláusula legal que el código no cumpla. Ninguna empresa inventada, jurisdicción asumida, plazo de retención ficticio ni promesa de borrado automático si no existe un job real que la ejecute. Si falta un dato legal del negocio, marcar un placeholder visible (ej. `[COMPANY NAME]`, `[GOVERNING JURISDICTION]`) para impedir su salida a producción por descuido.

### Matriz de Aplicabilidad (Decidir, no preguntar por reflejo)
| Tipo de Aplicación | Privacidad | Términos | Cookie Banner |
|---|---|---|---|
| Herramienta personal (1 usuario, sin registro) | No | No | No |
| Herramienta interna / equipo (solo invitados) | Nota breve de datos almacenados y acceso | Solo si se solicita | No |
| Producto público con registro de usuarios | Sí | Sí | Solo si carga scripts no esenciales |
| Producto público con pagos | Sí | Sí (+ cancelación y reembolsos) | Solo si carga scripts no esenciales |
| Sitio público sin cuentas (con formulario/newsletter) | Sí (solo sobre los datos capturados) | No | Solo si carga scripts no esenciales |

La ausencia justificada es un entregable válido (ej. *"sin páginas legales: herramienta personal sin datos de terceros"*).

### Regla Real de Cookie Banner
- **NO requiere banner**: cookies estrictamente esenciales de sesión/auth, tokens CSRF, preferencia de tema/idioma, fuentes self-hosted, SDKs que solo corren en servidor o redirects a checkout hospedado.
- **SÍ requiere banner**: analytics o session replay en cliente, píxeles de marketing/atribución, embeds de terceros que llaman a su dominio (YouTube, Maps, Intercom, Calendly) o SDKs de pago embebidos en navegador.

---

## 2. Visibilidad Operativa (`/settings/system` o Endpoint de Estado)

Todo producto con integraciones o tareas en segundo plano debe exponer una vista de diagnóstico interno con control de acceso estricto:
- **Con auth**: ruta admin (`/settings/system` o `/admin/system`) protegida en servidor (ocultar el enlace no es seguridad).
- **Sin auth**: solo disponible en desarrollo; retornar `404` en producción.

> **Regla Dura de Secretos:** Reportar exclusivamente si la integración está configurada (`ready: boolean`) y el **nombre** de la variable faltante (`hint`), jamás su valor ni fragmentos enmascarados (`sk-...abc4`).

Componentes mínimos:
1. Estado de integraciones (`ready: true/false` + nombre de env var esperada).
2. Conectividad real a base de datos (query mínima `SELECT 1`, no solo existencia de env var).
3. Bitácora mínima de actividad reciente (`activity_log`) y estado de jobs/emails fallidos.

---

## 3. Lente de Seguridad por Ruta Explotable (OWASP Top 10:2025)

> **Regla Dura:** Nunca concluir *"la aplicación es segura"*. Declarar qué categorías se verificaron, qué hallazgos tienen ruta explotable confirmada y qué áreas fueron inalcanzables.

- **Anclaje canónico:** usar las categorías **OWASP Top 10:2025** (`A01` Broken Access Control, `A03` Software Supply Chain Failures, `A08` Software/Data Integrity Failures, etc.).
- **Ruta explotable obligatoria:** todo hallazgo reportado debe indicar el archivo/línea y cómo un actor externo lo alcanza (ej. `archivo.py:42 — endpoint acepta id sin validar ownership de sesión`). Patrones teóricos sin vector de entrada comprobado se marcan `suspect` o se descartan.
- **Boundary en servidor:** validar sesión/ownership dentro de cada handler, server action o endpoint (nunca confiar solo en middleware o UI oculta).
- **Cero escape hatches:** rechazar `ignoreBuildErrors`, `ignoreDuringBuilds`, `drizzle-kit push` / `db:push` como sustituto de migraciones versionadas o desactivación de lint/typecheck.

---

## 4. Drift de Producto, Legal y Descubribilidad

Contrastar periódicamente la cara pública del producto contra el código vivo (complementado con `python3 tools/q-drift/q_drift.py --root . --check-product`):
- **Promesas caducadas y placeholders:** detectar `"Coming soon"` o marcadores sin resolver (`[COMPANY NAME]`, `[INSERT ...]`, `[GOVERNING JURISDICTION]`) en `README.md`, landing o páginas legales.
- **Contradicciones de descubribilidad:** si `robots.txt` declara `Disallow: /` para `*`, no debe convivir con `sitemap.xml`, `llms.txt` ni directiva `Sitemap:` publicados como si el sitio fuera indexable (y viceversa).
- **Superficie documentada vs real:** comandos, endpoints, herramientas MCP o planes anunciados en landing/docs deben existir en el código actual.
