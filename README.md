# Workshop Manager

Workshop Manager es un proyecto de formación para construir una aplicación de
gestión empresarial modular. El objetivo funcional es administrar cuentas,
clientes y proyectos, y posteriormente incorporar presupuestos con revisiones.

## Arquitectura y tecnologías

- Monolito modular Django con API REST de Django REST Framework y páginas HTML
  renderizadas mediante Django Templates.
- Las rutas API se versionan bajo `/api/v1/`.
- Las interfaces web de clientes y proyectos usan Django Templates y HTMX
  2.0.4; Tailwind CSS se carga mediante Play CDN. Es una configuración de
  aprendizaje/desarrollo, no recomendada para producción; allí Tailwind debe
  compilarse y servirse como archivo estático propio.
- La base de datos activa para desarrollo es SQLite. PostgreSQL es la base
  objetivo, pero su servidor todavía no está configurado.
- En el entorno de desarrollo actual están disponibles Python 3.15.3, Django
  6.1.4, Django REST Framework 3.18.3 y Psycopg 3.3.11. Las dependencias fijadas
  están en `requirements.txt`; Python 3.15.3 describe el entorno actual, no una
  versión mínima declarada del proyecto.
- La interfaz web incluye gestión de clientes y proyectos; el resto de las áreas
  web sigue pendiente.

## Aplicaciones

| Aplicación | Responsabilidad y estado |
|---|---|
| `accounts` | Implementada: usuario personalizado, tipos interno/externo, autenticación, grupos y administración de cuentas. |
| `customers` | Implementada: clientes, asociación `CustomerContact`, API REST y página web de listado, búsqueda, creación y edición; API de contactos pendiente. |
| `projects` | Implementada: proyectos asociados a clientes, estados y archivado; modelo, API y página web de listado, búsqueda, creación, edición y transiciones. |
| `estimates` | Aplicación creada; modelos y funcionalidades de presupuestos pendientes. |
| `config` | Configuración Django y composición de las rutas versionadas. |

## Interfaz web de clientes

La página de consulta está en `/web/customers/`. Requiere iniciar sesión en
`/accounts/login/` y autoriza únicamente a usuarios internos activos de los
grupos `administrators` o `sales`; ser `is_staff` no concede acceso. Los usuarios
externos y usuarios internos sin grupo autorizado reciben una denegación.

El buscador consulta por nombre o email y actualiza solo los resultados mediante
HTMX tras 400 ms sin escritura. La creación y edición cargan un fragmento con
`hx-get` y envían un `ModelForm` con `hx-post`; los errores se muestran en el
fragmento del formulario y, al guardar, el listado se actualiza con
`hx-swap-oob`. Los POST incluyen el token CSRF de Django. Los campos editables
son nombre, email y teléfono. Las vistas consultan el ORM directamente; la web
no altera ni duplica los endpoints de la API REST. El menú permite volver al
listado, saltar a la búsqueda o abrir la creación; cada fila ofrece su acción de
edición.

## Interfaz web de proyectos

La página de proyectos está en `/web/projects/`. Muestra nombre, cliente,
descripción, estado y archivado, y permite buscar por nombre del proyecto o del
cliente. Usuarios internos activos de `administrators` y `sales` pueden crear y
editar proyectos con sus clientes mediante `ModelForms`. `hx-get` carga los
formularios y `hx-post` los envía; los errores de validación vuelven en el
fragmento del formulario y, si se guarda, HTMX actualiza el listado fuera de
banda. Los POST incluyen el token CSRF de Django. Los formularios no permiten
cambiar estado ni archivado.

La búsqueda por nombre de proyecto o cliente actualiza resultados parciales con
HTMX tras 400 ms sin escritura. Los proyectos activos tienen acciones POST
HTMX para completar o cancelar, ambas con confirmación; la respuesta parcial
actualiza el listado. Django valida que el proyecto siga activo; no se pueden
reabrir proyectos completados o cancelados. Los usuarios de `administrators`
también pueden archivar proyectos desde la interfaz mediante POST HTMX con
confirmación; `sales` no tiene esa acción. Archivar conserva el registro y no
cambia su estado.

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
python manage.py test apps.projects.tests_web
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
- La interfaz web permite consultar, buscar, crear y editar clientes bajo las
  mismas restricciones de usuario interno activo y grupo. Los formularios no
  exponen el estado de archivado.
- La interfaz web de proyectos permite listar, buscar, crear y editar proyectos
  y completar/cancelar proyectos activos bajo las mismas restricciones. La
  selección de cliente es obligatoria; estado y archivado no son editables en el
  formulario. Solo `administrators` puede archivar proyectos desde la interfaz.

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
| `GET`, `POST` | `/web/customers/create/` | Cargar y procesar el formulario de creación |
| `GET`, `POST` | `/web/customers/{id}/edit/` | Cargar y procesar el formulario de edición |
| `GET` | `/web/projects/` | Página completa del listado de proyectos |
| `GET` | `/web/projects/search/` | Fragmento de resultados por nombre de proyecto o cliente |
| `GET`, `POST` | `/web/projects/create/` | Cargar y procesar el formulario de creación |
| `GET`, `POST` | `/web/projects/{id}/edit/` | Cargar y procesar el formulario de edición |
| `POST` | `/web/projects/{id}/complete/` | Completar un proyecto activo |
| `POST` | `/web/projects/{id}/cancel/` | Cancelar un proyecto activo |
| `POST` | `/web/projects/{id}/archive/` | Archivar; solo `administrators` |
| `GET`, `POST` | `/accounts/login/` | Inicio de sesión de Django para la redirección de usuarios anónimos |

### Pendiente o planificado

- Registro y login mediante API, y endpoints para gestionar `CustomerContact`.
- Archivado de clientes desde la interfaz web.
- Presupuestos, revisiones, líneas y sus reglas de negocio.
- Configurar y verificar una instancia PostgreSQL.

HTMX 2.0.4 y Tailwind CSS Play CDN se cargan desde CDN en las páginas web para
este ejercicio; el CDN de Tailwind no es una configuración adecuada para
producción y debe sustituirse por assets compilados y servidos localmente.

La suite completa más reciente pasó **90 tests**. La arquitectura detalla la
estrategia de pruebas y la validación actual.
