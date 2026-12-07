---
name: q:deploy
description: "Trigger: /q-deploy, deploy, desplegar, publicar app, go live, paso 8.5. Protocolo agnóstico de despliegue en producción ejecutado únicamente tras firma humana en Paso 8 (REVIEW.md)."
license: Apache-2.0
metadata:
  author: QuantumEdu
  version: "1.0.0"
  context_policy: "PROGRESSIVE"
  requires: ["references/execution-authority.md", "REVIEW.md"]
  may_call: []
  produces: ["Deploy Ledger", "Post-Deploy Verification Report"]
---

# q:deploy v1.0 — Protocolo Agnóstico de Despliegue (Paso 8.5)

> **Principio Rector:** Desplegar no es construir ni refactorizar. Es aprovisionar infraestructura, inyectar configuración segura y probar con evidencia real que la URL viva funciona.

## 1. Quick Bootstrap & Triggers
- **Cuándo Aplica**: Exclusivamente **después** de que Paso 8 (`REVIEW.md`) cuente con firma humana explícita en el chat (`READY FOR DEPLOY`), o bajo `/q-deploy` con autorización expresa del entorno destino.
- **Cuándo NO Aplica (Anti-Triggers)**:
  - ⛔ **PROHIBIDO desplegar sin firma humana en Paso 8**.
  - ⛔ **PROHIBIDO agregar features, rediseñar UI o refactorizar durante el deploy** (si falta compatibilidad de producción, se registra en D1 y se aprueba antes).
  - ⛔ **PROHIBIDO copiar `.env` local a producción** o imprimir secretos en consola/chat.
- **Política de Contexto**: `PROGRESSIVE`. Cargar cada referencia en `skills/q-deploy/references/` solo al llegar a su fase.

## 2. Invariantes No Negociables
1. **`--help` del CLI real supera a docs y skills**: antes de ejecutar comandos de plataforma, consultar `--help` del binario instalado.
2. **URL pública observada, nunca predicha**: leer el dominio/URL asignado desde la salida de la plataforma antes de derivar callbacks OAuth, orígenes o CORS.
3. **Secretos por `stdin` con `printf '%s'`**: jamás usar `echo` (agrega `\n`) ni pipelines con `\r\n`, y jamás imprimir valores o colas en chat/logs.
4. **Pagos en test mode por defecto**: pasar a modo live exige autorización humana explícita e independiente.
5. **Ledger incremental fail-closed**: escribir en `.q-agent/deploy-ledger.md` al instante en que nace cada recurso; ante falla a mitad, detenerse sin destruir recursos ya creados.
6. **Exit code 0 del CLI no prueba el deploy**: el cierre exige verificación viva sobre la URL pública reportada.

## 3. Contrato de Ejecución (D1 a D5)

- [ ] **D1 — Preflight Read-Only** → Leer `skills/q-deploy/references/preflight-and-secrets.md`.
  - Inspeccionar CLI instalado (`--help`), cuenta/equipo activo, stack, gestor de paquetes, migraciones y persistencia (bloquear temprano si hay **SQLite WAL** hacia un host serverless de disco efímero como Vercel sin plan de migración aprobado).
  - Inventariar variables de entorno requeridas desde código/config sin mutar nada.
- [ ] **D2 — Hoja Única de Aprobación e Higiene de Secretos** → Leer `skills/q-deploy/references/preflight-and-secrets.md`.
  - Clasificar cada variable (`copiar`, `transformar`, `regenerar`, `rechazar` flags locales/sandbox).
  - Presentar en un solo bloque todo cambio de infraestructura o credencial humana faltante antes de crear recursos.
- [ ] **D3 — Provisión y Ledger Incremental** → Leer `skills/q-deploy/references/ledger-and-recovery.md`.
  - Verificar existencia previa (*check-before-create*) para evitar duplicar bases, stores o webhooks.
  - Registrar cada recurso creado en `.q-agent/deploy-ledger.md` inmediatamente después de crearlo.
- [ ] **D4 — Ejecución por Adaptador de Plataforma** → Leer `skills/q-deploy/references/adapters.md`.
  - Elegir el adaptador compatible con la arquitectura del proyecto: **Fly.io**, **Docker / VPS**, **Render** o **Vercel**.
  - Inyectar variables por `stdin` (`printf '%s'`) **antes** del build cuando la plataforma importe clientes en compilación.
- [ ] **D5 — Gate Post-Deploy en Vivo** → Leer `skills/q-deploy/references/post-deploy-gate.md`.
  - Probar la URL pública reportada: status HTTP, endpoint `/health` con conectividad real a BD, frontera de auth y readiness de integraciones.
  - Clasificar cada chequeo con 3 estados explícitos: `VERIFIED`, `UNREACHABLE` o `FAILED`.

## 4. Completion Gate
- `[COMPLETE]`: Todos los recursos registrados en `.q-agent/deploy-ledger.md`, URL pública reportada y chequeos críticos en `VERIFIED` (los no alcanzables nombrados explícitamente).
- `[BLOCKED - reason]`: Falta firma de Paso 8, incompatibilidad de persistencia (ej. SQLite WAL en host efímero sin migración aprobada) o credencial humana requerida.
- `[FAILED - reason]`: Error no reintentable de build/migración o gate post-deploy `FAILED`; recursos preservados y reportados desde el ledger.
