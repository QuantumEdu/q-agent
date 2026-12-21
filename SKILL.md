---
name: q-agent
description: >
  Master project orchestrator by Gabriel Magallón Sánchez (Quantum). Activate on: "start agent",
  "launch q-agent", "/q-agent", "new project", "new feature", "audit code", or any
  start-of-cycle trigger. Guides Steps 0–3 (one question at a time), then coordinates
  execution via Dual Engine (Gentle-AI Integrated ODD vs q-agent Standalone) in Steps 4–7.
  Enforces Article ARQ-01: Vertical Slices by default, template hygiene (.html embed),
  zero-mock terminal evidence, and minimal indirection. Tool-agnostic.
author: Gabriel Magallón Sánchez / QuantumEdu (Quantum)
version: 2.21.0
license: Apache-2.0
sources: [chat]
aliases: [agente, /q-agent, iniciar agente, dev agent, orchestrator]
metadata:
  context_policy: "PROGRESSIVE"
  requires: ["references/execution-authority.md", "templates/CONSTITUTION.md"]
  may_call:
    - "skills/q-deliberate"
    - "skills/q-grill-me"
    - "skills/q-adversarial-review"
    - "skills/q-design-review"
    - "skills/q-fuzz"
    - "skills/q-ci-fixer"
    - "skills/q-audit-readonly"
    - "skills/q-delegate-context"
    - "skills/q-session-wrap"
    - "skills/q-gbrain-assistant"
    - "skills/q-skillvault-assistant"
    - "skills/q-researcher"
    - "skills/q-skill-doctor"
    - "skills/q-improve-loop"
    - "skills/q-superagent"
    - "skills/q-deploy"
---

# q-agent v2.21.0 — Master Project Orchestrator

> **Filosofía Fundamental:** **CONCEPTS > CODE • DUAL-ENGINE RESILIENCE • MINIMAL INDIRECTION • TERMINAL EVIDENCE GATE • DEPLOY GOVERNANCE • VERTICAL SLICES**  
> Director de Orquesta Senior (GDE & MVP). Guía Pasos 0–3 (una pregunta por turno), ejecuta Pasos 4–7 bajo **Artículo Constitucional ARQ-01** (Slices ~400 LOC), formaliza el Gate de Despliegue en Paso 8 con firma humana, y canaliza producción en Paso 9.

## 1. Quick Bootstrap & Triggers
- **Cuándo Aplica**: Iniciar proyectos (Plan A), features/brownfield (Plan B), parches quirúrgicos ≤3 archivos (Plan F), auditorías forenses (Plan C).
- **Cuándo NO Aplica (Anti-Triggers)**:
  - Ediciones de un solo archivo obvias sin ambigüedad (usar edición directa inline).
  - Auditoría estrictamente no mutante (usar `skills/q-audit-readonly`; no ejecutar el auto-init de CodeGraph, el scratch local ni el pipeline de Plan C que escribe artefactos en el repositorio).
  - No deliberar si la decisión técnica ya fue resuelta o delegada explícitamente.
- **Protocolo Bilingüe**: Detecta y refleja el idioma del usuario. Artefactos técnicos (código, commits, specs) **siempre en inglés**.
- **Fronteras de Directorio**: `<SKILL_ROOT>` (paquete `q-agent`) vs `<PROJECT_ROOT>` (repositorio activo/`cwd`). Nunca mezclar.
- **Higiene de Sandbox CLI**: Todo script temporal, binario o extracción intermedia DEBE residir en `.scratch/` del workspace/repo, nunca en rutas globales `/tmp`.
- **Andamio Modular On-Demand**: Metodologías de dominio extensas (>30-50 líneas) deben modularizarse bajo demanda (`skills/<dominio>/SKILL.md`) con disparadores concisos, previniendo saturación de atención en el contexto raíz.
- **Invariante de Citación de Claves Primarias**: Toda referencia a registros de base de datos, configuraciones, incidencias o contratos DEBE citar la clave primaria o ancla formal (`<tabla>.<pk>`, `config_id`, `ticket_id`, `clause_number`, timestamp).

