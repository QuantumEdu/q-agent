# Changelog

All notable changes to **q-agent** will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [2.21.0] - 2026-12-20

### Added
- `workflows/blueprint.yaml` and `schemas/blueprint.schema.json`: declarative YAML workflow graph covering Plans A, B, F, C, and O (12 stages, inputs/outputs, `worker_mode`, conditional `to`/`when` transitions, policies, and overridable vs mandatory gates).
- `templates/q-agent.json`: optional `workflow` section (`blueprint`, `autonomy`, `merge_policy`, `review_policy`, `gate_overrides`) for per-project customization without editing q-agent core.
- `tools/q-drift/blueprint_checks.py` and `q-drift --check-blueprint` (`--blueprint`, `--config`): zero-dependency stdlib YAML parser and graph/path/override validator (blocks disabling `overridable: false` gates), now also enforced in `.github/workflows/ci.yml`.
- `references/constrained-hosts.md`: rules for hosts that cannot run the project's commands (`PENDING-HANDOFF` and `SANDBOX` / `TARGET` / `REAL` evidence), status read from copies (`MIRROR` with a stale limit), a project rules file that outranks the skill's defaults, a decision check before asking the user (`DECIDED` / `FIXED` / `ANSWERED-NOT-DONE` / `OPEN`), an audit register that skips unchanged subjects, and a timezone setting for logs (PR #52).
- `templates/q-agent.json`: `observability.timezone`, `host.execution`, `host.mirror_stale_minutes` and `project_rules.path` (all optional; defaults keep current behavior, PR #52).

### Changed
- `SKILL.md` Paso 1, Completion Gate, and §4 reference constrained-hosts checks and `workflows/blueprint.yaml`; `references/plans.md` documents the declarative blueprint and `.q-agent.json` `workflow` customization; `workflows/plan-c-audit.md` C1/C5 align `audit/AUDIT_REGISTER.md` with the Phase C3 manifest gate; `references/flight-recorder.md` documents the timezone, `MIRROR`, `PENDING-HANDOFF`, `OVERRIDE` and `[AUDIT]`; `tools/q-drift/q_drift.py` `--check-schema` now validates `host`, `project_rules`, and `workflow`.
- Updated `README.md`, `ATTRIBUTION.md`, and CI validation for v2.21.0 (JSON validation of `templates/q-agent.json` and `schemas/blueprint.schema.json`, plus `q-drift --check-blueprint`).

## [2.20.0] - 2026-12-07

### Added
- **Stack-agnostic deployment skill (`skills/q-deploy/`, Step 8.5)**: executes only after explicit Paso 8 human approval (`REVIEW.md`), enforcing read-only preflight (`--help` precedence and SQLite WAL host-compatibility checks), `printf '%s'` secret hygiene, an incremental fail-closed ledger (`.q-agent/deploy-ledger.md`), adapters for Fly.io, Docker/VPS, Render, and Vercel, and a 3-state live post-deploy verification gate (`VERIFIED`, `UNREACHABLE`, `FAILED`).
- **Product readiness contract (`references/product-readiness.md`)**: covers honest legal pages and essential-vs-tracking cookie banner rules, server-guarded `/settings/system` diagnostics without leaking secrets, and exploit-path-grounded **OWASP Top 10:2025** security review.
- **Opt-in product drift checks (`tools/q-drift/q_drift.py --check-product`)**: detects stale `"coming soon"` claims and unresolved legal placeholders (ignoring fenced/inline code), build/migration escape hatches (`ignoreBuildErrors`, `ignoreDuringBuilds`, `drizzle-kit push`), and `robots.txt` vs `sitemap.xml`/`llms.txt` contradictions.

### Changed
- Wired `skills/q-deploy` into `SKILL.md` (Paso 8.5), `skill.json`, and `skills/INDEX.md`.
- Wired `references/product-readiness.md` and `OWASP Top 10:2025` exploit-path + `--check-product` checks into `templates/EXECUTIVE_BRIEF.md`, `prompts/P09_compliance_audit.md`, and `skills/q-audit-readonly/SKILL.md`.

## [2.19.0] - 2026-12-03

### Added
- `q-hashline` annotates text with line-content anchors, verifies existing anchors, and applies edits atomically. Stale or conflicting anchors fail without changing the file.
- `q-drift --check-cli --check-schema` can check documented Python CLI flags and configuration paths against the source and `templates/q-agent.json`. These checks are opt-in, advisory, and do not edit project files.
- The Ticket Store pilot solution provides a worked example alongside its evaluation materials.

### Changed
- The cockpit and technical audit validator were split into smaller modules. Regression coverage includes stale edit anchors and CLI/configuration drift.
- Cursor runtime links, example-driven onboarding, executable journey checks, and advisory PR risk reports are included in this public release; see the 2.17.x entries below for details.

## [2.17.1] - 2026-12-02

### Added
- `install.sh` links q-agent into Cursor (`~/.cursor/skills/q-agent`), alongside the existing runtimes.
- SKILL.md Paso 1 now asks for 1–2 examples of the expected result (or style, depth or format references) when they exist, so the onboarding output format is agreed instead of guessed.

## [2.17.0] - 2026-11-30

### Added
- P06 links affected user journeys to executable S-xx/UAC acceptance criteria and the existing terminal evidence log. The guided shadow replay compares two isolated local HTTP/SQLite clinic instances while the default repair drill keeps its two reproducible failures.
- GitHub Actions publishes an advisory PR risk report using `q-merge-gate` and the policy from the PR base. Gate results 0/7/8 appear in the job summary. Execution errors fail the report job.

### Removed
- `scripts/audit_api_contracts.js`: the Node copy of the technical audit was not called by `just audit-contracts`, SKILL.md or the README, and still passed contracts on keywords alone. `tools/q-audit-validator/validate_audit.py --mode technical` is now the only implementation.

## [2.16.0] - 2026-11-26

### Added
- **Lint and type gates in CI**: `ruff check .` (`ruff.toml`: pyflakes, pycodestyle errors, bugbear) and `mypy --config-file mypy.ini tools` run on every push/PR, pinned to ruff 0.8.6 / mypy 1.14.1. SKILL.md Paso 7 ("ejecutar linters oficiales") now applies to q-agent itself. CI also runs on Python 3.13 and compiles `tools`, `tests`, `examples` and `evals` with `compileall` instead of a hand-maintained file list.
- **`q-merge-gate` content scan and project policy**: besides paths, the gate inspects changed lines (DDL such as `ALTER TABLE`/`op.add_column`/Django `migrations.AddField`; `Decimal(`, `price`, `amount`, `refund`; `jwt`, `bcrypt`, `argon2`, `set_cookie`), excluding tests, fixtures and docs. A `merge_gate` section in `.q-agent.json` (`patterns`, `content_patterns`, `content_exclude`, `content_scan`, `max_loc`, `replace_defaults`) extends or replaces the vocabulary; invalid regexes or unreadable config exit 1. Reports add `path_findings`, `content_findings`, `content_scan` and `config`. New flags: `--config`, `--no-content`.
- **Evidence levels in `validate_audit --mode technical`**: every PASS is `VERIFIED` (file presence, a test/lint command inside a CI `run:` step, Docker `HEALTHCHECK`/compose healthcheck/k8s probe) or `DETECTED` (keyword in a non-comment line), with `path:line` evidence. `--require-verified` downgrades `DETECTED` passes to warnings. The summary reports both counts.
- **`q-benchmark --context`**: measures full Python sources against their AST skeletons (imports, signatures, docstrings; tokens ≈ chars/4). On this repository: 85 files, ~182k → ~23k tokens (87% smaller). Replaces the unmeasured ">70%" README claim.
- `docs/validation/discriminating-eval-design.md`: pending design for a harness eval where baseline and q-agent can actually differ.

### Fixed
- `q-merge-gate`: `auth` no longer matches `author`/`AUTHORS.md` and `token` no longer matches `tokenizer`; sales/cash/credit/refund/price paths (`sale_service.py`, `cash_sessions.py`) count as money domain. A failed `--shortstat` is an error instead of silently reporting 0 LOC.
- `validate_audit` technical mode: keywords in job names or comments (`name: test`, `# TODO rollback`, `# HEALTHCHECK`) no longer pass A03-TEST-LINT, A17-ROLLBACK, A17-BACKUP or A17-HEALTHCHECK; empty backup files no longer count; `.mypy_cache`/`.ruff_cache` are ignored.
- `q-inspect`: `undefined` and `NaN` are no longer reported as placeholders in `.py/.js/.ts/.go` sources.
- `test_cockpit_provenance` skips the renderer test when `node` is not installed instead of erroring.

### Changed
- Complexity reduced without behavior changes: `audit_technical_contracts` (CC 82 → 15, split per contract), `generate_report` (63 → split into load/classify/render/write), `q_inspect.check_file` (60 → per-format inspectors), merge gate `analyze_diff`/`load_policy` (≤13).
- README: test count no longer hard-coded at 139; "sin mocks" clarified (only PATH/environment doubles, no domain-logic mocks).

### Known gaps
- Keyword vocabularies remain heuristics: the merge gate requests human review; it does not prove a change is safe.

## [2.15.0] - 2026-11-21

### Added
- **`skills/q-researcher/` (v1.0.0)**: investigador dedicado (rol Researcher del Bot Team; hueco del comparativo PStack/Bot Team). Envuelve `references/context-retrieval.md` + búsqueda web del host + contrato de citación (fuente, localizador, frescura); entrega una Research Synthesis (hallazgos citados, contradicciones resueltas, lista de no verificado) que alimenta Paso 2a (`q-deliberate`) y Paso 2.5 (Executive Brief). Se invoca en Paso 1/2 solo ante un hecho faltante concreto; nunca en tareas autocontenidas. No escribe código ni sustituye a `context-retrieval.md` ni a `q-deliberate`.
- **Compuerta de Arquitectura Ejecutiva P02b (PR #37)**: En `SKILL.md` (Paso 2.5), `templates/EXECUTIVE_BRIEF.md` y `prompts/P02b_executive_brief.md`. En Plan A (greenfield) el orquestador genera el Executive Architecture Brief antes de abrir bitácora o tocar código: plan por olas/slices, grafo de procesos y topología (Mermaid DAG) y matriz de riesgos y modos de fallo (The 3 AM Test). Bloqueo: prohibido inicializar P03/P04 sin confirmación humana explícita del panorama macro.
- **Cableado de memoria SkillVault (doble brecha del experimento de memoria)**:
  - `skills/q-skillvault-assistant/` (v1.0.0): gateway a SkillVault modelado en `q-gbrain-assistant` — comandos `find`/`search`/`context`/`read`, `add-project`, `link-project`, `mcp config`, `doctor`; regla de aplicación (cada decisión recuperada queda reflejada en el diff, codificada como test o declarada no aplicable con motivo); formato exacto del marcador en `AGENTS.md`; registro del servidor MCP. `q-gbrain-assistant` sigue prohibiendo consultar SkillVault: GBrain es un store independiente.
  - `templates/q-agent.json` (v1.3): el slot `skillvault` es ahora solo el backend de memoria (CLI/MCP + `project_slug`, sin `path`); el directorio local de skills que escanea q-cockpit vive en `context_retrieval.skill_explorer`. `tools/q-cockpit` prefiere `skill_explorer` y conserva `providers.skillvault.enabled/path` como fallback legacy, así que los `.q-agent.json` existentes siguen funcionando.
  - `tools/q-checklist/q_checklist.py`: nueva decisión de pre-flight para habilitar el backend SkillVault; al habilitarlo configura el provider con autorización de lectura del operador y escribe el marcador en `AGENTS.md` (prefiere `skillvault link-project`, crea el proyecto con `add-project` si falta, y escribe la sección con el mismo formato si el binario no está disponible).
  - Paso 6 (Dual Verification Gate): nueva Fase A.6 en `SKILL.md` y `prompts/P06_terminal_evidence_gate.md`, y **Eje 7 (Decisiones de memoria aplicadas)** en `skills/q-adversarial-review/SKILL.md`: la compuerta consulta el vault sobre el alcance del diff y exige que cada decisión aplicable esté aplicada, testeada o declarada no aplicable.
  - `references/context-retrieval.md`: el adaptador de un provider es su skill asistente (antes los slots se describían como "no implementaciones"); nueva sección "SkillVault backend vs skills explorer" y ejemplo de activación SkillVault. `references/dual-engine.md` §7: el protocolo `vault_mem_*` se ejecuta por `q-skillvault-assistant`.
- **Mejoras al Motor ODD & Paridad con Gentle-AI v4.5.0**:
  - **Resume Test para Clasificación de Tareas:** Formalizado en `SKILL.md` (Paso 0) y `prompts/P04_odd_feature_log.md`. Una tarea es clasificada como pequeña si está entendida dentro del presupuesto de evidencia inline (≤3 llamadas / ~10k tokens), tiene riesgo acotado y pasa el Resume Test (un desarrollador podría terminarla únicamente viendo el requerimiento y el `git diff` si la sesión se corta). Tareas pequeñas corren en línea sin bitácora viva.
  - **Mandato Spec by Reference (`S#` y `## Log`):** En `templates/task-log-template.md` y `prompts/P04_odd_feature_log.md`, los requerimientos del usuario se transcriben literalmente en especificaciones numeradas `S-01`, `S-02` y en la sección final `## Log` (`L1` requerimiento original verbatim, `L2...` correcciones). Al despachar tareas a subagentes o worktrees aislados, el handoff cita la especificación por referencia (`Spec: q-tasks/<feature>.md, TASK-XX, S-01`), prohibiendo el parafraseo que degrada requerimientos.
  - **Declaración Explícita de Ruta:** Cada tarea en la bitácora declara obligatoriamente `Ruta: inline` o `Ruta: delegated (.q-worktrees/task-XX)` justificando el trigger (paralelismo con superficies disjuntas o backstop de sesión).
  - **Spec-Derived Probes & Invariantes:** En `SKILL.md` (Paso 6), `prompts/P06_terminal_evidence_gate.md` y `skills/q-adversarial-review/SKILL.md`. La compuerta de verificación formula pruebas ciegas derivadas de `S#` en aislamiento (`mktemp -d` o `.scratch/`), comprueba invariantes de estado (hashing de BD SQLite antes y después de comandos rechazados para garantizar cero mutación) y añade los probes a la suite permanente de tests de regresión.
  - **Trazabilidad de Commit SHA:** Al verificar cada tarea en P06, se sella el checklist vinculando su hash convencional atómico: `- [x] TASK-XX (Commit: <sha>)`.
  - **Actualización de Motor Dual:** En `references/dual-engine.md`, alineación de Motor A (Gentle-AI) y Motor B (Standalone) con el retiro definitivo de SDD, adopción de ODD como motor canónico único y paridad en Resume Test y Spec by Reference.
- `skills/q-design-review/`: revisión de diseño con ojos frescos (idea Goldfish adaptada de EGM de Google) en el Paso 3. Un subagente aislado audita el diseño con tres lentes (crítica de diseño, estructura, preparación para implementar) y hallazgos con R-IDs de Review Remembers. Falla con `[ABORTED - no fresh-subagent support]` si el runtime no puede crear subagentes con contexto limpio, en vez de simular la revisión.
- `skills/q-fuzz/` + `tools/q-fuzz/q_fuzz.py`: fuzz acotado con semilla (stdlib, sin dependencias) para funciones puras registradas. Primer objetivo: `parse_shortstat()` de `q-merge-gate` (extraído como función pura). Presupuesto fijo, semilla registrada, corpus persistido en `tests/fuzz/corpus/<objetivo>/`, crashes deduplicados por firma y test reproductor en ROJO por crash. Paso consultivo en Fase A; fuente de tests RED_FAIL en Paso 9.
- `tools/q-drift/q_drift.py`: reporte de deriva entre documentos checkeados (`BLUEPRINT.md`, `docs/designs/*.md`) y el árbol real; reporta archivos referenciados que no existen o están vacíos. Detector, nunca editor.
- Atribución en `ATTRIBUTION.md` (punto 10) de las ideas adaptadas de EGM, con nota explícita de lo que no se portó.
- Recetas `just fuzz`, `just fuzz-targets` y `just drift`.

## [2.14.2] - 2026-11-18

### Fixed
- `tools/q-checklist/q_checklist.py`: al habilitar SkillVault, el pre-flight resuelve y escribe la ruta absoluta del binario (`binary`) y del vault (`vault_path`) en `.q-agent.json` (desde PATH y `SKILLVAULT_HOME`), con `availability: available` y `capabilities: ["search", "read"]` cuando el binario existe; el marcador verbatim de `AGENTS.md` usa las mismas rutas, así que marcador y config apuntan al mismo binario y vault. Sin binario se conservan los valores por defecto del template. Además advierte por stderr cuando `link-project` falla y el marcador cae a verbatim con `id = slug`.

## [2.14.1] - 2026-11-08

### Added
- `skills/q-improve-loop` (v1.2.0): restores the skill referenced by `q-skill-doctor`,
  `CHANGELOG.md` and `tools/q-skill-doctor/skill_doctor.py` but missing from the
  repository. Iterative audit, semantic compression and rewrite of skills under a
  1–5 rubric (max 8 iterations), with a mandatory external verification gate
  before persisting: the loop's own score ≥ 4 is necessary but not sufficient —
  `q-skill-doctor score` must not regress against the pre-rewrite baseline and,
  for behavior-touching changes, the applicable harness2 evaluator must pass
  without `tampered`. Otherwise the state is `[BLOCKED: external-check]` and the
  draft is kept as a proposal. Removed instructions are recorded with original
  text, location and reason for later ablation testing (baseline vs pruned).
- `skills/INDEX.md` and `skill.json` register `q-improve-loop`; root `SKILL.md`
  lists it in `may_call`; `README.md` lists it in the canonical directory tree.

### Changed
- Repository version 2.14.1: minor bump 2.13.0 → 2.14.0 for the EGM features merged in PR #34 (not versioned then) plus patch bump 2.14.0 → 2.14.1 for this change. Nothing is skipped.

## [2.13.0] - 2026-11-05

### Added
- Traceable local communication records and bounded cockpit activity with emitter,
  workflow, executor, host, orchestrator, lifecycle and real-clock timestamp fields.
  Legacy identity/time and unavailable provider usage remain visibly unknown.
- A canonical communication/lifecycle crosswalk, conditional attention rules, honest
  measured/estimated/unavailable telemetry, and explicit legacy prompt compatibility.

### Changed
- Cockpit footer version comes from its serving package rather than a fixed label;
  private event payloads stay out of the new public communication projection.

## [2.12.1] - 2026-11-04

### Fixed
- Audit-item validation rejects empty-scope clean certification without inspected-source
  evidence, malformed or out-of-project citations, generated audit self-evidence,
  unfilled templates, fake section headings, and findings without evidence or EARS.
  Empty scopes may be reported honestly as `not_assessed` with severity omitted.
- The dependency-free manifest reader keeps fields with their owning item and reads
  scope patterns, categories, quoted scalars and inline comments. Empty active
  manifests no longer pass validation.
- Aggregation fails closed on missing, pending, invalid and mandatory unassessed
  items, preserves contradictory severities in reports, and refreshes diagnostic
  gaps. Reports read the framework version from `skill.json`. Root plan copies
  now require `--root-copies`; the runner reads the actual verdict header rather
  than accepting the word CONDITIONAL in a finding body.
- Default level-0 audits now include injection item A09 (six defect items).
  Secrets and injection scope patterns include non-MVC configuration, scripts and
  data-access layouts. Empty scopes still require explicit unassessed status or
  real widened-source evidence; filename patterns are not vulnerability detection.
- Plan C workflow and reference instructions both limit corrections to two passes
  per item, preserve the limit across resumes, and surface unresolved audit gaps.
- P08 requires a per-task recovery baseline and forbids destructive rollback.
  Ambiguous ownership or pre-existing user changes leave files untouched; an
  authorized task-only stash is reported only after its new commit identity and
  preservation of unrelated files are verified.

## [2.12.0] - 2026-11-03

### Added
- **Durable Ticket Store (`tools/q-tickets/`, `tests/test_q_tickets.py`):**
  SQLite WAL store implementing the minimum domain model for work that survives a
  session: `Trigger → Ticket → Mandate → Assignment`, plus `Subscriptions`,
  `Attention` and an append-only event log. Idempotent by `trigger_id` (accepting the
  same event twice yields one ticket), a stopped ticket cannot be resumed, and a
  mandate granted under a different policy version is refused instead of silently
  widened. Fan-out delivers thread context without granting authority.
- **GitHub Event Triggers (`tools/q-triggers/`, `tests/test_q_triggers.py`):**
  Deterministic gate that runs before any model — who may ask, in what scope, with
  what strength (`explicit` / `inferred` / `not_admitted`) — plus `observe` mode that
  records candidates without opening tickets. An empty allowlist refuses to run;
  message text cannot change policy; bots can only produce inferred candidates.
- **Attention Policy (`references/attention-policy.md`):**
  Silence by default. Only `actionable_result`, `blocking_decision` and `hard_stop`
  may interrupt a human, enforced in code (argparse choices plus a SQL `CHECK`
  constraint). Progress, permission for already-granted work and milestone restatement
  are explicitly not permitted. Documents the consequences: the event log becomes the
  audit trail, the human moves from operator to judge, and pull replaces push.
- **Skill Doctor (`tools/q-skill-doctor/`, `skills/q-skill-doctor/`, `tests/test_skill_doctor.py`):**
  Aggregates real transcripts (Codex, Antigravity, OpenCode, or any JSONL source) into
  a local corpus, scores them against a fixed rubric (efficiency, quality, coverage),
  and emits merge-ready proposals bound to evidence. It never writes a `SKILL.md`: a
  scorer with write access to what it scores is a self-fulfilling loop with no external
  check. Proposals are handed to `q-improve-loop`.
- **Super-agent router contract (`skills/q-superagent/`):**
  The router/worker/judge split, the one-cycle command sequence, the dispatch contract
  (hand the worker the original request, never your plan) and the interruption rule.
  The router does not investigate.

### Changed
- `justfile` gains `tickets`, `attention`, `triggers-poll`, `triggers-status`,
  `skill-doctor-ingest`, `skill-doctor-score` and `skill-doctor-report`.
- `skills/INDEX.md` and `skill.json` register `q-skill-doctor` and `q-superagent`;
  the package root exposes both through `may_call`.
- `.gitignore` ignores `.q-agent/` (local runtime state, same class as `.q-cockpit/`).

### Validation
- All 177 tests passed locally (38 new) on Python 3.12 without mocks.
- Skill Doctor exercised against a real corpus: 28 sessions scored from Codex,
  Antigravity and OpenCode; 3 proposals emitted with evidence.
- Trigger gate verified against a real repository with `poll --observe`: no tickets
  created, and a non-allowlisted sender addressing the agent is refused.

## [2.11.1] - 2026-11-01

### Added
- **Single Clean Rerun Flake Triage (P06 & `unattended-e2e`):**
  Added diagnostic triaging in the Terminal Evidence Gate (`prompts/P06_terminal_evidence_gate.md`, `references/unattended-e2e.md`, `SKILL.md`) for transient environmental errors (e.g. SQLite database lock contention, socket timeouts, port race conditions). Executes a single clean rerun without editing source code; passing runs log `FLAKY_ENVIRONMENT` with 0 correction budget spent, protecting viable tasks from premature quarantine or budget exhaustion.

### Fixed
- **ARQ-01 Anti-Mocking Boundary Clarification (`templates/CONSTITUTION.md` & `skills/q-adversarial-review`):**
  Clarified the constitutional definition of forbidden mocks versus authorized hermetic contract emulators. Strictly forbids synthetic in-code mocks (`MagicMock`, monkeypatching) that evade internal domain logic or simulate persistence without disk writes. Explicitly authorizes hermetic test doubles and contract emulators (e.g., LocalStack, WireMock, in-memory SQLite sandboxes) for external third-party services with side-effects or rate limits.

### Refactored
- **Audit Runner Cohesion & De-indirection (`tools/q-audit-runner/`):**
  Consolidated `audit_lifecycle.py` and `evidence.py` directly into `tools/q-audit-runner/`, removing the dynamic `importlib` loading hack in `run_audit.py` to strictly comply with Article ARQ-01 Minimal Indirection. Preserved full backward compatibility with clean re-export proxies in `tools/q-audit-lifecycle/` and `tools/q-audit-evidence/`.

### Validation
- All 139 tests passed locally on Python 3.12 without mocks.

## [2.11.0]

### Added
- Optional Python/SQLite workflow controller with versioned phase checkpoints,
  sequence checks, frozen test/config surfaces, commit-bound proof and review.
- Transactional per-task correction budget (default two), consumed before child
  admission and preserved across failures, duplicate requests and restarts.
- Candidate-bound local effect receipts with recorded authorization evidence,
  one-time claims, external-outcome reconciliation and append-only event history.
  This ledger is not a remote executor or external authorization boundary.
- Explicit command reconciliation plus private SQLite backup/empty-ledger restore,
  integrity/version/project checks and non-overwriting snapshot creation.

### Fixed
- Gate child execution until process identity is durably recorded. An inherited
  workload lease and Linux subreaper supervision block conflicting dispatch after
  runner SIGKILL, including detached descendants. Missing supervisor completion
  requires explicit reconciliation; foreign process environments are never read.
- Failed reverification clears prior green proof. Candidate, test or controller
  drift blocks completion, review reuse and stale effect claims.
- Preserve legacy command use; new durable workflows require Linux /proc. Strong
  containment, native conversation recovery and external approval enforcement
  remain separate integrations.

### Validation
- All 139 tests passed locally on Python 3.10.21, 3.11.16 and 3.12.14,
  including 17 new durability regressions. Independent review APPROVED with
  R-01/R-02 fixed; original SIGTERM/SIGINT and receipt failure tests preserved.
- Compilation, shell/package checks, CLI and benchmark smoke passed. Local
  results and controller fingerprint are recorded in docs/validation.

## [2.10.0] - 2026-10-22

### Added
- **Zero-Dependency OpenXML Deliverable Linter (`tools/q-inspect/q_inspect.py`):**
  Added structural inspection for `.docx` and `.xlsx` artifacts using Python standard library
  (`zipfile`, `xml.etree.ElementTree`). Validates container integrity, extracts body/cell text,
  detects spreadsheet error formulas (`#REF!`, `#N/A`, `#VALUE!`), checks data row presence,
  and flags unfilled sentinel placeholders (`TODO`, `NaN`, `undefined`, `[Insert]`).
- **Subagent Git Worktree Quarantine Protocol (`tools/q-worktree/q_worktree.py`):**
  Added `quarantine` subcommand (`python3 tools/q-worktree/q_worktree.py quarantine --task <id> --reason <reason>`)
  that atomically snapshots dirty worktree state, force-prunes the worktree directory,
  and archives the branch to `quarantine/<task_id>` when verification or review budgets are exhausted.
- **Economic Governance & Telemetry (`templates/task-log-template.md` & `SKILL.md`):**
  Extended `Terminal Evidence Gate` with optional `Telemetría (Tokens / Costo USD)` column and
  a cumulative budget section to trace token expenditure and zero-waste repair efficiency.
- **On-Demand Skill Elicitation Pattern (`templates/CONSTITUTION.md` & `SKILL.md`):**
  Constitutional rule under Article ARQ-01 outlawing injecting large (>30-50 lines) domain manuals
  into root prompts; requires modularization into on-demand skills (`skills/<domain>/SKILL.md`)
  with concise triggers to prevent context saturation and attention decay (*Lost in the Middle*).
- **CLI Sandbox Storage Hygiene:**
  Mandated workspace-local `.scratch/` (or repository `.scratch/` / `.tmp/`) path conventions
  for all ephemeral test scripts and extractions, strictly prohibiting writes to global `/tmp`.
- **Strict Primary Key & Citation Grounding Invariant:**
  Constitutional requirement in Article ARQ-01 (Clause 6) to quote explicit entity IDs / primary
  keys (`<table_name>.<pk> = <id>`, `config_id`, `ticket_id`, `clause_number`, timestamps)
  in all audits, incident analyses, and deliverables.
- **Harness² Evaluation Suites & Multi-Domain Benchmarks (`evals/harness2/`):**
  Added local runners for Chaos Engineering & crash recovery (`chaos_evaluator.py`, SIGKILL mid-transaction,
  20-thread post-crash lock bursts, torn WAL frame recovery), Concurrency, Stress/Migration, and
  Context Recovery across ephemeral sessions. Documented official JobBench and Harness² LAB
  (Harvey Labs multi-document reasoning with 100% 61/61 ALL-PASS score) reproduction in
  `docs/validation/harness2-evaluation.md`.

### Validation
- Added 10 new unit test cases covering `.docx` and `.xlsx` structural linter behavior in `tests/test_q_inspect.py` (18/18 passed).
- Added `test_worktree_quarantine` regression in `tests/test_worktree.py` (2/2 passed).
- Updated `tests/test_skill_integrity.py` validating 2.10.0 version consistency across all packages.
- All 122 repository tests passed in 7.202s on Linux (Exit 0).
- Symlinks synchronized across all 8 agent runtimes (`antigravity-cli`, `codex`, `opencode`, `pi`, `claude`, `copilot`, `gentle-ai`, `hermes`) via Universal Runtime Linker (`./install.sh`).

## [2.9.2] - 2026-10-18

### Fixed
- Connect autonomous P06 E2E failures to q-ci-fixer, regression and independent
  review, with two total correction rounds shared across P06, review and P07.
  Persist the counter before editing and stop blocked on exhausted budget.
- Document immutable acceptance tests, finite execution deadlines, evidence,
  cleanup and safe resumption. This is a host-executed instruction workflow;
  a standalone model controller and code-enforced correction limit remain pending.

### Validation
- Add an intentionally defective HTTP/SQLite appointment fixture and regression
  checking its two failures and passing control without mocks.
- Exercise hosted recovery (two failures -> one -> zero) and a deliberately
  incomplete-repair exhaustion case (two -> one -> one, BLOCKED); preserve raw
  outputs, unchanged acceptance hash and source diffs in docs/validation.
- Browser UI coverage and unattended external model CLI execution are not claimed.
- All 103 repository tests passed locally on Python 3.10.21, 3.11.16 and 3.12.14;
  compilation, package JSON, shell syntax, capabilities and benchmark smoke passed.

## [2.9.1] - 2026-10-18

### Fixed
- Generate architecture-specific constitutions and ADRs instead of imposing
  hexagonal layers and ports on every selection, including modular monoliths.
- Remove unverified executor/model defaults from the distributed configuration
  and checklist. These fields remain null until configured for the actual host.
- Generate configuration from the full shared template to prevent drift in
  audit, retrieval, authority and other defaults; preserve selected isolation.
- Document runtime setup, existing-file overwrite behavior, the common
  reproduction gate and the Python 3.10+ requirement for the checklist.

### Validation
- Add real interactive CLI regressions for all four architectures, both workspace
  isolation choices, unconfigured runtime/models and shared-template parity.
- All 102 tests passed locally on Python 3.10.21, 3.11.16 and 3.12.14 on Linux.
  Compilation, CLI help/capability checks and the local benchmark smoke check
  also passed. Remote CI is separate from these local checks.

## [2.9.0] - 2026-10-18

### Added
- Local task recovery through `q-agent task` and `q-agent resume`: durable SQLite
  state, idempotent request receipts, explicit retries and commit-bound verification.
  Interrupted work remains uncertain until inspected; machine verification does
  not bypass review, acceptance criteria or human operation authority.
- Cloudroom-inspired roadmap distinguishing delivered local capabilities from
  pending approval enforcement, isolation and optional remote runtime integration.
- Read-only cockpit panel for local task states, commit/exit evidence and staleness;
  existing Markdown acceptance and review remain separate.
- Bounded private head/tail output logs, recorded-log retention and fixed-field
  diagnostic rotation, plus free-space admission checks and `task preflight`.
- Capability probes for local primitives and explicit pre-dispatch requirements;
  external CLI presence never implies native protocol support.

### Fixed
- SIGTERM/SIGINT cancellation now cleans up the owned process group, retains the
  actual child exit code and records an uncertain outcome instead of success.
- Aligned the skill's visible heading with package metadata and version badges.
- Prevented the cockpit file viewer from exposing private task runtime files,
  including symlinks into that directory.

### Validation
- Added real SQLite failure-injection checks for receipt, PID and result writes,
  plus live-process SIGTERM/SIGINT regression tests. CI explicitly checks the task
  tool and retains its Python 3.10/3.11/3.12 matrix. macOS remains unvalidated.
- All 98 tests passed locally on Python 3.10.21, 3.11.16 and 3.12.14 on Linux.
  Real Chromium checks also verified rendering, escaped task titles and live
  evidence-staleness refresh. A historical ledger upgraded without changing its
  existing receipt fields. Remote CI and release publication remain separate.

## [2.8.0] - 2026-10-11

### Added
- **Autonomous CodeGraph Protocol Integration**:
  - **Hard Ordering Rule (Graph-Before-Filesystem)**: Enforces querying symbols, dependencies, and reference paths via CodeGraph before reading files or expanding context.
  - **Lazy-Init Mechanism**: Auto-provisions `.codegraph/` via `codegraph init -y` upon detecting an unindexed workspace during exploration.
  - **Dual Surface Exploration**: Native MCP tool `codegraph_explore` as primary interface, with upstream CLI fallback (`codegraph explore`) when MCP is not loaded.
  - **Blast Radius Impact Gates**: Pre-execution dependency analysis identifying all affected callers, dependents, and test paths before code modifications.
  - Full protocol codified across `references/dual-engine.md`, `references/context-budgeting.md`, `prompts/P01`, `prompts/P04`, `prompts/P09`, `SKILL.md`, and `skills/q-audit-readonly/SKILL.md`.
- **Universal Runtime Linker & CLI Launcher**:
  - Expanded `install.sh` to link Gentle AI at `~/.agents/skills/q-agent` across all 7 supported runtimes (Antigravity, Codex, Pi, Claude Code, OpenCode, Copilot, Gentle AI).
  - Added `bin/q-agent` system CLI launcher symlinked to `~/.local/bin/q-agent` for quick synchronization (`q-agent sync`) and status checks.

---

## [2.7.0] - 2026-10-10

### Added
- **Central Skills Catalog & Discovery Matrix (`skills/INDEX.md`)**:
  - Centralized discovery index mapping all 8 child skills and root orchestrator with execution contracts, triggers, anti-triggers, context policies (`COMPACT`, `PROGRESSIVE`, `FULL`), and dependency graphs (`requires`, `may_call`, `produces`).
- **External CLI Adapters Specification (`references/external-cli-adapters.md`)**:
  - Decoupled headless invocation patterns for Antigravity (`agy`) and Codex (`codex exec`), with explicit timeouts, error recovery, and zero-token waste contracts.
- **GBrain Interactive Prompts Template (`templates/gbrain-prompts.md`)**:
  - Extracted 10 interactive prompt workflows, query flags, and CLI reference matrix from GBrain into a standalone template.
- **Plan C Forense Protocol Workflow (`workflows/plan-c-audit.md`)**:
  - Extracted the CAB-RP 2.0 Plan C audit protocol from root `SKILL.md` into a dedicated progressive workflow document.
- **Architectural Regression Protection (`tests/test_skill_integrity.py`)**:
  - Added automated unit tests enforcing that root `SKILL.md` and all child skills strictly adhere to the ≤200-line budget limit and validating catalog presence.

### Changed
- **Skills Hardening & Context Efficiency (200-Line Standard)**:
  - Reduced overall skills ecosystem token footprint by **57%** (from 1,310 to 562 total lines across all skill definitions).
  - Every skill now enforces explicit bootstrap in lines 1–150, explicit execution contracts (`mandatory`, `conditional`, `optional`, `completion gate`), and anti-triggers ("Cuándo NO Aplica").
  - `SKILL.md` (root): Streamlined from 337 to 116 lines (-66%), placing all core hard gates (Dual Engine, Dual Verification, Merge Gate, Deploy Gate, Ops-to-ODD) in the top 116 lines.
  - `skills/q-adversarial-review`: Hardened to 79 lines with `context_policy: FULL`, strict anti-triggers, and formal Completion Gate requiring 100% of finding IDs (`R-XX`) in `[FIXED]`.
  - `skills/q-audit-readonly`: Hardened to 44 lines with explicit zero-mutation gate (`git status -s` clean).
  - `skills/q-delegate-context`: Reduced from 412 to 62 lines (-85%), eliminating token bloat from external CLI instructions.
  - `skills/q-gbrain-assistant`: Streamlined from 130 to 53 lines (-59%) as a clean gateway.
  - `skills/q-deliberate`: Standardized to 72 lines with structured 5-phase DAG workflow and anti-triggers.
  - `skills/q-ci-fixer`: Standardized to 48 lines with hard limit of ≤2 passes.
  - `skills/q-grill-me` (46 lines) and `skills/q-session-wrap` (42 lines): Standardized to unified execution contracts.
- **Tooling Integration**:
  - Integrated `tools/q-checklist/q_checklist.py` reference in Step 3 of root `SKILL.md`.

---

## [2.6.1] - 2026-10-07

### Added
- **End-to-End Support Ticket System Test & Demo (`tests/test_e2e_ticket_system.py`, `examples/support-tickets/demo.py`)**:
  - Full lifecycle validation (OPEN -> IN_PROGRESS -> RESOLVED -> CLOSED) with priority-based SLA calculation (Critical: 2h, High: 8h, Medium: 24h, Low: 72h).
  - Integrated zero-mock SQLite persistence with complete simulation of the q-agent v2.6.0 governance pipeline.

### Changed
- **Defensive API Hardening in `tools/q-worktree/q_worktree.py`**:
  - Implemented safe attribute fallback `getattr(args, "delete_branch", True)` in `cmd_merge` and safe defaults for `json`, `force`, and `target` to ensure bulletproof programmatic invocation by subagents.
- **Contract Resilience in `tools/q-merge-gate/q_merge_gate.py`**:
  - Added `total_loc_changed` as explicit alias for `total_loc` in `analyze_diff` report dictionary.
- **Strategic Structure & Flow in `README.md`**:
  - Reorganized package documentation following an outcome-first, progressive disclosure flow: Core Philosophy -> Execution Flow (Steps 0–9) -> Universal Runtime Linking -> Real-World Battle-Tested Slices -> Tooling Catalog & Quality Gates.

---

## [2.6.0] - 2026-10-07

### Added
- **Subagent Git Worktree Isolation (`tools/q-worktree/q_worktree.py`)**:
  - Zero-dependency CLI tool inspired by Super-Board (`super-board`) providing ephemeral, isolated worktrees under `.q-worktrees/task-<ID>`.
  - Enables concurrent subagents and ODD wave workers to operate on isolated branches (`wave/<task>`) without dirtying or colliding on the developer's main working tree.
  - Supports `create`, `list`, `remove`, and `merge` commands with full `--json` machine-readable output.
- **Review Remembers Protocol in Adversarial Review (`skills/q-adversarial-review/SKILL.md`)**:
  - Evolved `q:adversarial-review` with persistent finding IDs (`R-01`, `R-02`...) across iterative review passes.
  - Structured status matrix (`[FIXED]`, `[NOT_FIXED]`, `[NO_LONGER_APPLIES]`) with line-level proof on re-reviews, preventing circular debate and regression loops.
- **Deterministic Merge Policy Gate (`tools/q-merge-gate/q_merge_gate.py` & `prompts/P08_deploy_gate.md`)**:
  - Pre-flight automated blast-radius analyzer for Step 8 (Deploy Gate), inspired by Super-Board's merge policy.
  - Semantic exit codes: Exit 0 (`PROCEED`), Exit 7 (`HUMAN_APPROVAL_REQUIRED` for billing/money, auth/jwt/security, or LOC > 500), and Exit 8 (`HUMAN_ACTION_REQUIRED` for DB schemas/migrations).
- **Formal Attributions Update (`ATTRIBUTION.md`)**:
  - Documented design influence, architectural credit, and cross-pollination from **Shopify Helix** and **Super-Board (EricTechPro)**.

---

## [2.5.4] - 2026-10-04

### Added
- Enhanced q-cockpit facade with structured correlation events, snapshots, health checks, and safe session recovery.
- Lifecycle-aware audit runner with hash-addressed evidence and deterministic benchmark tooling.
- Regression coverage for recovery, observability, cache invalidation, audit lifecycle, and provenance.

### Changed
- CI and developer recipes now expose the enhanced cockpit, audit runner, benchmark, and health workflows.

---

## [2.5.3] - 2026-09-27

### Added
- **Selective & Optional Context Retrieval (`references/context-retrieval.md` & `templates/q-agent.json`)**:
  - Local-first baseline architecture; external memory providers (`gbrain`, `engram`, `skillvault`) are strictly optional and disabled by default (`enabled: false`).
  - Aggregate retrieval budget ceilings (max 3 candidate results, max 6,000 chars, ~1,500 token estimate).
  - Strict scope boundaries distinguishing public web research, general-reference libraries, and private-project memory.
- **Human-Scoped Execution Authority (`references/execution-authority.md`)**:
  - Formal operation taxonomy (`local-read`, `public-research`, `local-write`, `private-read`, `external-write`, `remote-execute`, `deploy`, `merge`).
  - Elimination of redundant onboarding loops: established project context and human decisions are reused across phases rather than replayed.
  - Prohibition of intrusive credential probing (`gh auth status` removed from general onboarding).
- **SkillVault Explorer in q-cockpit (`tools/q-cockpit/ui/index.html`)**:
  - Web UI tab with real-time search, markdown preview modal, copy-to-clipboard button, and disabled alert banner governed by `.q-agent.json`.
- **Zero-Dependency Native Python Terminal TUI (`tools/q-cockpit/q_cockpit_tui.py`)**:
  - Pure standard library Python terminal interface with 4 interactive views (Dashboard, Tasks Kanban, Git Commits & Diff, SkillVault) and `just cockpit-tui` recipe.
- **Context Retrieval & TUI Test Suites**:
  - 45 unit tests passing across skill integrity, context retrieval guardrails, scanner security, and tools execution.

---

## [2.5.2] - 2026-09-26

### Added
- **Bilingual Language Selector in q-cockpit (`tools/q-cockpit/ui/index.html`)**: Instant UI toggle `[ES | EN]` with 113 mirrored translation keys across all tabs, modals, gates, Kanban boards, and diff view without page reload; persisted in `localStorage`.
- **Conversational Language Mirroring Protocol (`SKILL.md`)**: Formalized bilingual rule directing the agent to automatically mirror the user's language (English for English prompts, Spanish for Spanish prompts) while keeping technical artifacts in English.
- **Interactive Mermaid Pan & Zoom Viewport (`tools/q-cockpit/q_cockpit.py`)**: Zero-dependency interactive viewport featuring Zoom In/Out (`+`/`-`), Real Size (`1:1`), Fit Width (`↔`), Fullscreen modal (`⛶`), Drag-to-Pan, Ctrl+Wheel zoom, and elimination of Mermaid's destructive proportional shrinking.

---

## [2.5.1] - 2026-09-26

### Added
- **Cockpit Authenticity Upgrades (`tools/q-cockpit`)**:
  - **Elimination of Fake Mock Fallback Tasks**: Elimination of fake mock fallback tasks (`q-agent-pipeline`); authentic empty list returned when repository is idle.
  - **Dynamic Pipeline Phase Pills**: Dynamic pipeline phase pills replacing static HTML mocks (`⚪ Proyecto en Reposo` indicator when idle).
  - **Authentic Idle State in Kanban Board**: Displays repository's recent Git commits (hash, author, message, relative date), working tree cleanliness, and quick action hints.
  - **Real Project Artifacts Explorer**: Dedicated drawer & tab scanning and rendering real project documents (`CONSTITUTION.md`, `README.md`, `SKILL.md`, `CHANGELOG.md`, `odd/tasks/*.md`, `audit/*.md`, `references/audit-manifest.yml`) with click-to-preview modal.
  - **Inferred Visual Diagrams in Socratic Grill**: Automatic discovery of embedded Mermaid diagrams in project Markdown files rendered live with Mermaid.js in dark theme, or structural architecture blueprint when no diagram is present.
  - **Enriched Header**: Version badge (`v2.5.1`), latest Git commit SHA, branch with status dot, and operational state indicator (`⚪ EN REPOSO (IDLE)` vs `🟢 ACTIVO`).

---

## [2.5.0] - 2026-09-26

### Added
- **Deterministic Technical Contracts Audit Gate (`scripts/audit_api_contracts.js`, `tools/q-audit-validator/validate_audit.py --mode technical`, `just audit-contracts`)**:
  - Zero-dependency deterministic audit gate evaluating technical project contracts:
    - **Disaster Recovery (A17)**: Detection of contingency runbooks, backup scripts, healthchecks (`/health`, `/healthz`, `/ping`, or Dockerfile `HEALTHCHECK`), and rollback/resilience capabilities.
    - **GitHub & CI Integrity (A03)**: Verification of `.gitignore`, CI workflows (`.github/workflows/`), triggers (`push`, `pull_request`), automated test/lint gates, and dependency automation configuration (`dependabot.yml` or Renovate).
    - **Observability & Telemetry (A14)**: Verification of structured logging libraries (`winston`, `pino`, `loguru`), APM instrumentation, and request correlation / tracing middleware (`x-request-id` / `correlation_id`).
    - **API Contracts Catalog (A06)**: Detection of OpenAPI/Swagger specifications (`openapi.yaml`, `swagger.json`) and route definitions or controller catalogs.
  - Dual implementation: zero-dependency Node.js script (`scripts/audit_api_contracts.js`) and unified Python CLI (`tools/q-audit-validator/validate_audit.py --mode technical`) with human-readable and `--json` reporting.
  - Fast-path recipe `just audit-contracts` added to `justfile` for immediate developer execution and CI verification.
- **q-cockpit v2 UI Enhancements (`tools/q-cockpit`)**:
  - **Code & Live Diff Tab**: Native live diff viewer with syntax highlighting, per-file addition/deletion stats, and contextual navigation.
  - **Terminal Evidence Details Modal**: Deep inspection modal displaying executed commands, exit codes, raw stdout/stderr logs, and timestamps.
  - **Dynamic Slice LOC Budget Counter**: Real-time ~400 LOC vertical slice budget counter with visual threshold indicators to prevent bloat and maintain atomic commit discipline.
  - **Dark Mode Custom Dialogs**: Fully styled, accessible modal dialogs with seamless dark theme integration.
- **Context-Isolated Adversarial Review Gate (`skills/q-adversarial-review`, `prompts/P06_terminal_evidence_gate.md`)**:
  - Implementation of context-isolated adversarial review gate (P06 Phase B in `SKILL.md`) inspired by Shopify Helix to eliminate confirmation bias.
  - Clean-context subagent dispatch auditing `git diff` against Constitutional Article ARQ-01 and UAC criteria before task completion.
  - Double-gate validation: Phase A (Empirical machine verification with exit code 0) + Phase B (Context-isolated binding adversarial review).
  - Formal registration of `q-adversarial-review` in `skill.json` and verification in `tests/test_skill_integrity.py`.

### Changed
- **Vertical Slices & Wave Execution Alignment**:
  - Clean separation from external framework coupling, standardizing vertical slice delivery with atomic commits (~400 LOC).
  - Constitutional Article ARQ-01 alignment across task log templates and orchestrator prompts for safe, concurrent wave execution.

### Security
- **Security Hardening & Dependency Governance in q-cockpit**:
  - Path traversal hardening in `q_cockpit.py` using canonical path resolution (`Path.resolve()`) rejecting any escape outside root directory.
  - CORS security hardening restricting cross-origin requests strictly to trusted local origins (`localhost`, `127.0.0.1`) with explicit `OPTIONS` preflight handling.
  - Automated dependency update governance configured via GitHub Dependabot (`.github/dependabot.yml`) for `github-actions` and `npm`.

---

## [2.4.0] - 2026-09-21

### Added
- **Parallel Audit Waves en Manifiesto y Orquestación (`references/audit-manifest.yml`, `SKILL.md` y `references/plans.md`)**:
  - Agrupación formal de los 17 ejes forenses en 4 Olas Temáticas Paralelas más 1 Ola Estratégica:
    - **Wave 1: Seguridad & Secretos** (`A02`, `A09`, `A10`, `A11`): Escaneo perimetral sin efectos colaterales (fugas de credenciales, inyecciones SQL/XSS, middleware auth/JWT y vectores SSRF).
    - **Wave 2: Arquitectura, Capas & Contratos** (`A01`, `A06`, `A13`, `A16`): Límites estructurales, separación Clean/Hexagonal, catálogo de endpoints REST/OpenAPI, límites de complejidad LOC y aislamiento multi-tenant.
    - **Wave 3: DevOps, Calidad & Confiabilidad** (`A03`, `A04`, `A05`, `A12`, `A14`, `A17`): Gates en pipelines CI/CD, infraestructura de tests, typos y errores 500 en hot paths, drift de dependencias, observabilidad/logs estructurados y planes de contingencia (DR).
    - **Wave 4: Frontend, Diseño & Accesibilidad** (`A07`, `A08`, `A15`): Cumplimiento de tokens del design system, accesibilidad WCAG 2.1 AA (aria/focus traps en modales) y auditoría de render/Web Vitals.
    - **Wave 5: Evolución Estratégica MAB-PC** (`E01`–`E05`): Latencia asíncrona, UX ergonomía, capacidades de dominio core, benchmark de mercado e innovaciones no contempladas.
- **Protocolo de Aislamiento de Contexto y Despacho Concurrente**:
  - Mecanismo de despacho paralelo vía subagentes especializados (`invoke_subagent`) o llamadas atómicas aisladas en lote, garantizando que cada subagente solo inspeccione sus `scope_patterns` asignados.
  - Eliminación del fenómeno *Lost in the Middle* y de la degradación por saturación de la ventana de contexto durante auditorías profundas.
- **Soporte de Waves y Prefijo `[AE]` en Herramientas de Auditoría**:
  - `tools/q-audit-validator/validate_audit.py`: Extracción de campo `wave` y soporte unificado de IDs `[AE]\d+` en el fallback parser sin dependencias.
  - `tools/q-audit-aggregator/generate_report.py`: Inclusión de atributos de wave en la ingesta del manifiesto canónico.
- **Suite de Pruebas de Integridad Ampliada (`tests/test_skill_integrity.py`)**:
  - Verificación estricta de versión `2.4.0` en `skill.json` y `SKILL.md`.
  - Validación del bloque `waves:` en `audit-manifest.yml`, existencia de los 17 ítems `A01`–`A17`, asignación válida de `wave: 1|2|3|4` y mapeo de `E01`–`E05` a `wave: 5`.

---

## [2.3.0] - 2026-09-21

### Added
- **Wave-Based Task Execution en Bitácora ODD (`templates/task-log-template.md` & `prompts/P04_odd_feature_log.md` / `P05_vertical_slice_apply.md`)**:
  - Descomposición topológica de tareas en Oleadas (Waves) para permitir ejecución concurrente/paralela de tareas independientes (Wave 1: contratos, esquemas, tests rojos; Wave 2: servicios y casos de uso; Wave 3: UI, endpoints, integración).
  - Soporte de columna `Wave` en la compuerta mecánica de `Terminal Evidence Gate`.
- **Plantilla Quirúrgica de Bugfix con Invariantes (`templates/bugfix-template.md`)**:
  - Estructura formal de 3 dimensiones para resolución de defectos en Plan F: Defecto Observado (con log real), Target EARS (`WHEN ... THE SYSTEM SHALL ...`), e Invariantes Inalterados para prevenir regresiones colaterales.
  - Vínculo formal en `references/plans.md` (Plan F Fast-Track).
- **Modos de Inclusión Condicional de Steering (`references/context-budgeting.md`)**:
  - Documentación y formalización de frontmatter YAML: `inclusion: always`, `inclusion: fileMatch` (`fileMatchPattern`) e `inclusion: manual` para poda inteligente de contexto y ahorro de tokens.
- **Visual Cockpit Wave Badges & ODD Scan (`tools/q-cockpit/ui/index.html` & `q_cockpit.py`)**:
  - Detección automática y renderizado de insignias estilizadas `🌊 Wave X` en las tarjetas Kanban del cockpit visual.
  - Escaneo automático de bitácoras vivas en carpetas `q-tasks/` y `odd/tasks/`.
- **Guardrails Declarativos en Configuración (`templates/q-agent.json` & `q_checklist.py`)**:
  - Bloque `guardrails` con listas permitidas y denegadas para escritura en filesystem (`fs_write_allowed`, `fs_write_denied`) y comandos de shell protegidos (`shell_denied`).
- **Suite de Pruebas de Integridad Ampliada (`tests/test_skill_integrity.py`)**:
  - Tests unitarios para validar la existencia y estructura de `bugfix-template.md`, el soporte de Waves en `task-log-template.md` y la sección de `guardrails`.

---

## [2.2.2] - 2026-09-19

### Added
- **GitHub Actions CI Pipeline (`.github/workflows/ci.yml`)**: Validación automática continua en GitHub (Python 3.10, 3.11, 3.12) para compilación de sintaxis (`py_compile`), suite de pruebas unitarias, verificación de esquemas (`skill.json`) y smoke tests de CLI.
- **Suite de Pruebas Automatizadas (`tests/`)**:
  - `test_skill_integrity.py`: Verificación de `skill.json`, frontmatter YAML de `SKILL.md` y `references/audit-manifest.yml`.
  - `test_tools_execution.py`: Compilación y ejecución `--help` de todas las herramientas CLI en `tools/`.
  - `test_audit_validator.py`: Carga y validación determinista de manifiestos y reporte `AUDIT_GAPS.json`.
- **Taxonomía de GitHub Issue Labels**: Aprovisionamiento directo en GitHub de los 24 labels de `references/issue-labels.md` (`type:*`, `priority:*`, `status:*`, `scope:*`).
- **Guía de Contribución y Plantillas de Comunidad**:
  - `CONTRIBUTING.md`: Guía de contribución, estándares de calidad, principios ARQ-01, Zero-Mock evidence y flujo de ramas Git.
  - `.github/ISSUE_TEMPLATE/bug_report.md`: Plantilla con label `type:fix`.
  - `.github/ISSUE_TEMPLATE/feature_request.md`: Plantilla con label `type:feature`.
  - `.github/ISSUE_TEMPLATE/audit_finding.md`: Plantilla para hallazgos y `type:nfr-gap`.
  - `.github/ISSUE_TEMPLATE/adr.md`: Plantilla para Architecture Decision Records (`type:adr`).
  - `.github/pull_request_template.md`: Plantilla de PR con checklist de calidad y evidencia Zero-Mock obligatoria.

### Fixed
- **`tools/q-checklist/q_checklist.py`**: Añadido soporte explícito de `-h` y `--help` para salir limpiamente sin bloquear interactivamente la terminal en entornos desatendidos o CI.

---

## [2.2.1] - 2026-09-19

### Fixed
- **Specification Drift en SSOT (`SKILL.md` y `references/plans.md`)**: Se cerró la brecha entre las herramientas de Atomic Dispatch y las instrucciones operativas maestras que lee el LLM.
- **Infiltración Prematura de Plan F**: Prohibición explícita de mutar archivos de `src/`, `internal/` o `cmd/` durante Plan C. Queda vetado el modo mixto (Audit + Fix) hasta certificar la auditoría.
- **Prohibición de Informes Monolíticos por LLM**: Regla estricta contra la redacción manual de `AUDIT_REPORT.md` en el chat. *"Completeness is a filesystem property, not an LLM output property."*

### Added
- **Compuerta Mecánica de Validación Obligatoria (Fase C3)**: Cableado mandatorio de `python3 tools/q-audit-validator/validate_audit.py --mode manifest --level [0|1|2]` con salida Exit Code 0 obligatoria antes de interactuar con el usuario.
- **Agregación Determinista (Fase C4)**: Invocación obligatoria de `python3 tools/q-audit-aggregator/generate_report.py` para ensamblar deterministamente `AUDIT_REPORT.md`, `PLAN_DE_MEJORA.md`, `REMEDIATION_ISSUES.md` y `PROPUESTA_EVOLUTIVA.md` con cero consumo de tokens.
- **GitHub Agent Skills**: Asignación de topics oficiales (`agent-skill`, `agent-skills`, `skills`, `mcp`, `mcp-server`, `knowledge-base`, `ai-agents`, `sdd`, `tdd-framework`, `clean-architecture`, `llmops`) para indexación nativa por GitHub y registries agénticos.

---

## [2.2.0] - 2026-09-18

### Added
- **`q-cockpit` (Visual Socratic Grill & Mission Cockpit)**:
  - Servidor HTTP/REST nativo en Python (`tools/q-cockpit/q_cockpit.py`) con cero dependencias Node.js/npm.
  - Interfaz web interactiva SPA (`tools/q-cockpit/ui/index.html`) con mazo de tarjetas visuales para elicitación socrática y render en vivo de prototipos (`visual.html`) y diagramas Mermaid.
  - Tablero Kanban en tiempo real para tareas TDD (Backlog / In Progress Red-Green / Completed).
  - Semáforos de compuertas de calidad (Gates P03, P04, P08) con disparadores de aprobación/rechazo humano.
  - Comando global `q-cockpit` en `$PATH` y subcomando `q-agent cockpit`.

---

## [2.1.0] - 2026-09-17

### Added
- **Paso 8 — Deploy Gate (`prompts/P08_deploy_gate.md`)**:
  - Compilación formal de evidencias observables en `REVIEW.md`.
  - Regla de bloqueo absoluto: el agente tiene estrictamente prohibido realizar merges a `main` o deploys a producción sin firma humana explícita.
- **Paso 9 — Ops Bridge (`prompts/P10_ops_to_odd.md`)**:
  - Inyección de telemetría de producción (Sentry/Datadog/incidentes reales) hacia bitácoras ODD.
  - Protocolo Reproduction-First con creación mandatoria de test reproductor en rojo (`RED_FAIL`) previo a cualquier modificación de código.
- **Atribución Formal**:
  - Manifiesto de atribución [`ATTRIBUTION.md`](ATTRIBUTION.md) y firma de autoría de Gabriel Magallón Sánchez / QuantumEdu.
  - Adopción de licencia Apache 2.0.

---

## [2.0.0] - 2026-09-16

### Added
- **Arquitectura Dual Engine**:
  - Motor A: Gentle-AI Integrated ODD (para entornos con `gentle-ai` CLI, CodeGraph MCP y bitácoras `odd/tasks/*.md`).
  - Motor B: q-agent Standalone ODD (para servidores, CI/CD y entornos mínimos con bitácoras `q-tasks/*.md`).
- **Constitución Suprema y Artículo ARQ-01**:
  - Vertical Slices por defecto con mínima indirección.
  - Umbral de Dominio Rico (>15 reglas complejas) para justificar capas hexagonales.
  - Persistencia pragmática con SQLite WAL (busy_timeout ≥ 5000ms).
  - Higiene de plantillas: prohibición de cadenas HTML en backend; uso estricto de vistas `.html` empaquetadas (`//go:embed`, TSX, Jinja2).
  - Ciberseguridad mandatoria: 100% SQL parametrizado y escape contextual anti-XSS.
- **Terminal Evidence Gate (P06)**:
  - Verificación empírica en terminal con registro obligatorio de comando, código de salida 0 y salida observable antes de tachar tareas a `[x]`.
- **Protocolo Atomic Dispatch para Plan C**:
  - Manifiesto atómico [`references/audit-manifest.yml`](references/audit-manifest.yml) con 17 ítems de cumplimiento (`A01`–`A17`) y 5 ítems de evolución estratégica MAB-PC (`E01`–`E05`).
  - Validador determinista `validate_audit.py` y agregador multirreporte `generate_report.py`.
- **Herramienta `q-checklist`**:
  - Matriz interactiva de decisiones pre-vuelo en terminal (`tools/q-checklist/q_checklist.py`).

---

## [1.0.0] - 2026-09-13

### Added
- Lanzamiento inicial del paquete hermético `q-agent-v01`.
- Definición de los 3 Planes fundamentales: Plan A (Greenfield), Plan B (Brownfield), Plan C (Audit).
- Skills auxiliares integradas: `q-deliberate`, `q-grill-me`, `q-ci-fixer`, `q-delegate-context`, `q-gbrain-assistant`, `q-session-wrap`.
- Aislamiento mediante Git Worktrees (`../{repo}-worktrees/`).
- Protocolo de poda de contexto mediante esqueletos AST.
