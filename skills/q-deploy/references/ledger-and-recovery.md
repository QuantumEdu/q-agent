# D3 — Ledger Incremental Fail-Closed y Recuperación

## 1. Ledger Incremental (`.q-agent/deploy-ledger.md`)
Registrar cada recurso **en el mismo instante en que se crea**, nunca al final ni reconstruido de memoria. Si un paso falla a mitad de camino, el ledger es la fuente de verdad para reportar qué existe, qué cuesta dinero y cómo reanudar o limpiar.

Formato recomendado en `.q-agent/deploy-ledger.md` (no incluir valores de secretos):

```markdown
# Deploy Ledger — <proyecto> (<entorno>)
- Timestamp inicio (UTC): YYYY-MM-DDTHH:MM:SSZ
- Plataforma: <fly | docker-vps | render | vercel>
- URL pública reportada: <pendiente | https://...>

| Recurso | Identificador / Región | Plan / Costo | Comando de limpieza | Estado |
|---|---|---|---|---|
| app | my-app (iad) | free / payg | `fly apps destroy my-app` | CREATED |
| volume | vol_data (1GB) | ~$0.15/mo | `fly volumes destroy <id>` | CREATED |
| env-keys | APP_URL, AUTH_SECRET | $0 | `fly secrets unset <KEY>` | SET |
```

## 2. Idempotencia (Check-Before-Create)
Antes de crear una app, base de datos, volumen o webhook:
1. Consultar la lista de recursos existentes en el proyecto/cuenta.
2. Si ya existe el recurso esperado, **reutilizarlo o reportar el conflicto**; nunca crear un segundo webhook sobre la misma URL (duplicaría eventos y rompería verificación de firmas).

## 3. Política Fail-Closed ante Errores
- **No hacer teardown automático** si falla un paso posterior: destruir una base o volumen que ya aplicó migraciones borra el trabajo válido. Detener, imprimir el ledger actual y esperar decisión humana.
- **Reintentar solo fallas transitorias** (indicándolo explícitamente): timeout de red, base recién creada aún fría, propagación DNS, deploy aún en cola, rate limit `429` o `5xx` transitorio del proveedor.
- **Nunca reintentar sin cambios**: error de compilación/build, rechazo de validación del proveedor o migración SQL fallida.

## 4. Matriz de Reversibilidad (Qué puede y qué no puede deshacerse)
| Elemento | Reversibilidad |
|---|---|
| Registro de deploy fallido | Inofensivo, permanente en historial |
| **Migraciones aplicadas parcialmente** | **No reversible automáticamente** — requiere inspección humana o runbook |
| Base de datos, volúmenes o stores | Eliminables vía CLI/dashboard (pueden generar costo hasta borrarse) |
| Variables / secretos escritos | Removibles por nombre; un valor mal copiado solo se sobrescribe |
| **Precios live en pasarelas de pago** | **No se borran**, solo se archivan/desactivan |
| Registros DNS en registrador externo | Propiedad del usuario — documentar cambio exacto para revertir |
