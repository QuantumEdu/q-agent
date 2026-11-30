# Verificación de recorridos de usuario en P06

En cambios de comportamiento, verifica los caminos afectados desde la misma
superficie que usa la persona o el cliente de la app, como UI, CLI o API.
Empieza con 3–5 recorridos críticos cuando una app necesita su primer mapa.
Puedes mantener el mapa junto a las pruebas del proyecto o anotarlo en la
bitácora si basta para el cambio. Reutiliza el driver y las pruebas existentes.
Enlaza cada recorrido a su S-xx/UAC y registra el comando, resultado, salida y
código de retorno observados en la fila del Terminal Evidence Gate.

| Recorrido | Arranque y datos iniciales | Acción o comando | Resultado y efectos que comprobar |
|---|---|---|---|
| S-02 / UAC-02 · Rechazar horario ocupado | App de citas aislada con una reserva en el horario | Ejecutar la prueba HTTP del horario duplicado | HTTP 409 y una sola reserva persistida para ese horario |

Si el entorno o los datos iniciales impiden recorrer el camino, registra qué
faltó y qué quedó pendiente. Las pruebas congeladas, los probes independientes,
el presupuesto de corrección y la revisión adversarial siguen aplicando.

## Comparación en sombra por replay

Para una migración o un cambio de alto impacto que ya tiene una versión
vigente, repite el mismo conjunto de entradas, en el mismo orden, contra la
base y la candidata. Usa instancias y almacenamiento separados con los mismos
datos iniciales de prueba. Aísla cualquier efecto externo como correos, cobros
o eventos. Define de antemano qué diferencias espera el S-xx/UAC y qué
comportamientos deben conservarse.

Compara respuestas y estado persistido. Registra los SHAs, el comando, los
casos conformes, las diferencias esperadas y cualquier regresión usando la
evidencia existente de P06. Si la base es nueva o no puede reproducirse,
verifica contra el criterio de aceptación y registra esa limitación.

El [ejemplo HTTP/SQLite](../examples/unattended-e2e/README.md#comparación-en-sombra)
verifica cinco solicitudes y sus efectos con dos procesos locales. El mapa
de recorridos se inspira en [pstack](https://github.com/cursor/plugins/blob/8377190/pstack/skills/create-verification-skill/SKILL.md).
El criterio de aceptación ejecutable toma la idea del
[PRD runner de Context Specs](https://github.com/capitalone/context-specs/blob/d6538c7/docs/concepts/output-contract.md).
