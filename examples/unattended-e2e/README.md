# Hosted repair drill — intentionally broken

This fixture has two known application defects: blank patients and duplicate
appointment slots are accepted. Never deploy it. Python 3.10+, no dependencies.

Copy this directory to a disposable workspace and follow
[Hosted unattended E2E repair](../../references/unattended-e2e.md).
`python3 -m unittest -v test_clinic` initially executes three real HTTP tests,
with two failures. The main q-agent regression suite asserts that these failures
remain reproducible. Fix only the disposable copy, preserving acceptance tests.
The drill does not include browser UI coverage or a scripted repair/model backend.

## Comparación en sombra

Desde la raíz del repositorio, ejecuta:

```bash
python3 examples/unattended-e2e/shadow_replay.py
```

El replay ejecuta cinco solicitudes HTTP iguales contra dos instancias locales
con bases SQLite independientes. Compara status, cuerpo y filas guardadas. La
base mantiene los dos defectos del ejercicio de reparación. La candidata
`--fixed-demo` rechaza nombres vacíos y horarios duplicados. Los dos caminos
válidos y el rechazo de un horario vacío se preservan. El comando devuelve 0
cuando la candidata cumple los cinco criterios y registra los resultados de
ambas versiones.
