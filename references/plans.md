# Mapeo de Flujos ODD por Plan de Desarrollo
> Referencia Operativa del Orquestador q-agent v2.0 (Dual-Engine Architecture)
> Todas las rutas son relativas al paquete (`q-agent-v02/`).

La [guía normativa de fases](../docs/communication-policy.md) y el
[contrato de comunicación](communication-contract.md) definen el flujo actual.
Los números P identifican archivos, no equivalencias universales con pasos.
La bitácora activa gobierna alcance, estado y aceptación; informes y variantes
separadas enlazan evidencia sin duplicar estados. Se conservan OpenSpec y A-L
cuando se invocan explícitamente, identificando su documento de alcance en la bitácora.

El grafo legible por máquina de estos planes vive en [`workflows/blueprint.yaml`](../workflows/blueprint.yaml)
(validado por [`schemas/blueprint.schema.json`](../schemas/blueprint.schema.json) y
`python3 tools/q-drift/q_drift.py --check-blueprint`). Cada proyecto puede personalizar
`workflow.autonomy`, `workflow.merge_policy`, `workflow.review_policy` y
`workflow.gate_overrides` en `.q-agent.json` sin editar el core; las compuertas marcadas
con `overridable: false` no pueden desactivarse.

---

## 🏛️ Matriz de Planes y Pipeline ODD

q-agent v2.0 unifica la rigurosidad de negocio con la agilidad técnica eliminando la burocracia de documentos fragmentados (`proposal.md`, `spec.md`, `tasks.md`), sustituyéndola por una **Bitácora Única ODD** y el **Artículo Constitucional ARQ-01**.

```
[Step 0: Selección de Plan (A, B, F, C)]
                  │
                  ▼
[Step 1-2: Contexto Guiado, Elicitación e Investigación]
                  │
                  ▼
[Step 2.5: Compuerta de Arquitectura Ejecutiva (Plan A)]
                  │
                  ▼
[P03: Gate de Metaorquestación (Detección Gentle-AI vs Standalone)]
                  │
                  ▼
[P04: Bitácora Única ODD (BMAD User Stories + Tareas ~400 LOC)]
                  │
                  ▼
[P05: Vertical Slice Apply (Mínima Indirección + Higiene .html)]
                  │
                  ▼
[P06: Terminal Evidence Gate (Exit Code 0 obligatorio en terminal)]
                  │
                  ▼
[P07: Higiene Determinista y Consolidación en BLUEPRINT.md]
                  │
                  ▼
[P09: CAB-RP 2.0 Pre-Release Audit (Solo fin de ciclo / Plan C)]
```

---

## Plan A — Greenfield (Nuevo sistema desde cero)

Aplicable cuando se crea un proyecto nuevo sin código preexistente.

| Paso | Prompt / Plantilla | Artefacto Producido | Ubicación / Rama |
|---|---|---|---|
| **P00** | `templates/CONSTITUTION.md` | `CONSTITUTION.md` (con Artículo ARQ-01 y ADRs base) | Raíz del proyecto / `develop` |
| **P02** | `prompts/P02_context_engineering.md` | Contexto inicial y límites de módulos | Memoria / Internal |
| **P02b** | `prompts/P02b_executive_brief.md` | Executive Architecture Brief (Plan, Grafo Mermaid, Riesgos) | Chat / `EXECUTIVE_BRIEF.md` |
| **P03** | `prompts/P03_gate_metaorquestacion.md` | Selección dinámica de Motor (Gentle-AI vs Standalone) | Registro; chat solo según atención |
| **P04** | `prompts/P04_odd_feature_log.md` | Bitácora ODD con BMAD User Stories y UAC | `q-tasks/<feature>.md` o `odd/tasks/<feature>.md` |
| **P05** | `prompts/P05_vertical_slice_apply.md` | Código del Slice (storage, handlers, templates .html) | `features/<modulo>/` |
| **P06** | `prompts/P06_terminal_evidence_gate.md` | Registro de exit code 0 y evidencia observable | En tabla de la bitácora activa |
| **P07** | `prompts/P07_hygiene_and_blueprint.md` | Linters comprobados + `BLUEPRINT.md` consolidado | Raíz del proyecto |

---

## Plan B — Brownfield (Feature / Evolución sobre código existente)

Aplicable al agregar funcionalidades o refactorizaciones sobre un repositorio vivo.

