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

### Implementado

- Proyecto Django modular con `config` y las aplicaciones `accounts`,
  `customers`, `projects` y `estimates`.
- Modelo de autenticación `accounts.User`, basado en `AbstractUser`, con tipos
  `internal` y `external`. Las cuentas nuevas son externas por defecto; las
  cuentas existentes se clasifican como internas mediante migración.
- Restricciones para evitar que usuarios externos obtengan privilegios internos,
  y administración de cuentas limitada en Django Admin.
- Modelos `Customer` y `CustomerContact`: un cliente puede tener varios contactos
  externos, y cada usuario externo puede estar asociado a un único cliente.
- Backend de autenticación que bloquea usuarios inactivos y usuarios externos
  sin contacto asociado.
- Migraciones de `accounts` y `customers` aplicadas en la base SQLite local.

### Pendiente

- Endpoints API de signup/login y recursos de negocio. DRF está configurado bajo
  `/api/v1/`, con acceso anónimo denegado por defecto.
- Modelos y funcionalidades de proyectos y presupuestos.
- Configurar y verificar una instancia PostgreSQL; SQLite sigue siendo la base
  activa de desarrollo.

La suite actual contiene 20 tests para `accounts` y `customers`. Las
comprobaciones de Django y de consistencia de migraciones pasan en el entorno
local.
