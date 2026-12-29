# Workshop Manager

Workshop Manager es un proyecto de formación para construir una API de gestión
empresarial con Django.

## Objetivo

Implementar de forma incremental un monolito modular API-First para administrar
cuentas, clientes, proyectos y presupuestos.

## Funcionalidades previstas

- Cuentas y permisos de usuario.
- Gestión y archivado de clientes.
- Proyectos con estados controlados.
- Presupuestos con revisiones y líneas.

## Tecnologías previstas

- **Instaladas en `.venv`:** Python 3.15.3, Django 6.1.4, Django REST
  Framework 3.18.3 y Psycopg 3.3.11.
- **Base de datos activa para desarrollo:** SQLite.
- **Base de datos objetivo:** PostgreSQL. El servidor aún no está configurado.
- **Interfaz prevista para fases posteriores:** HTML, CSS, JavaScript, HTMX y
  Tailwind CSS.

## Estado actual

Existe el esqueleto del proyecto Django con `config` y las aplicaciones
`accounts`, `customers`, `projects` y `estimates`. El modelo personalizado
`accounts.User` está configurado y su migración inicial se aplicó en SQLite.
DRF está configurado bajo `/api/v1/`, pero todavía no hay endpoints funcionales
ni modelos de negocio para clientes, proyectos o presupuestos.

Las funcionalidades de gestión descritas arriba siguen siendo alcance previsto,
no funcionalidades implementadas.