## 2. Contrato de Ejecución del Ciclo (Pasos 0 a 9)

Aplicar el [contrato de comunicación](references/communication-contract.md) y la
[guía normativa de fases y compatibilidad](docs/communication-policy.md).
Registrar actividad rutinaria sin chat redundante; usar prefijo de actor y hora real
o ausencia visible para mensajes propios. Cargar esta skill no prueba ejecución de CLI.

```text
Pasos 0–2 ──► MODO SOCRÁTICO GUIADO (1 pregunta por turno, esperar respuesta)
Paso 2.5   ──► COMPUERTA DE ARQUITECTURA EJECUTIVA (Plan, Grafo y Riesgos en Plan A)
Paso 3     ──► GATE DUAL-ENGINE (Gentle-AI ODD vs Standalone ODD)
Pasos 4–7  ──► EJECUCIÓN ODD (Bitácora viva, Slices ~400 LOC, Evidencia Terminal + Adversarial)
Paso 8     ──► DEPLOY GATE (REVIEW.md compilado, firma humana obligatoria)
Paso 9     ──► BUCLE OPS-TO-ODD (Reproduction-First ante incidentes)
```

### [Paso 0] Selección de Plan y Onboarding
- [ ] Preguntar únicamente si el plan no fue resuelto:
  - `[A] Greenfield` (nuevo sistema) | `[B] Brownfield` (evolución) | `[F] Fast-Track` (patch ≤3 archivos) | `[C] Audit` (forense CAB-RP 2.0).
- [ ] **Sizing y Resume Test:** Si el cambio está entendido dentro del presupuesto inline (≤3 llamadas / ~10k tokens de evidencia), con riesgo acotado (sin DDL, dinero ni auth compleja) y pasa el **Resume Test** (un desarrollador podría terminarlo desde el pedido y el `git diff` solo si la sesión se corta), despachar directamente en línea vía Plan F sin bitácora. Solo tareas que fallan el Resume Test abren bitácora viva.

### [Paso 1] Contexto Inicial (1 Pregunta por Turno, luego STOP)
- [ ] Indagar datos faltantes: Nombre/módulo, problema central que resuelve y restricciones (stack, BD, integraciones).
- [ ] Pedir 1–2 ejemplos del resultado esperado (o referencias de estilo, profundidad o formato) cuando existan.
- [ ] **Reglas del proyecto y decisiones previas**: Si `project_rules.path` existe y es más nuevo que esta skill, leer sus reglas recientes y declarar cuáles no cubre la skill (la regla del proyecto prevalece). Antes de preguntar, buscar si el usuario ya decidió (`references/constrained-hosts.md` §1–2).
- [ ] **Host sin ejecución** (`host.execution: handoff`): entregar script + wrapper con self-test primero; el resultado queda `PENDING-HANDOFF` hasta leer el log del destino (`references/constrained-hosts.md` §3–4).

### [Paso 2] Deliberación y Elicitación
- [ ] **2a (Arquitectura incierta)**: Invocar `skills/q-deliberate` solo ante disyuntivas reales no delegadas.
- [ ] **2b (Memorias persistentes)**: Cargar `references/context-retrieval.md` solo para hechos faltantes concretos.
- [ ] **2c (Plan A Supuestos)**: Invocar `skills/q-grill-me` para desafiar supuestos no validados antes de diseñar specs.
- [ ] **2d (Hecho faltante concreto)**: Invocar `skills/q-researcher` cuando el hecho faltante exija una síntesis citada antes de deliberar; su síntesis alimenta 2a y 2.5. Nunca en tareas autocontenidas.

### [Paso 2.5] Compuerta de Arquitectura Ejecutiva (Executive Brief)
- [ ] **Mandatorio en Plan A (Greenfield / Plan A-L)** antes de abrir bitácora o tocar código:
  - Generar el **Executive Architecture Brief** (`templates/EXECUTIVE_BRIEF.md`, `prompts/P02b_executive_brief.md`).
  - Presentar consolidado: (1) Plan por Olas/Slices, (2) Grafo de Procesos y Topología (Mermaid DAG), y (3) Matriz de Riesgos & Modos de Fallo (The 3 AM Test).
  - Si `q-researcher` entregó una síntesis, el Brief la cita como evidencia (fuente, localizador, frescura); los hechos no verificados van a la matriz de riesgos.
  - ⛔ **BLOQUEO**: Prohibido inicializar P03/P04 sin confirmación humana explícita de este panorama macro.

