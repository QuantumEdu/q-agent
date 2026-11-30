---
id: P6_TERMINAL_EVIDENCE_GATE
titulo: "Compuerta de Evidencia en Terminal — Verificación Empírica y Anti-Mocking"
cuando_usar: "Inmediatamente después de implementar el código de una tarea (P05) y antes de marcarla como completada."
prerequisitos: "Código del slice escrito en disco; bitácora viva abierta."
entregables: "Registro de ejecución en la tabla Terminal Evidence Gate + Checkbox marcado legítimamente [x]."
posicion_en_pipeline: "Paso 6 — Verificación Empírica Obligatoria"
proyecto: "{{PROYECTO_NOMBRE}}"
fecha: "{{YYYY-MM-DD}}"
---

# P6 — Terminal Evidence Gate (Compuerta de Evidencia en Terminal)

> **Regla de Oro Constitucional:**
> Queda estrictamente prohibido marcar una tarea como completada (`[x]`) si el agente no ejecutó un comando en la terminal del host y observó directamente la evidencia empírica de su correcto funcionamiento.

---

## 1. El Problema de las Falsas Completitudes (Anti-Mocking)

En el desarrollo asistido por IA, el fallo más común es dar por terminado un cambio asumiendo mentalmente que el código funciona, o peor aún, dejando mocks estáticos o datos en memoria para simular que la tarea pasó.

**Criterio de Tolerancia Cero:**
- Ningún checkbox se marca por "suposición".
- Ningún endpoint se da por bueno sin haber recibido una respuesta HTTP válida o haber ejecutado su test de integración correspondiente.
- Toda simulación no autorizada se clasifica como una falta crítica (`❌ Gap P0`). Quedan prohibidos mocks sintéticos que falseen lógica de dominio o persistencia interna; se autorizan emuladores herméticos de contrato (WireMock, LocalStack, sandbox SQLite) para aislar servicios externos con efectos colaterales.

---

## 2. Protocolo de Verificación Dual (Máquina + Adversarial)

Para cada tarea atómica construida en P05, la compuerta se divide en dos fases obligatorias y secuenciales:

### 2.1 Fase A: Verificación Empírica de Máquina
Ejecutar en terminal al menos dos de las siguientes comprobaciones:

#### A.1 Compilación e Integridad de Tipos
Ejecutar el compilador o checker de tipos del stack:
- En Go: `go vet ./...` y `go build ./...`
- En TypeScript: `npx tsc --noEmit`
- En Python: `python -m py_compile <archivos>` o `mypy`
*Condición de paso:* Código de salida `0` y cero errores de sintaxis.

#### A.2 Tests Automatizados
Ejecutar la suite de tests que cubre el slice vertical o módulo modificado:
- En Go: `go test -v -race ./features/<nombre-slice>/...`
- En Python: `pytest tests/<modulo>/`
- En Node: `npm test`
*Condición de paso:* Todos los tests en verde (`PASS`), sin panics ni fallos de aserción.

#### A.3 Humo y Superficie HTTP
Si la tarea incluye un endpoint o fragmento de vista (HTMX/HTML):
- Comprobar mediante un test de integración HTTP o invocación directa que el handler devuelve el código HTTP esperado (`200 OK` o `303 Redirect`).
- Verificar que los headers de respuesta sean correctos (`Content-Type: text/html; charset=utf-8`).
- Verificar que el fragmento HTML contenga los elementos de interfaz requeridos por el `UAC`.

Si cambia el comportamiento que usa una persona o cliente de la app, ejecuta los
[recorridos afectados](../references/user-journey-verification.md) y registra el
comando y el resultado para su S-xx/UAC. Reutiliza las pruebas que ya ejercitan
ese recorrido. En cambios de alto impacto, la misma guía permite comparar base y
candidata en aislamiento.

#### A.4 Manifiesto de Entregables, Grounding Empírico e Higiene de Sandbox
Si la tarea especifica múltiples artefactos o reportes:
- Ejecutar el linter estructural oficial para verificar que existan, no pesen 0 bytes y no contengan placeholders vacíos (`TODO`, `NaN`, tablas sin datos, incluyendo documentos OpenXML `.docx` íntegros zero-dep):
  ```bash
  python3 tools/q-inspect/q_inspect.py <archivo_1> <archivo_2> ...
  ```
- Prohibido dar por buena la compuerta si algún archivo fue únicamente referenciado en texto sin materializarse en disco.
- **Higiene de Sandbox CLI:** Todo script o binario temporal de prueba o inspección debe crearse en `.scratch/` local del proyecto y ser limpiado al terminar, nunca en `/tmp`.
- **Citación Estricta de Claves Primarias:** Verificar que afirmaciones de compatibilidad, incidentes o configuración tengan respaldo observable citando el ID formal (`config_id`, `ticket_id`, `clause_number`, `cve_id`, timestamps) extraído de bases de datos o logs reales, nunca en suposiciones del modelo.