| Paso | Prompt / Plantilla | Artefacto Producido | Ubicación / Rama |
|---|---|---|---|
| **P01** | `prompts/P01_auditoria_mab_pc.md` | `BLUEPRINT.md` (por Slices) y `CONSTITUTION.md` inicial | Raíz del proyecto / `develop` |
| **P02** | `prompts/P02_context_engineering.md` | Análisis de blast radius e impacto | Internal context |
| **P03** | `prompts/P03_gate_metaorquestacion.md` | Confirmación de Motor y validación ARQ-01 | Registro; chat solo según atención |
| **P04** | `prompts/P04_odd_feature_log.md` | Bitácora ODD con Historias de Usuario BMAD | `q-tasks/<feature>.md` o `odd/tasks/<feature>.md` |
| **P05** | `prompts/P05_vertical_slice_apply.md` | Implementación de Slices Verticales (~400 LOC) | `features/<modulo>/` |
| **P06** | `prompts/P06_terminal_evidence_gate.md` | Verificación terminal obligatoria (cero fakes) | En tabla de la bitácora activa |
| **P07** | `prompts/P07_hygiene_and_blueprint.md` | Limpieza con linters y actualización de `BLUEPRINT.md` | Raíz del proyecto |

---

## Plan F — Fast-Track (Micro-parche o Bugfix quirúrgico en ≤3 archivos)

Aplicable para correcciones urgentes, ajustes de configuración o parches pequeños sin impacto en arquitectura ni modelos de base de datos.
- **Plantilla de Referencia:** Para bugs con severidad o rastreo formal vía Issue, instanciar `templates/bugfix-template.md` con su estructura de 3 invariantes (Defecto Observado, Target EARS, Invariantes Inalterados).
- **Protocolo Reproduction-First:**
  1. Escribir test que reproduzca la falla (`RED_FAIL` obligatoria).
  2. Aplicar corrección quirúrgica en código fuente (Fase Verde `GREEN_PASS`).
  3. Ejecutar linters locales y registrar resultados; uso del proveedor desconocido sin instrumentación.
  4. Commit atómico: `fix: <descripción del error>`.

---

## Plan C — Audit (Auditoría Forense Atómica CAB-RP 2.0 & MAB-PC)

> **Principio de Oro:** *"Completeness is a filesystem property, not an LLM output property."*  
> Aplicable antes de cortes de versión, entrega a producción o evaluación de repositorios heredados.

### ⛔ Invariantes No Negociables del Plan C:
1. **Inmutabilidad Absoluta en Disco & Cero Modo Mixto (Audit + Fix):**
   - El auditor es 100% de solo lectura sobre el código del proyecto (`src/`, `internal/`, `cmd/`, `tests/`).
   - ⛔ **PROHIBIDO SALTAR A PLAN F:** Queda terminantemente prohibido modificar código, crear parches en caliente o intentar corregir errores antes de que la auditoría completa esté validada y certificada en disco. No se puede alternar entre auditor y desarrollador en la misma fase.
2. **Prohibición de Informes Monolíticos Generados por LLM:**
   - ⛔ **PROHIBIDO redactar `AUDIT_REPORT.md` a mano en el chat.** Todos los entregables son ensamblados deterministamente por herramientas a partir de los archivos de ítem en disco.

### 🌊 Matriz de Olas Paralelas de Auditoría (Parallel Audit Waves)

Para evitar la saturación de la ventana de contexto (*Lost in the Middle*) y optimizar el tiempo de ejecución, los 17 ejes forenses se agrupan en **4 Olas Temáticas Paralelas** (más 1 Ola Estratégica):

| Ola | Temática / Dominio | Ítems Asignados | Enfoque de Aislamiento de Contexto |
|---|---|---|---|
| **Wave 1** | **Seguridad & Secretos** | `A02`, `A09`, `A10`, `A11` | Zero blast-radius external scanning: credenciales, inyecciones SQL/XSS, middleware auth/JWT y SSRF |
| **Wave 2** | **Arquitectura, Capas & Contratos** | `A01`, `A06`, `A13`, `A16` | Structural & API boundaries: capas Hexagonal/Clean, catálogo REST/OpenAPI, complejidad ciclomática y multi-tenancy |
| **Wave 3** | **DevOps, Calidad & Confiabilidad** | `A03`, `A04`, `A05`, `A12`, `A14`, `A17` | CI/CD gates, cobertura de tests, typos/500 fatales, drift de dependencias, logs estructurados y disaster recovery |
| **Wave 4** | **Frontend, Diseño & Accesibilidad** | `A07`, `A08`, `A15` | Design system tokens, a11y WCAG 2.1 AA (aria/focus traps) y optimización de render/vitals |
| **Wave 5** | **Evolución Estratégica (MAB-PC)** | `E01`, `E02`, `E03`, `E04`, `E05` | Latencia asíncrona, UX ergonomía, capacidades de dominio core, benchmark de mercado e innovaciones no contempladas |