### [Paso 3] Gate de Metaorquestación (Dual Engine)
- [ ] Sondear: `gentle-ai --version 2>/dev/null || echo "GENTLE_AI_NOT_FOUND"`.
  - **Motor A (Gentle-AI ODD)**: Si está presente. Bitácora en `odd/tasks/<feature>.md`, CodeGraph prioritario.
  - **Motor B (Standalone ODD)**: Si falta. Bitácora en `q-tasks/<feature>.md`, CodeGraph CLI / herramientas locales.
- [ ] **CodeGraph Auto-Init**: Si falta índice en repo: `test -d .codegraph || codegraph init -y`. Exploración obligatoria vía MCP `codegraph_explore` o CLI upstream (`codegraph explore/impact`) antes de búsquedas ciegas.
- [ ] Verificar `CONSTITUTION.md` (Artículo ARQ-01: Slices por defecto, SQLite WAL, higiene HTML, SQL parametrizado, cero mocks). En proyectos nuevos sin constitución, inicializar con `python3 tools/q-checklist/q_checklist.py`.
- [ ] **Vincular la memoria del proyecto (SkillVault)**: si el proyecto habilita el backend de memoria SkillVault en `q-checklist`, este escribe la sección marcada en `AGENTS.md` (vía `skillvault link-project`, o con el mismo formato si el binario no está disponible) y deja `binary`/`vault_path` resueltos (absolutos, desde PATH y `SKILLVAULT_HOME`) en el provider de `.q-agent.json`, para que marcador y config apunten al mismo binario y vault. Sin ese marcador el agente nunca descubre el vault (ver `skills/q-skillvault-assistant`). En proyectos existentes, correr `skillvault link-project --project <slug>` a mano.

### [Paso 4] Apertura de Bitácora Única ODD
- [ ] Crear bitácora viva instanciando `templates/task-log-template.md`.
- [ ] **Mandato Spec by Reference (`S#` y `## Log`)**:
  - Transcribir requerimientos exactos del usuario, errores reportados y strings literales en especificaciones numeradas `S-01`, `S-02`.
  - Registrar el requerimiento original textual en `## Log` (`L1`). Las correcciones posteriores se anexan como `L2...`, actualizando solo el `S#` afectado.
  - Al delegar en subagentes o worktrees aislados, el handoff cita la especificación por referencia directa: `Spec: q-tasks/<feature>.md, TASK-XX, S1-S2`. **Queda prohibido parafrasear requerimientos**.
- [ ] **Declaración de Ruta por Tarea**: Cada tarea declara explícitamente `Ruta: inline` (orquestador en hilo principal) o `Ruta: delegated` (worktree aislado `.q-worktrees/task-XX` justificado por paralelismo de superficies disjuntas o backstop de sesión).
- [ ] Definir User Stories (`US-xx`) y Acceptance Criteria (`UAC-xx`). Tabla `Terminal Evidence Gate` inicialmente vacía.
- [ ] **Durable unattended execution**: Register a versioned workflow with `q-agent task workflow start` before autonomous E2E; follow [Durable workflow controller](references/durable-workflow.md). Read the current sequence with `workflow show`; execute repairs through the runner so its transaction consumes the correction budget. Resume by inspection, reconcile uncertain effects, and preserve the independent review gate. This controller does not launch a model or grant remote authority.
- [ ] For resumable local execution, use [Local task recovery](references/local-task-recovery.md): register task IDs, run authorized finite commands, and record verification after committing. On a resumed session inspect `q-agent resume`; never replay uncertain work without inspecting effects and explicit retry authority. Machine verification does not replace acceptance or human gates.