#### A.5 Spec-Derived Probes e Invariantes de Estado
Los tests escritos por el implementador no son evidencia suficiente de corrección por sí solos (un test propio puede perpetuar un sesgo o bug).
- **Probes Independientes:** Formular pruebas adicionales directamente a partir de las especificaciones (`S#`): casos frontera (valores límite, arrays vacíos, strings nulos o malformados) y respuestas de error con códigos de salida exactos.
- **Invariantes de Estado (State Hashing):** Ante comandos rechazados o inputs inválidos, verificar que los datos persistidos se mantengan byte a byte idénticos (calcular hash SHA-256 de la base de datos SQLite antes y después de la ejecución rechazada).
- **Aporte de Tests Duraderos:** Ejecutar los probes en un entorno o copia aislada (`mktemp -d` o `.scratch/`) y transferirlos como tests de regresión permanentes a la suite del proyecto.

#### A.6 Decisiones de Memoria Aplicables (consultar ≠ aplicar)
Si el proyecto tiene un backend de memoria habilitado (SkillVault, GBrain, Engram), la compuerta consulta el vault sobre el alcance del diff (`skillvault context` / `skillvault find` vía `skills/q-skillvault-assistant`, o la skill asistente correspondiente) y verifica que cada decisión aplicable quede **reflejada en el diff**, **codificada como test de regresión** o **declarada no aplicable con motivo** en la bitácora. Ejemplos de codificación: una decisión de UUID en vez de `SERIAL` → test que rechaza `SERIAL`; un timeout de 20 s → test que aserta el valor. Una decisión consultada e ignorada en silencio bloquea el cierre, igual que un test en rojo.

---

### 2.2 Fase B: Compuerta de Revisión Adversarial Aislada (`skills/q-adversarial-review`)

Una vez que la máquina confirma verde (`exit code 0`), se activa la revisión de arquitectura y diseño:

1. **Aislamiento de Contexto:** Despachar un subagente independiente (`invoke_subagent`) invocando `skills/q-adversarial-review`.
2. **Auditoría del Diff:** El revisor evalúa el `git diff` contra el **Artículo ARQ-01** (mínima indirección, higiene de plantillas `.html`, 100% queries parametrizadas y cero mocks simulados) y aplica el **Eje 7 (Decisiones de memoria aplicadas)** cuando el proyecto tiene un backend de memoria habilitado.
3. **Condición de Paso:** Veredicto explícito `APPROVED`.
   - Si emite `REJECTED`: Corregir y repetir ambas fases solo si queda presupuesto. En modo autónomo cada ronda consume el contador compartido; sin presupuesto, declarar BLOCKED.

---

## 3. Registro Obligatorio en la Bitácora y Cierre de Slice (Work-Unit Commit)

Aplicar el [contrato de comunicación](../references/communication-contract.md):
la bitácora activa conserva el estado; los informes enlazan evidencia. Registrar
comandos, tests, salida, exit/status y tiempo cuando se observaron. No atribuir
ejecución a una skill cargada ni usar narración como prueba de herramienta nativa.
Cada métrica lleva status/value/source/basis: `measured` exige fuente real;
`estimated` exige fuente y supuestos explícitos; `unavailable` usa valor `null`.
Tokens/costo son opcionales sin instrumentación, incluso en nivel enterprise;
su ausencia no bloquea la evidencia funcional ni significa ejecución gratuita.

Una vez aprobadas AMBAS fases (Máquina + Adversarial):

1. **Sellar el Slice con un Work-Unit Commit Convencional:**
   Empaquetar en un commit atómico el código del slice vertical, sus pruebas automatizadas y documentación:
   ```bash
   git add <archivos-del-slice>
   git commit -m "feat(slice): descripción del comportamiento vertical probado"
   ```
2. **Abrir la bitácora activa** (`q-tasks/{{FEATURE_NAME}}.md` o `odd/tasks/{{FEATURE_NAME}}.md`).
3. **Registrar la fila en la tabla `Terminal Evidence Gate`:**
   ```markdown
   | TASK-01 | go test ./features/reuniones -v | 0 | PASS: TestCreateReunion (0.02s) | [VERIFICADO + ADVERSARIAL APPROVED + Commit: a1b2c3d] |
   ```
4. **Marcar el checkbox:**
   Cambiar `- [ ] **TASK-01` por `- [x] **TASK-01 (Commit: a1b2c3d)`.

---

## 4. Gestión de Errores y Bloqueos

- Si el comando de terminal falla (código de salida != 0):
  1. Analizar el stack trace o mensaje de error real devuelto por la terminal.
  2. **Triaje de Flake vs. Defecto Determinista:** Si el fallo presenta síntomas ambientales o intermitentes (`database is locked`, contención de recursos, socket timeout transitorio), ejecutar exactamente **una re-ejecución limpia sin mutar código**. Si pasa en el segundo intento, registrar la advertencia como `FLAKY_ENVIRONMENT` sin descontar presupuesto de corrección.
  3. Si el fallo es determinista o se repite de forma idéntica en el re-intento: recién entonces clasificar como defecto de producto, incrementar el contador durable de corrección y proceder a corregir el código en disco (o invocar `skills/q-ci-fixer`).
  4. En modo autónomo seguir [Hosted unattended E2E repair](../references/unattended-e2e.md): máximo dos rondas totales de corrección por tarea, compartidas con revisión y P07. Ejecutar el mismo E2E tras cada corrección; agotar el presupuesto implica BLOCKED. En otros modos acordar cualquier corrección adicional antes de continuar.
  5. Jamás marcar la tarea ni reportar éxito si persiste algún fallo.
