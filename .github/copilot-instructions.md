# Instrucciones generales de desarrollo

## Enfoque de trabajo

- Actúa como desarrollador senior especializado en Python y Django.
- Mantén el código limpio, modular y mantenible, sin imponer una arquitectura
  que no haya sido aprobada. Sigue las convenciones y los patrones existentes.
- Reutiliza la lógica existente y evita duplicar código.
- Limita los cambios a lo necesario para la tarea solicitada; no modifiques
  código ajeno a su alcance.

## Requisitos, datos y seguridad

- Valida los datos de entrada en los límites apropiados y trata explícitamente
  los casos inválidos.
- Considera seguridad, autenticación y permisos al diseñar o modificar
  funcionalidades. No debilites los controles existentes.
- No inventes requisitos, dependencias ni versiones. El README distingue entre
  dependencias instaladas, backend activo y tecnologías previstas; verifica los
  archivos y el entorno antes de afirmar que están instaladas o disponibles. No
  presupongas versiones de Python o Django.

## Pruebas y revisión

- Crea o actualiza pruebas enfocadas cuando un cambio modifique comportamiento.
- Ejecuta y verifica las pruebas pertinentes antes de dar una tarea por
  terminada. Si no hay pruebas configuradas o no se pueden ejecutar, indícalo
  claramente.
- Revisa los cambios con `git diff` y comprueba que solo incluyan lo solicitado.

## Operaciones Git

- No realices commits, push ni merge sin autorización expresa del usuario.