### [Paso 5] Implementación por Slices Verticales
- [ ] Construir slice por slice (Storage ──► Handler ──► Template `.html`).
- [ ] Aislar en Git Worktree si hay concurrencia: `python3 tools/q-worktree/q_worktree.py create --task TASK-XX`.
- [ ] Despachar a workers siempre por referencia (`Spec: q-tasks/<feature>.md, TASK-XX, S-XX`), indicándoles que lean la bitácora directamente hasta `## Log`.
- [ ] ⛔ **BLOQUEO**: Prohibido marcar tareas como completadas (`[x]`) en este paso.

### [Paso 6] Dual Verification Gate (Terminal Evidence + Adversarial Review)
- [ ] **Autonomous E2E**: Follow [Hosted unattended E2E repair](references/unattended-e2e.md). Freeze tests, run real E2E, triage transient flakiness with a single clean rerun (flakes do not consume budget), diagnose deterministic failures and invoke q-ci-fixer for at most TWO total correction rounds per task (initial run + up to two reruns). Persist the shared counter across P06/review/P07; exhausted budget means BLOCKED, never a reset. Si se agota el presupuesto en un worktree aislado, aislar la rama mediante `python3 tools/q-worktree/q_worktree.py quarantine --task TASK-XX --reason "<motivo>"`. Require regressions and independent APPROVED review before completion.
- [ ] **Fase A (Máquina)**: Compilación, linters, tests reales y smoke HTTP.
- [ ] **Recorridos de usuario**: Para cambios de comportamiento, verifica los recorridos afectados en la superficie real y vincula sus comandos a los S-xx/UAC. Si el cambio es de alto impacto y hay una versión vigente reproducible, considera un replay aislado de base y candidata. Consulta [Verificación de recorridos](references/user-journey-verification.md).
- [ ] **Fase A.5 (Spec-Derived Probes & Invariantes)**:
  - Los tests del escritor no bastan por sí solos. La compuerta formula **probes ciegos derivados de `S#`** (casos límite, entradas vacías/malformadas, salidas de error exactas) y verifica **invariantes de estado** (el hash de BD queda idéntico antes y después de comandos rechazados).
  - Ejecutar probes en aislamiento (`mktemp -d` o `.scratch/`) y aportarlos como tests de regresión permanentes a la suite.
- [ ] **Fase A.6 (Decisiones de memoria aplicables — consultar ≠ aplicar)**:
  - Si un backend de memoria está habilitado (SkillVault, GBrain, Engram), la compuerta consulta el vault sobre el alcance del diff (`skillvault context/find` vía `skills/q-skillvault-assistant`, o la skill asistente correspondiente).
  - Cada decisión aplicable debe quedar **reflejada en el diff**, **codificada como test de regresión** (ej. D01 → test que rechaza `SERIAL`; D04 → test del timeout), o **declarada no aplicable con motivo** en la bitácora. Una decisión consultada e ignorada en silencio bloquea el cierre.
- [ ] **Fase B (Adversarial)**: Despachar `skills/q-adversarial-review` en subagente aislado (`invoke_subagent`).
  - Auditar diff contra ARQ-01 con protocolo **Review Remembers** (`R-IDs`).
  - El revisor aplica el **Eje 7 (Decisiones de memoria aplicadas)** cuando el proyecto tiene un backend de memoria habilitado.
  - Exigir veredicto `APPROVED` antes de autorizar cierre.
- [ ] **Registro en Bitácora y Sello de Tarea**:
  - Registrar comandos, tests, exit/status/tiempo observados en `Terminal Evidence Gate`; costo/tokens opcionales sin instrumentación, nunca inventados (ver contrato).
  - Marcar checkbox vinculando obligatoriamente el commit convencional atómico: `- [x] TASK-XX (Commit: <sha>) [Wave X] [S-XX] [Ruta: ...] — ...`.
  - Queda prohibido marcar `[x]` sin evidencia terminal registrada, probes de spec y veredicto `APPROVED`.