### 📊 Catálogo Exhaustivo de 17 Ejes Forenses y 3 Niveles de Madurez

| ID | Eje Forense / Slug | Categoría | Wave | Nivel 0 (MVP) | Nivel 1 (Growth) | Nivel 2 (Maturity) |
|---|---|---|:---:|:---:|:---:|:---:|
| `A01` | `architecture-layers` | Architecture | 2 | ✅ | ✅ | ✅ |
| `A02` | `security-secrets` | Security | 1 | ✅ | ✅ | ✅ |
| `A03` | `ci-pipeline-integrity` | DevOps | 3 | ✅ | ✅ | ✅ |
| `A04` | `test-coverage-exists` | Quality | 3 | ✅ | ✅ | ✅ |
| `A05` | `fatal-errors-typos` | Runtime | 3 | ✅ | ✅ | ✅ |
| `A06` | `api-contracts-catalog` | API | 2 | ❌ | ✅ | ✅ |
| `A07` | `ui-design-system` | Frontend | 4 | ❌ | ✅ | ✅ |
| `A08` | `ui-accessibility` | Frontend | 4 | ❌ | ✅ | ✅ |
| `A09` | `owasp-injection` | Security | 1 | ✅ | ✅ | ✅ |
| `A10` | `owasp-auth` | Security | 1 | ❌ | ✅ | ✅ |
| `A11` | `owasp-ssrf` | Security | 1 | ❌ | ✅ | ✅ |
| `A12` | `dependency-drift` | Maintenance | 3 | ❌ | ✅ | ✅ |
| `A13` | `monolith-complexity` | Architecture | 2 | ❌ | ✅ | ✅ |
| `A14` | `observability-logging` | DevOps | 3 | ❌ | ❌ | ✅ |
| `A15` | `performance-rendering` | Frontend | 4 | ❌ | ❌ | ✅ |
| `A16` | `multi-tenant-isolation` | Architecture | 2 | ❌ | ❌ | ✅ |
| `A17` | `disaster-recovery` | Infrastructure | 3 | ❌ | ❌ | ✅ |

- **Nivel 0 (MVP/Bootstrap):** 6 ítems esenciales (`A01`–`A05` y `A09` inyección). Siempre activo en cualquier proyecto. Un ítem obligatorio no evaluado deja el informe `INCOMPLETE`, nunca `PASS`.
- **Nivel 1 (Growth):** 13 ítems acumulados (`A01`–`A13`) + ítems `E01`–`E05` si se activa evolución estratégica.
- **Nivel 2 (Maturity):** 17 ítems completos (`A01`–`A17`) para pre-release a producción, auditorías enterprise y SOC2/ISO readiness.

### 🔄 Pipeline de 5 Fases de Atomic Dispatch:

| Fase | Herramienta / Prompt | Entregable Producido | Ubicación / Comando |
|---|---|---|---|
| **C1. Discovery** | `prompts/P01_auditoria_mab_pc.md` | `CONSTITUTION.md` + `BLUEPRINT.md` | Raíz del proyecto / `audit/<date>` |
| **C2. Atomic Wave Dispatch** | `prompts/P01b_audit_item.md` & `P01c_strategic_item.md` | Archivos atómicos `A01.md`–`A17.md` y `E01.md`–`E05.md` en olas paralelas | `audit/A{ID}-{slug}.md` y `audit/E{ID}-{slug}.md` |
| **C3. Compuerta Mecánica (Gate)** | `tools/q-audit-validator/validate_audit.py` | `audit/AUDIT_GAPS.json` + Validación Exit 0 | `python3 tools/q-audit-validator/validate_audit.py --mode manifest --level [0\|1\|2]` |
| **C4. Agregación Determinista** | `tools/q-audit-aggregator/generate_report.py` | `AUDIT_REPORT.md`, `PLAN_DE_MEJORA.md`, `REMEDIATION_ISSUES.md`, `PROPUESTA_EVOLUTIVA.md` | `python3 tools/q-audit-aggregator/generate_report.py --level [0\|1\|2]` |
| **C5. Cierre** | `skills/q-session-wrap` | Local summary + optional authorized stores + chat report | Chat del orquestador |

The aggregator checks item completion metadata; it does not replace evidence
validation. Run C3 first, or use `tools/q-audit-runner/run_audit.py` for both stages.
Missing, invalid, pending, or mandatory level-0/security `not_assessed` items prevent
a passing report. Reports and plans stay under `audit/` by default; use the explicit
`--root-copies` option only when root plan copies are wanted. An explicit `--output`
continues to select a different report directory.

