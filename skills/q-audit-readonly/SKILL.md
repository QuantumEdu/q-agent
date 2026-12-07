---
name: q:audit-readonly
description: "Trigger: /q-audit-readonly, /audit-readonly, auditar sin tocar, auditar repo read-only, inspeccion no mutante, audit integridad, revisar contratos ODD. Ejecuta auditorías técnicas exhaustivas de arquitectura (ARQ-01), bitácoras ODD, UAC, integridad de frontend y superficie de APIs sin modificar el repositorio auditado."
license: Apache-2.0
metadata:
  author: QuantumEdu
  version: "2.1.0"
  date: "2026-10-10"
  context_policy: "PROGRESSIVE"
  requires: ["CONSTITUTION.md"]
  produces: ["Read-Only Audit Report"]
---

# q:audit-readonly v2.1 — Inspección No Mutante ODD & ARQ-01

## 1. Quick Bootstrap & Triggers
- **Propósito**: Ejecutar auditorías técnicas profundas sobre código brownfield o recién implementado sin escribir en el repositorio auditado, evaluando cumplimiento de **Artículo ARQ-01**, bitácoras ODD, criterios UAC, seguridad e higiene.
- **Cuándo Aplica**:
  - Context grounding en repos desconocidos sin alterar Git.
  - Inspección de tareas, contratos o UI cuando el usuario pide "solo lectura" o "sin modificar archivos".
  - Verificación de que tareas marcadas con `[x]` en bitácoras vivas tengan evidencia terminal real.
  - Revisión pre-merge / PR review agentivo.
- **Cuándo NO Aplica (Anti-Triggers)**:
  - ⛔ **PROHIBIDO modificar código o aplicar fixes**: Cero uso de `replace_file_content`, `write_to_file`, `git checkout .`, `sed` o scripts mutantes.
  - No usar para resolver fallos de CI (usar `skills/q-ci-fixer`).
  - No usar para implementar features o parches en caliente (usar `q-agent` Plan B o Plan F).
- **Política de Contexto**: `PROGRESSIVE`. Iniciar con análisis estructural; profundizar en archivos específicos bajo demanda.

## 2. Invariantes Operativos No Negociables
1. **Protección del origen**: Montar o exponer el repositorio auditado en modo de solo lectura para el coordinador, sus workers y sus herramientas. Si el entorno no permite imponerlo, limitarse a inspección estática no mutante y declarar que el bloqueo de escrituras no está verificado. No crear ramas, informes, índices, cachés ni archivos temporales en el origen.
2. **CodeGraph primero, sin inicialización**: Usar un índice existente solo si la consulta no requiere escrituras en el origen. Si no existe, está desactualizado o el proveedor no puede consultarlo sin escribir, hacer una búsqueda textual acotada e indicar la limitación.
3. **Tolerancia Cero a Mocks (Anti-Mocking)**: Ninguna tarea finalizada puede depender de datos simulados o stubs no autorizados (clasificado como `❌ Gap P0`).
4. **Citación Explícita de Claves Primarias**: Toda evidencia extraída de tablas de base de datos o incidencias debe citar obligatoriamente la clave primaria formal (`<tabla>.<pk> = <id>`) además de los campos semánticos.
5. **Anclaje de Taxonomías y Estándares**: En reportes de ciberseguridad, riesgos o auditoría, fijar explícitamente la taxonomía canónica y su versión (ej. MITRE ATT&CK v14, OWASP Top 10:2025), prohibiendo categorizaciones ambiguas. Nunca concluir "es seguro"; declarar alcance verificado y áreas inalcanzables.
6. **Jerarquía Estricta de Verdad**: Los registros empíricos en base de datos y logs locales tienen prioridad absoluta; nunca sobreescribir ni contradecir hallazgos empíricos basándose en memoria o heurísticas del modelo.
7. **Pruebas aisladas**: Ejecutar pruebas o levantar la aplicación solo en una copia descartable fuera del origen, con datos sintéticos y dependencias reales. No reutilizar bases, credenciales ni servicios del origen; mantener cachés, archivos temporales y salidas en ese entorno aislado. Si no se puede verificar el aislamiento, omitir la ejecución e indicar qué quedó pendiente. Los datos sintéticos de prueba no sustituyen evidencia sobre los datos reales.
8. **Validación Estructural de Entregables**: Los artefactos requeridos (incluyendo documentos `.docx` y archivos empaquetados) deben verificarse con `python3 tools/q-inspect/q_inspect.py` para asegurar integridad estructural y ausencia de placeholders.

## 3. Contrato de Ejecución Paso a Paso
- [ ] **M1 (Topología y ARQ-01)**: Registrar estado inicial (`git --no-optional-locks status -s`). Evaluar Vertical Slices, persistencia SQLite WAL y ausencia de HTML en backend.
- [ ] **M2 (Bitácora ODD & UAC)**: Validar que cada tarea completada `[x]` tenga evidencia de exit code 0 en `Terminal Evidence Gate`.
- [ ] **M3 (Seguridad, APIs & Drift de Producto)**: Comprobar 100% SQL parametrizado, escape contextual anti-XSS, ausencia de errores 500 no controlados y reportar hallazgos OWASP Top 10:2025 solo con ruta explotable (`archivo:línea` + vector externo). Validar drift de producto/legal/descubribilidad y escape hatches según `references/product-readiness.md`.
- [ ] **M4 (Emisión de Reporte)**: Generar reporte estructurado: Veredicto, Matriz ARQ-01, Gaps P0/P1 y Plan de Remediación.

## 4. Completion Gate
Antes de declarar concluida la auditoría:
- [ ] Comparar `git --no-optional-locks status -s` antes y después. Un estado idéntico solo confirma que la salida Git coincide; no prueba que los bytes de archivos ignorados, no rastreados o ya modificados sigan iguales. Registrar por separado si el bloqueo de escrituras se verificó y qué pruebas no se ejecutaron. Emitir el informe en chat por defecto; escribirlo fuera del origen solo con autorización.
- [ ] Reporte emitido con veredicto claro: `[APTO PARA RELEASE]`, `[NO APTO]` o `[GAPS PENDIENTES]`.
- [ ] Registrar por separado **evidencia confirmada** (hallazgos corroborados) y **cobertura** (requisitos evaluados y pendientes). Solicitar verificación independiente de P0/P1 cuando el alcance lo requiera; si no se realizó, no declarar esos hallazgos corroborados de forma independiente.
- [ ] Marcar `[COMPLETE]` solo si se verificaron los requisitos y garantías solicitados. Usar `[BLOCKED - reason]` si se detecta una mutación o no se puede demostrar un requisito obligatorio.