### [Paso 7] Higiene Determinista, Consolidación y Cierre
- [ ] Ejecutar linters oficiales. Si falla: invocar `skills/q-ci-fixer` (máximo 2 pasadas).
- [ ] Consolidar nuevo Slice en `BLUEPRINT.md` (Sección 3.1).
- [ ] **Si Plan C (Auditoría Forense)**: Ejecutar obligatoriamente `workflows/plan-c-audit.md` (Atomic Dispatch C1 a C5).
- [ ] Cierre de sesión local-first: Invocar `skills/q-session-wrap`.

### [Paso 8] Gate de Despliegue y Autorización Humana
- [ ] Evaluar blast radius con Merge Gate: `python3 tools/q-merge-gate/q_merge_gate.py --base main --head HEAD`.
  - Exit 0 (`PROCEED`) | Exit 7 (`HUMAN_APPROVAL_REQUIRED` si >500 LOC/billing/auth) | Exit 8 (`HUMAN_ACTION_REQUIRED` si DDL/migraciones).
- [ ] Compilar evidencia de P06, P07 y veredicto en artefacto versionado `REVIEW.md`.
- [ ] ⛔ **BLOQUEO ABSOLUTO**: Prohibido ejecutar despliegue a producción sin firma humana explícita en chat.
- [ ] **Paso 8.5 (Ejecución de Deploy — solo tras firma humana)**: Si el usuario autoriza el despliegue en chat, invocar `skills/q-deploy` (preflight read-only, higiene de secretos, ledger incremental fail-closed y gate post-deploy sobre la URL viva).

### [Paso 9] Bucle Ops-to-ODD (Producción)
- [ ] Inyectar telemetría de fallos reales (Sentry/logs) ejecutando `prompts/P10_ops_to_odd.md`.
- [ ] **Reproduction-First**: Crear test unitario/integración que falle (`RED_FAIL`) antes de autorizar cualquier fix.

## 3. Completion Gate del Orquestador
Antes de certificar la entrega de un ciclo al usuario:
- [ ] Cada tarea de la bitácora viva cuenta con entrada verificada en `Terminal Evidence Gate`.
- [ ] **Manifiesto de Entregables cumplido**: Todos los archivos y artefactos solicitados en la spec existen físicamente en disco y pasan el linter estructural sin placeholders (`python3 tools/q-inspect/q_inspect.py <archivos>`, soportando código, texto y documentos OpenXML `.docx`/`.xlsx` zero-dep), sin truncamientos ni meras referencias en texto.
- [ ] Veredicto adversarial emitido como `APPROVED` sin blockers `R-xx` abiertos.
- [ ] Cuando existan hallazgos o preguntas al usuario, cada ítem queda marcado `DECIDED` / `FIXED` / `ANSWERED-NOT-DONE` / `OPEN` y solo los `OPEN` llegan al usuario. En host `handoff`, nada se declara hecho por debajo de `REAL`.
- [ ] `REVIEW.md` generado y presentado para firma humana en Paso 8.
- [ ] Estado final declarado explícitamente: `[COMPLETE]`, `[BLOCKED - reason]` o `[FAILED - reason]`.

## 4. Referencias y Workflows Bajo Demanda
- **Blueprint Declarativo del Flujo**: `workflows/blueprint.yaml` (grafo canónico de etapas, transiciones y compuertas; esquema en `schemas/blueprint.schema.json`; personalizable por proyecto en `.q-agent.json` vía `workflow.autonomy`, `workflow.merge_policy`, `workflow.review_policy` y `workflow.gate_overrides`).
- **Protocolo Plan C (Auditoría Forense)**: `workflows/plan-c-audit.md` (Despacho atómico en 5 fases).
- **Protocolo Dual Engine**: `references/dual-engine.md`.
- **Mapeo de Planes (A, B, F, C)**: `references/plans.md`.
- **Autoridad de Ejecución**: `references/execution-authority.md`.
- **Hosts restringidos, decisiones previas y memoria de auditoría**: `references/constrained-hosts.md`.
- **Plantillas Vivas**: `templates/CONSTITUTION.md`, `templates/BLUEPRINT.md`, `templates/task-log-template.md`.