### ⛔ Regla Dura de la Compuerta Mecánica (Fase C3):
- Si `validate_audit.py` retorna código de salida `1` (`RESULT: REJECTED — Audit items are incomplete`):
  Leer `audit/AUDIT_GAPS.json` y ejecutar como máximo 2 pasadas de corrección por ítem,
  conservando el contador al reanudar. No modificar el código auditado. Si persisten
  gaps o falta acceso/evidencia, detenerse, mostrar el bloqueo y solicitar una decisión
  concreta; nunca certificar `PASS` ni seguir repitiendo indefinidamente. C4 requiere
  Exit Code 0 del validador, pero aún puede declarar ítems obligatorios `INCOMPLETE`.

---

## Plan A-L — Greenfield Large (Features extensos con artefactos separados)

Variante opcional de Plan A para proyectos que superan **20 tareas** o **2 semanas de duración**, donde la frecuencia de cambio del *intent* difiere sustancialmente del avance diario de tareas. En Plan A-L, el **Executive Architecture Brief (P02b)** es obligatorio previo a la apertura de artefactos para fijar el mapa de dependencias y el análisis de riesgos.

| Artefacto | Frecuencia de Cambio | Propósito | Audiencia |
|---|---|---|---|
| `EXECUTIVE_BRIEF.md` | Muy baja (fundacional) | Hoja de ruta en olas, grafo Mermaid de procesos y matriz de riesgos 3 AM | Stakeholders y Arquitecto |
| `intent.md` | Muy baja (estable) | Objetivos de negocio, restricciones, personas y UAC base | Stakeholders y Agente |
| `spec.md` | Media (diseño) | Contratos de API, esquemas SQLite WAL, arquitectura de Slices | Desarrolladores y Agente |
| `odd/tasks/<feature>.md` | Alta (diaria) | Lista atómica de tareas vivas y tabla Terminal Evidence Gate | Agente ejecutor y Reviewer |

- **Regla:** Si la feature es acotada (≤20 tareas, ≤2 semanas), se mantiene el **Living Log Unificado** por defecto para evitar burocracia documental.

---

## Plan O — Ops Bridge (Remediación de Incidentes de Producción)

Activado mediante `/ops-bridge` o el prompt `prompts/P10_ops_to_odd.md`.

| Paso | Prompt / Plantilla | Artefacto Producido | Ubicación / Rama |
|---|---|---|---|
| **P10** | `prompts/P10_ops_to_odd.md` | Bitácora de corrección con telemetría de runtime inyectada | `odd/tasks/fix-*.md` o `q-tasks/` |
| **RED** | Test de reproducción | Test automatizado que falla demostrando el error de runtime | `features/<slice>/reproduction_test.go` |
| **P05/P06** | `prompts/P05_vertical_slice_apply.md` | Corrección quirúrgica y paso a verde con Terminal Evidence Gate | `features/<slice>/` |
| **P08** | `prompts/P08_deploy_gate.md` | Generación de `REVIEW.md` con verificación y autorización de deploy | Raíz del proyecto |

## Modos de Interacción del Orquestador

Load [Human-Scoped Execution Authority](execution-authority.md).
Interaction mode changes pacing, never operation authority. Reuse current human
answers and bounded delegated decisions; stop for unresolved product choices.
Public research within the approved investigation scope and necessary authorized
provider reads proceed without a new consent prompt for each lookup.

Configurables en `.q-agent.json` o seleccionables en el Paso 0:

1. **`supervised` (Supervisado por Compuertas — MODO POR DEFECTO):**
   - El agente registra y evalúa 3 compuertas clave, sin pedir aprobaciones redundantes:
     - **Gate P03:** Selección del Motor y validación de Constitución.
     - **Gate P04:** Validación del alcance y Criterios de Aceptación UAC con el usuario.
     - **Gate P07/P09:** Validación de cierre e integración a ramas principales.
   - At each gate, reuse existing scope/decision evidence. Ask one question and STOP only when a decision or authority is missing.

2. **`interactive` (Mentor Didáctico / Pair Programming):**
   - Explain each step as requested; teaching checkpoints do not reopen settled decisions. Continue covered operations, ask only unresolved choices.

3. **`autonomous` (Desatendido / CI Pipeline):**
   - For implementation E2E, execute [Hosted unattended E2E repair](unattended-e2e.md): initial execution plus at most two corrections, shared durable budget, frozen acceptance tests, regression and independent review. The current agent host performs diagnosis/edits; there is no standalone model controller.
   - Execute only authorized phases and bounded delegated decisions. Stop for unresolved product choices or missing/expired/revoked authority; deploy and merge retain separate human gates.
