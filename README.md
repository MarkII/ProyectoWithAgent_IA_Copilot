# Workshop Manager

Workshop Manager es un proyecto de formación para construir una aplicación de
gestión empresarial modular. El objetivo funcional es administrar cuentas,
clientes y proyectos, y posteriormente incorporar presupuestos con revisiones.

## Arquitectura y tecnologías

- Monolito modular Django con API REST de Django REST Framework y páginas HTML
  renderizadas mediante Django Templates.
- Las rutas API se versionan bajo `/api/v1/`.
- La interfaz inicial de clientes usa HTMX para búsquedas parciales y Tailwind
  CSS Play CDN para estilos. Es una configuración de aprendizaje/desarrollo, no
  recomendada para producción; allí Tailwind debe compilarse y servirse como
  archivo estático propio.
- La base de datos activa para desarrollo es SQLite. PostgreSQL es la base
  objetivo, pero su servidor todavía no está configurado.
- En el entorno de desarrollo actual están disponibles Python 3.15.3, Django
  6.1.4, Django REST Framework 3.18.3 y Psycopg 3.3.11. Las dependencias fijadas
  están en `requirements.txt`; Python 3.15.3 describe el entorno actual, no una
  versión mínima declarada del proyecto.
- La interfaz HTML/CSS/JavaScript, HTMX y Tailwind CSS está prevista para una
  fase futura; no forma parte de la implementación actual.

## Aplicaciones

| Aplicación | Responsabilidad y estado |
|---|---|
| `accounts` | Implementada: usuario personalizado, tipos interno/externo, autenticación, grupos y administración de cuentas. |
| `customers` | Implementada: clientes, asociación `CustomerContact`, API REST de clientes y página web de listado/búsqueda; API de contactos pendiente. |
| `projects` | Implementada: proyectos asociados a clientes, estados y archivado; modelo y API. |
| `estimates` | Aplicación creada; modelos y funcionalidades de presupuestos pendientes. |
| `config` | Configuración Django y composición de las rutas versionadas. |

## Interfaz web de clientes

La página de consulta está en `/web/customers/`. Requiere iniciar sesión en
`/accounts/login/` y autoriza únicamente a usuarios internos activos de los
grupos `administrators` o `sales`; ser `is_staff` no concede acceso. Los usuarios
externos y usuarios internos sin grupo autorizado reciben una denegación.

El buscador consulta por nombre o email y actualiza solo los resultados mediante
HTMX. La plantilla usa el ORM directamente; no altera ni duplica los endpoints
de la API REST.

## Preparar el entorno

