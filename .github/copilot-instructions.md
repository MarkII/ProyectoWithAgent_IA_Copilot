# Instrucciones para GitHub Copilot

## Antes de cambiar

- Antes de cambios importantes, lee `README.md` y `docs/architecture.md`; comprueba también el código relacionado y el estado de Git.
- Conserva los cambios locales. No los elimines, sobrescribas ni ocultes.
- Limita cada cambio a lo solicitado y sigue los patrones existentes.

## Arquitectura y reglas de negocio

- Respeta el monolito modular Django y la responsabilidad de cada aplicación. Integra las rutas API bajo `/api/v1/`.
- No inventes campos, reglas de negocio, permisos, dependencias ni funcionalidades. Si falta una decisión necesaria, explica la duda y solicita aprobación antes de implementarla.
- Prioriza la seguridad: valida en el servidor, no confíes en datos del cliente para permisos o estados, y no debilites la autenticación ni la autorización existentes.
- Aplica permisos tanto a las acciones como a los querysets. Evita accesos no autorizados entre clientes; conserva el alcance empresarial y las excepciones aprobadas.
- Mantén las transiciones de estado y las restricciones de archivado. No expongas cambios de estado o archivado fuera de sus operaciones autorizadas.
- Evita consultas N+1 con las relaciones adecuadas y justifica cualquier dependencia nueva.

## Pruebas y operaciones

- Añade o actualiza pruebas automatizadas enfocadas a cada cambio de comportamiento y ejecuta las comprobaciones pertinentes.
- Genera migraciones cuando los cambios de modelos lo requieran; no ejecutes `migrate` sin autorización expresa.
- No hagas commits ni push sin autorización expresa.