Se necesita Python disponible en PATH. Crea y activa un entorno virtual desde la
raíz del repositorio:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py migrate
```

En macOS o Linux, activa el entorno con:

```sh
source .venv/bin/activate
```

La configuración se lee de variables de entorno. Django no carga archivos
`.env` por sí solo.

| Variable | Comportamiento configurado |
|---|---|
| `DJANGO_DEBUG` | Por defecto `true`. |
| `DJANGO_SECRET_KEY` | Obligatoria cuando `DJANGO_DEBUG` es falso. En modo debug, si falta, Django genera una clave temporal para ese proceso. |
| `DJANGO_ALLOWED_HOSTS` | Por defecto `localhost,127.0.0.1`. |
| `DJANGO_DB_ENGINE` | Por defecto `django.db.backends.sqlite3`. |
| `DJANGO_DB_NAME` | Por defecto `db.sqlite3` en la raíz del proyecto. |
| `DJANGO_DB_USER`, `DJANGO_DB_PASSWORD`, `DJANGO_DB_HOST`, `DJANGO_DB_PORT` | Parámetros de conexión; por defecto están vacíos. |

Configura las variables necesarias en el entorno del sistema antes de ejecutar
Django. No guardes secretos en el repositorio.

## Ejecutar y comprobar

Desde la raíz del repositorio y con el entorno virtual activo:

```sh
python manage.py check
python manage.py runserver
```

Para ejecutar todas las pruebas o las de las aplicaciones principales:

```sh
python manage.py test
python manage.py test apps.accounts apps.customers apps.projects
python manage.py test apps.customers.tests_web
```

Otras comprobaciones disponibles:

```sh
python manage.py check --database default
python manage.py makemigrations --check --dry-run
python manage.py showmigrations accounts customers projects
```

Las migraciones de `accounts`, `customers` y `projects` están aplicadas en la
base de desarrollo SQLite. En un entorno nuevo, `python manage.py migrate` crea
el esquema local a partir de las migraciones del proyecto.

## Estado funcional

### Implementado

- `accounts.User` deriva de `AbstractUser` y distingue usuarios `internal` y
  `external`. Los usuarios externos no reciben privilegios internos; su
  autenticación requiere un contacto asociado y las cuentas inactivas no
  autentican.
- `Customer` contiene nombre obligatorio, email y teléfono opcionales, y estado
  de archivado. Email y teléfono no son únicos.
- `CustomerContact` relaciona un cliente con un usuario externo: un cliente puede
  tener varios contactos y cada usuario se vincula como máximo a un contacto.
- `Project` tiene nombre obligatorio, descripción opcional, cliente obligatorio,
  estado y archivado independientes. El cliente está protegido contra borrado
  cuando tiene proyectos asociados.
- Las API requieren un usuario interno activo de `administrators` o `sales`.
  `is_staff` por sí solo no concede acceso; los usuarios externos no acceden.
  El grupo `sales` tiene alcance a los recursos de toda la empresa. Solo
  `administrators` puede archivar. `PUT` y `DELETE` no están habilitados.
- La interfaz web permite consultar y buscar clientes bajo las mismas
  restricciones de usuario interno activo y grupo.

Endpoints implementados:

| Método | Endpoint | Operación |
|---|---|---|
| `GET`, `POST` | `/api/v1/customers/` | Listar y crear clientes |
| `GET`, `PATCH` | `/api/v1/customers/{id}/` | Consultar y modificar parcialmente |
| `POST` | `/api/v1/customers/{id}/archive/` | Archivar; solo `administrators` |
| `GET`, `POST` | `/api/v1/projects/` | Listar y crear proyectos |
| `GET`, `PATCH` | `/api/v1/projects/{id}/` | Consultar y modificar parcialmente |
| `POST` | `/api/v1/projects/{id}/complete/` | Completar un proyecto activo |
| `POST` | `/api/v1/projects/{id}/cancel/` | Cancelar un proyecto activo |
| `POST` | `/api/v1/projects/{id}/archive/` | Archivar; solo `administrators` |

Los cambios de estado solo se realizan con `complete` o `cancel`; no se pueden
reabrir proyectos completados o cancelados. `PATCH` no permite modificar
directamente el estado ni el archivado. El archivado no elimina registros ni
cambia el estado del proyecto.

Rutas de interfaz web implementadas:

| Método | Endpoint | Operación |
|---|---|---|
| `GET` | `/web/customers/` | Página completa del listado |
| `GET` | `/web/customers/search/` | Fragmento HTML de resultados por nombre o email |
| `GET`, `POST` | `/accounts/login/` | Inicio de sesión de Django para la redirección de usuarios anónimos |

### Pendiente o planificado

- Registro y login mediante API, y endpoints para gestionar `CustomerContact`.
- Creación, edición y archivado de clientes desde la interfaz web.
- Presupuestos, revisiones, líneas y sus reglas de negocio.
- Configurar y verificar una instancia PostgreSQL.

Tailwind Play CDN y HTMX se cargan desde CDN para este ejercicio; esa entrega
externa no es una configuración adecuada para producción.

La suite completa más reciente pasó **61 tests**. La arquitectura detalla la
estrategia de pruebas y la validación actual.
