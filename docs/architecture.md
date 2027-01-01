# Workshop Manager API — arquitectura de referencia

Este documento consolida las decisiones aprobadas para el MVP y contrasta el
estado implementado con las funcionalidades futuras. Es la referencia técnica
del proyecto; las secciones de roadmap y presupuestos distinguen explícitamente
lo planificado de lo que ya existe en código.

## 1. Estado del proyecto

El entorno de desarrollo actual dispone de Python 3.15.3, Django 6.1.4, Django
REST Framework 3.18.3 y Psycopg 3.3.11; las dependencias fijadas están en
`requirements.txt`. SQLite es el backend activo para desarrollo; el servidor
PostgreSQL aún no está configurado.

El proyecto Django y las cuatro aplicaciones están creados. `accounts.User`
está configurado. La implementación actual distingue usuarios internos y
externos; `customers` contiene los modelos `Customer` y `CustomerContact`.
Las migraciones de `accounts`, `customers` y `projects` están aplicadas en la
base de desarrollo SQLite. Las API REST de clientes y proyectos están
implementadas bajo `/api/v1/`. Estimates, los endpoints de contactos y el
registro/login por API siguen pendientes. La página web de consulta y búsqueda
de clientes está implementada con Django Templates y HTMX; incluye consulta,
búsqueda, creación y edición. La interfaz web de proyectos ofrece listado,
búsqueda, creación, edición, las transiciones de estado aprobadas y el archivado
restringido a administradores. PostgreSQL todavía no está configurado.

La suite completa más reciente pasó **90 tests**. La auditoría técnica y de
seguridad más reciente no encontró hallazgos críticos, altos ni medios.

## 2. Decisiones aprobadas

### Arquitectura

- Aplicación web como monolito modular Django, con Django REST Framework (DRF)
  como interfaz API-First.
- Las páginas HTML se renderizan con Django Templates. La interfaz inicial usa
  HTMX para intercambiar fragmentos HTML y Tailwind CSS Play CDN para estilos
  durante el aprendizaje; no es una configuración de producción.
- Recursos de API bajo `/api/v1/`.
- Aplicaciones iniciales: `accounts`, `customers`, `projects` y `estimates`.
- Una empresa por instalación; no implementar multitenencia en el MVP.
- Crear un modelo propio `User` basado en `AbstractUser` y configurarlo antes
  de la primera migración.
- Mantener un único modelo de autenticación con tipos `internal` y `external`;
  el modelo rechaza cambios de tipo después de crear la cuenta. Las futuras
  interfaces deben asignarlo en el servidor y no exponerlo como campo editable.
- Las cuentas internas se crean mediante procesos internos y reciben sus
  permisos por grupos. `is_staff` y `is_superuser` no representan el tipo.
- Los usuarios externos se asocian a un cliente mediante `CustomerContact`.
  Un cliente puede tener varios contactos; cada usuario externo se asocia a un
  solo cliente.
- El tipo predeterminado para una cuenta nueva es `external` (mínimo privilegio).
  Las cuentas que existían antes de introducir el campo se clasifican como
  `internal` en la migración.
- Los usuarios externos no pueden tener privilegios de staff/superusuario,
  permisos directos ni pertenecer a grupos. El modelo y las señales protegen
  estas reglas.
- `Employee` es una entidad diferente de `User`; no forma parte del MVP.
- Autenticación obligatoria y autorización mediante grupos `administrators` y
  `sales`.
- Filtrar los querysets según los permisos del usuario.
- Priorizar archivado/desactivación en lugar de borrar información comercial.
- El backend `CustomerLinkedModelBackend` conserva el comportamiento de
  `ModelBackend`, bloquea usuarios inactivos y exige `CustomerContact` para
  autenticar usuarios externos.
- DRF está configurado con `SessionAuthentication`; no hay endpoints de signup
  o login por API en esta fase.
- Usar `BigAutoField` inicialmente. Los identificadores no sustituyen controles
  de autorización.
- Tests con Django `TestCase` y DRF `APITestCase`.

### Clientes

- `Customer` tiene `name` obligatorio (`CharField`, máximo 255 caracteres),
  `email` opcional (`EmailField`), `phone` opcional (`CharField`, máximo 50) y
  `is_archived` falso por defecto.
- Email y teléfono no tienen restricción de unicidad.
- `CustomerContact` contiene una FK obligatoria a `Customer` y una relación
  `OneToOneField` obligatoria a `User`; ambas usan `on_delete=PROTECT`.
- Un contacto solo puede relacionarse con un usuario `external`; las credenciales
  permanecen en `User`; la validación del modelo rechaza usuarios internos. Un
  cliente puede tener varios contactos y la relación uno a uno impide asociar un
  usuario a más de un contacto.
- Archivar conserva el registro; no se borra destructivamente el cliente.

### Proyectos

- `Project.name` es obligatorio (máximo 200 caracteres) y `description` es
  opcional.
- Cada proyecto tiene una FK obligatoria a `Customer`, protegida con
  `on_delete=PROTECT`. Un cliente puede tener varios proyectos; cada proyecto
  pertenece a un único cliente.
- `status` admite `active`, `completed` y `cancelled`, con `active` por defecto;
  `is_archived` es falso por defecto y es independiente del estado.
- Solo se permiten `active -> completed` y `active -> cancelled`. No se permite
  reabrir un proyecto completado o cancelado.

### Presupuestos — diseño aprobado, pendiente de implementación

- Un proyecto puede tener varias propuestas independientes.
- Una propuesta puede tener varias revisiones.
- Separar las entidades `Estimate`, `EstimateRevision` y `EstimateLine`.
- Estados de revisión: `draft`, `sent`, `accepted` y `rejected`.
- Una revisión enviada es inmutable; los cambios posteriores crean otra revisión.
- Guardar actor y fecha de aceptación o rechazo.
- Moneda de entrenamiento: EUR.
- La tasa fiscal es configurable y se conserva en cada revisión; no se codifican
  tasas legales en la aplicación.
- No incluir descuentos en el MVP.
- Usar `Decimal` y `ROUND_HALF_UP`, con dos decimales.

### Permisos

- Grupos iniciales: `administrators` y `sales`.
- La administración de cuentas se realiza mediante Django Admin.
- El personal comercial autenticado puede acceder a los recursos de la empresa,
  sujeto a los permisos definidos.
- Solo `administrators` puede archivar registros.
- No permitir borrado destructivo de información comercial.

## 3. Estructura de aplicaciones

Estructura actual de alto nivel; cada aplicación evoluciona a medida que se
implementa:

```text
manage.py
config/
  settings.py
  urls.py
  asgi.py
  wsgi.py
  api/
    v1/
      urls.py
apps/
  accounts/
  customers/
  projects/
  estimates/
```

Cada aplicación es propietaria de sus modelos y de su API. Según crezca el
módulo, puede contener `models.py`, `admin.py`, `serializers.py`, `views.py`,
`permissions.py`, `urls.py` y tests. Se utilizará `services.py` solo cuando una
operación requiera lógica de negocio coordinada o transacciones; no se añade una
capa de servicios a cada CRUD por defecto.

`customers` y `projects` mantienen separadas las vistas y rutas web
(`web_views.py`, `web_urls.py`) de las vistas y rutas DRF. Sus plantillas están
bajo `apps/<app>/templates/<app>/`; esto evita modificar o duplicar las rutas de
API.

Las rutas de los módulos se integran bajo `config/api/v1/urls.py`. Las versiones
futuras de API no deben alterar silenciosamente el contrato `/api/v1/`.

### Responsabilidades

- **accounts:** modelo `User`, clasificación interna/externa, administración de
  cuentas en Django Admin y permisos/grupos. No define `Employee`.
- **customers:** datos y ciclo de archivado de clientes, y asociación de usuarios
  externos mediante `CustomerContact`. La API de clientes y la página web de
  listado/búsqueda/creación/edición están implementadas; la API de contactos está
  pendiente.
- **projects:** proyectos, relación protegida con cliente, estados y archivado.
  El modelo, la API y la interfaz web para listar, buscar, crear, editar,
  completar, cancelar y archivar están implementados.
- **estimates:** aplicación creada; propuestas, revisiones, líneas, importes y
  transiciones siguen planificados, no implementados.
- **config:** configuración Django y composición de URLs versionadas.

## 4. Relaciones principales

```mermaid
erDiagram
    CUSTOMER ||--o{ PROJECT : "tiene"
    CUSTOMER ||--o{ CUSTOMER_CONTACT : "asocia"
    USER ||--o| CUSTOMER_CONTACT : "identidad"
    PROJECT ||--o{ ESTIMATE : "contiene propuestas"
    ESTIMATE ||--|{ ESTIMATE_REVISION : "tiene revisiones"
    ESTIMATE_REVISION ||--o{ ESTIMATE_LINE : "contiene líneas"
    USER o|--o{ ESTIMATE_REVISION : "actua en"
```

Las entidades de `Estimate`, revisiones y líneas del diagrama representan el
diseño aprobado; todavía no están implementadas.

### Consideraciones del modelo

- `User` usa el `BigAutoField` predeterminado y se deriva de `AbstractUser`.
- `User.user_type` distingue `internal` y `external`; el tipo predeterminado para
  cuentas nuevas es `external`; el modelo rechaza cambiarlo después de crear la
  cuenta y las futuras interfaces deben mantenerlo no editable.
- La migración clasifica como `internal` las cuentas preexistentes, creadas antes
  de que existiera el registro externo.
- `CustomerContact` relaciona un usuario externo con un cliente. Mantiene
  credenciales en `User` y la relación empresarial en `customers`; no añade
  campos de contacto no aprobados. La relación con `User` es uno a uno y no
  permite reasignar el usuario mediante `update`/`bulk_update`.
- `customers` depende de `accounts.User` mediante `AUTH_USER_MODEL`; `accounts`
  no importa `customers`. Esta dirección evita dependencias circulares.
- `Customer` tiene nombre obligatorio, email/teléfono opcionales, email y teléfono
  no únicos, y `is_archived=False` por defecto.
- `Project` tiene nombre obligatorio, descripción opcional, FK obligatoria a
  `Customer` con `on_delete=PROTECT`, `status=active` e
  `is_archived=False` por defecto. Una restricción de base de datos limita los
  valores de estado.
- `Estimate` representa una propuesta independiente asociada a un `Project`.
- `EstimateRevision` representa una versión de esa propuesta. Su número de
  revisión debe ser único dentro de la propuesta.
- `EstimateLine` pertenece a una revisión, no directamente a `Estimate`, para
  conservar el contenido comercial de cada versión.
- El estado, la tasa fiscal y los importes de una revisión enviada quedan
  asociados a esa versión. La aceptación/rechazo registra usuario y fecha.
- Usar relaciones que protejan información histórica ante borrados accidentales.
- Los modelos de cliente, proyecto, propuesta y revisión usan `BigAutoField`.
  Conocer un identificador nunca concede acceso al objeto.

## 5. API y seguridad

La API requiere autenticación mediante `SessionAuthentication` (configuración DRF
actual). La autorización se comprueba en las acciones y en los querysets. Para
customers y projects solo se autoriza a usuarios internos activos de
`administrators` o `sales`; `is_staff` por sí solo no concede acceso. Los usuarios
externos no acceden a estas APIs en esta fase. La visibilidad de `sales` comprende
los recursos de toda la empresa; no hay segmentación por vendedor en el MVP.

Solo el grupo `administrators` puede archivar. No se exponen operaciones `PUT` ni
`DELETE`. `PATCH` no permite modificar directamente `is_archived` en clientes ni
`status`/`is_archived` en proyectos; esas entradas se rechazan. El archivado no
elimina registros ni cambia el estado del proyecto. La administración de cuentas
se efectúa desde Django Admin.

Las cuentas internas se provisionan internamente y sus permisos se asignan con
grupos. El tipo externo no puede elevarse a interno mediante un cambio del modelo;
los usuarios externos tampoco pueden recibir flags de staff/superusuario,
permisos directos ni grupos. El Django Admin limita la administración de cuentas
a superusuarios o usuarios internos activos con `is_staff` y pertenecientes a
`administrators` (sujetos también a los permisos de Django Admin).

`CustomerLinkedModelBackend` hereda de `ModelBackend`, bloquea usuarios inactivos
y rechaza cuentas externas sin `CustomerContact`. Las operaciones de registro y
login por API no están implementadas. Una futura operación de registro deberá
asignar el tipo externo en el servidor y crear la asociación con el cliente
mediante un proceso autorizado.

La interfaz web de clientes está bajo `/web/customers/`. Los usuarios anónimos
se redirigen al login de sesión integrado de Django (`/accounts/login/`); una
vez autenticados, solo los usuarios internos activos de `administrators` o
`sales` acceden. La vista reutiliza `IsInternalBusinessUser`; usuarios externos,
usuarios sin grupo autorizado y cuentas con solo `is_staff` reciben una
denegación. El listado y la búsqueda usan el ORM y no pasan por la API REST.
La creación y edición también reutilizan esta protección, usan un `ModelForm`
que solo incluye `name`, `email` y `phone`, y conservan la protección CSRF de
Django. El formulario no permite cambiar el indicador de archivado.

La interfaz web de proyectos sigue el mismo control de acceso bajo
`/web/projects/`. Las consultas ORM cargan `customer` con `select_related`; la
búsqueda admite el nombre del proyecto o del cliente. El `ModelForm` solo
incluye nombre, descripción y cliente. Las acciones `complete` y `cancel`
requieren POST, protección CSRF y confirmación en el navegador; el servidor
revalida que el proyecto esté `active` y conserva las transiciones del modelo.
La interfaz no permite modificar el estado ni el archivado en el formulario. La
acción web de archivado reutiliza `IsInternalAdministrator`, requiere POST y
CSRF, y solo cambia `is_archived`; el listado conserva el proyecto y su estado.
Los usuarios `sales` y externos no pueden ejecutarla.

El mecanismo concreto para autenticación de clientes externos no está definido
por esta arquitectura. No incorporar JWT ni OAuth2 sin una necesidad justificada
y aprobación previa.

Principios de implementación:

- Denegar acceso anónimo a recursos empresariales.
- No serializar contraseñas, credenciales ni campos internos innecesarios.
- Validar las entradas en serializers y mantener las reglas de dominio en el
  servidor; proteger las invariantes persistentes con restricciones de base de
  datos cuando corresponda.
- No aceptar del cliente importes derivados que el servidor puede calcular.
- Usar transacciones para operaciones compuestas, como crear una revisión con
  sus líneas, si su atomicidad lo requiere.
- Evitar consultas N+1 mediante `select_related`/`prefetch_related` según los
  endpoints y verificar permisos sobre cada queryset.
- Mantener secretos fuera del repositorio y usar HTTPS en despliegues.

### Recursos iniciales

Rutas implementadas:

- `GET, POST /api/v1/customers/`
- `GET, PATCH /api/v1/customers/{id}/`
- `POST /api/v1/customers/{id}/archive/`

Las operaciones de listado, detalle, creación y modificación parcial requieren
un usuario autenticado de tipo `internal` perteneciente a `administrators` o
`sales`. `is_staff` por sí solo no concede acceso. El archivado requiere además
pertenecer a `administrators`. `PUT` y `DELETE` no están habilitados; el campo
`is_archived` se rechaza explícitamente en `PATCH`. Archivar conserva el registro
y los clientes archivados siguen incluidos en las consultas. No hay endpoints
para `CustomerContact`. En Django Admin el indicador de archivado es de solo
lectura para usuarios que no pertenezcan a `administrators`.

Rutas de proyectos implementadas:

- `GET, POST /api/v1/projects/`
- `GET, PATCH /api/v1/projects/{id}/`
- `POST /api/v1/projects/{id}/complete/`
- `POST /api/v1/projects/{id}/cancel/`
- `POST /api/v1/projects/{id}/archive/`

Cada proyecto tiene un nombre obligatorio de hasta 200 caracteres, una
descripción opcional, una relación obligatoria y protegida con `Customer`, estado
y archivado. Un cliente puede tener varios proyectos y cada proyecto pertenece a
un solo cliente. El serializer rechaza cambios directos de `status` o
`is_archived`; las acciones `complete` y `cancel` solo permiten transiciones
desde `active`. El archivado es independiente del estado y exclusivo de
`administrators`.

Rutas de interfaz web de clientes implementadas:

- `GET /web/customers/`: página HTML completa con nombre, email y teléfono.
- `GET /web/customers/search/`: fragmento HTML filtrado por nombre o email.
  HTMX envía la consulta tras 400 ms sin escritura y reemplaza solo el contenedor
  de resultados.
- `GET, POST /web/customers/create/`: carga y valida el `ModelForm` para crear
  clientes.
- `GET, POST /web/customers/{id}/edit/`: carga y valida el mismo formulario para
  editar un cliente.

Los formularios son fragmentos HTML. `hx-get` los carga en la página, `hx-post`
envía sus campos y el token CSRF. Los errores de validación devuelven el mismo
fragmento con errores visibles. Tras guardar, la respuesta usa
`hx-swap-oob="outerHTML"` para reemplazar el listado y muestra un estado de éxito
sin recargar la página. El menú permite navegar al listado, a la búsqueda y al
formulario de creación; cada fila enlaza su formulario de edición. El archivado
desde la interfaz sigue pendiente.

Rutas de interfaz web de proyectos implementadas:

- `GET /web/projects/`: listado completo, con cliente y acciones válidas.
- `GET /web/projects/search/`: fragmento HTMX filtrado por nombre del proyecto o
  nombre del cliente; la consulta se envía tras 400 ms sin escritura.
- `GET, POST /web/projects/create/`: carga y procesa el formulario de creación.
- `GET, POST /web/projects/{id}/edit/`: carga y procesa el formulario de edición.
- `POST /web/projects/{id}/complete/` y
  `POST /web/projects/{id}/cancel/`: transiciones explícitas desde `active`.
- `POST /web/projects/{id}/archive/`: archiva sin borrar el registro ni cambiar
  el estado; exclusivo para administradores internos activos.

Los formularios de proyecto validan el cliente con `ModelChoiceField`; estado y
archivado no se exponen. Los cambios de estado devuelven un fragmento HTMX que
actualiza el listado con `hx-swap-oob`. `hx-confirm` solicita confirmación y el
servidor rechaza cualquier transición que ya no parta de `active`. El archivado
web también pide confirmación antes de enviar POST y actualiza el indicador de
archivado con `hx-swap-oob`.

`hx-get` carga los formularios como fragmentos y `hx-post` envía los datos. Los
errores de validación se devuelven en el fragmento del formulario; tras guardar,
el listado se sustituye fuera de banda. Los formularios y acciones POST incluyen
protección CSRF de Django. La interfaz incluye el script de HTMX 2.0.4 y
Tailwind CSS Play CDN, sin infraestructura Node/npm; el CDN de Tailwind está
destinado solo al desarrollo y debe sustituirse por assets compilados y servidos
localmente antes de producción.

Rutas de presupuestos previstas:

- `/api/v1/estimates/` y `/api/v1/estimates/{id}/`
- `/api/v1/estimates/{id}/revisions/`
- `/api/v1/revisions/{id}/lines/`

Las acciones de cambio de estado y archivado deben expresarse como operaciones
explícitas, con permisos y transiciones validados. El contrato detallado de cada
acción se documentará junto con su implementación.

## 6. Reglas para proyectos y presupuestos

### Proyectos

```text
active -> completed
active -> cancelled
```

`completed` y `cancelled` no se reabren en el MVP. Los cambios de estado se hacen
mediante las acciones `complete` y `cancel`; `PATCH` no acepta `status` ni
`is_archived`. Archivar no modifica el estado ni elimina el proyecto o las
propuestas y revisiones relacionadas. Solo `administrators` puede archivar.

### Presupuestos y revisiones

Los estados corresponden a `EstimateRevision`:

```text
draft -> sent -> accepted
               -> rejected
```

El contenido de una revisión pasa a ser inmutable al enviarla. Aceptar o rechazar
registra actor y fecha; la nueva revisión no sobrescribe la anterior. La tasa
fiscal utilizada se guarda en cada revisión y no se reemplaza retroactivamente al
cambiar la configuración.

En el entorno de entrenamiento la moneda es EUR. Los importes se representan con
`Decimal`, se calculan en servidor y se redondean a dos decimales con
`ROUND_HALF_UP`. No se implementan descuentos ni se fijan tasas fiscales legales.
La tasa fiscal debe proceder de configuración aprobada y persistirse como
instantánea en la revisión.

La aceptación de una revisión no crea automáticamente órdenes de trabajo ni
cambia el estado del proyecto: esos procesos no forman parte del MVP aprobado.

## 7. Base de datos

SQLite está activa como base temporal de desarrollo y la migración inicial de
`accounts.User` ya se aplicó allí. PostgreSQL sigue siendo la base objetivo para
desarrollo y producción, pero el servidor todavía no está configurado. Psycopg
3.3.11 está instalado en `.venv`; tener el driver no implica que exista una
instancia PostgreSQL.

La configuración Django toma el backend y los valores de conexión de variables
de entorno, con SQLite como valor predeterminado. Esto permite seleccionar otro
backend posteriormente sin cambiar la lógica de negocio. La configuración real
de PostgreSQL, sus credenciales y la validación de conexión se aplazan hasta
preparar ese entorno. Django no carga archivos `.env` por sí solo.

Las migraciones de `accounts`, `customers` y `projects` están aplicadas en la
base SQLite de desarrollo. `projects.0001_initial` depende de
`customers.0001_initial`. El modelo `User` se definió antes de su primera
migración; futuras migraciones deben conservar las dependencias de
`AUTH_USER_MODEL`. PostgreSQL sigue siendo el objetivo y aún no está configurado.
SQLite no será el único verificador de producción.

## 8. Estrategia de testing

- **Django `TestCase`:** modelos, relaciones, restricciones y reglas de dominio.
- **DRF `APITestCase`:** endpoints, autenticación, permisos, serialización y
  respuestas HTTP.
- **Django `TestCase` para la web:** redirección al login, grupos permitidos,
  denegación a externos/staff-only, búsqueda, formularios, validación, CSRF y
  respuestas HTMX completas/parciales; también cubre las transiciones de
  proyectos, la confirmación y el acceso a la relación Customer.
- Los tests implementados cubren `accounts`, `customers` y `projects`: permisos
  por tipo/estado/grupo, campos y relaciones, archivado, métodos HTTP, estados y
  transiciones. Incluyen protección contra borrar clientes con proyectos.
- Comandos habituales:

  ```sh
  python manage.py test
  python manage.py test apps.accounts apps.customers apps.projects
  python manage.py test apps.customers.tests_web
  python manage.py check
  python manage.py check --database default
  python manage.py makemigrations --check --dry-run
  ```

- La suite completa más reciente pasó (**90 tests**). La auditoría técnica y de
  seguridad más reciente no encontró hallazgos críticos, altos ni medios.
- Los tests de presupuestos y sus cálculos son criterios futuros; esos módulos
  aún no están implementados.

## 9. Supuestos de entrenamiento y límites

Estos puntos no deben confundirse con reglas legales o requisitos de producción:

- **EUR** es la moneda del entorno de entrenamiento; no se afirma que sea la
  moneda legal de una instalación real.
- La tasa fiscal es configurable para permitir pruebas; su valor y origen deben
  determinarse fuera del código. No codificar una tasa legal.
- `BigAutoField` es la elección inicial aprobada; no es una medida de seguridad.
- Los campos de cliente aprobados son nombre, email y teléfono. No se presuponen
  dirección, CIF/NIF, tipo de persona, ni otros datos.
- El alcance de `sales` es la empresa completa porque así se aprobó; no se
  presupone asignación de cartera por usuario.
- La autenticación es obligatoria, pero el mecanismo específico para integraciones
  externas queda pendiente de decisión.

## 10. Funcionalidades futuras, fuera del MVP

- Entidad `Employee`, asignaciones y separación de datos laborales.
- Órdenes de trabajo, materiales, inventario y seguimiento de producción.
- Integraciones de autenticación máquina a máquina, JWT u OAuth2.
- Multitenencia.
- Descuentos, múltiples monedas, reglas fiscales legales y tasas por jurisdicción.
- Reapertura de proyectos, expiración automática de presupuestos y procesos
  asíncronos.
- Auditoría append-only o historial completo de cada cambio, si se justifican
  requisitos de cumplimiento.

## 11. Roadmap de implementación

| Fase | Alcance | Criterios de aceptación |
|---|---|---|
| 1. Base del proyecto | **Base Django/DRF y SQLite temporal completada.** La preparación de PostgreSQL queda aplazada. | Proyecto reconocido por Django; SQLite conecta; dependencias de Python fijadas en `requirements.txt`. |
| 2. Accounts | **Modelo `User(AbstractUser)` ampliado con tipo interno/externo; grupos y permisos internos quedan bajo gestión autorizada.** | El tipo no cambia tras crear la cuenta; usuarios externos no reciben privilegios internos; pruebas del modelo pasan. |
| 3. Customers | **Modelos `Customer`/`CustomerContact` y API REST de clientes implementados; migraciones aplicadas en SQLite.** La API de contactos queda pendiente. | CRUD permitido de forma no destructiva para `administrators`/`sales`; archivado solo para `administrators`; tests API y permisos pasan. |
| 4. Projects | **Modelo, API REST e interfaz web de proyectos implementados; migración aplicada en SQLite.** | FK obligatoria a cliente; nombre obligatorio y descripción opcional; interfaz lista/busca/crea/edita, ofrece complete/cancel solo desde `active` y permite archivar solo a `administrators`; sin reapertura; archivado independiente; tests pasan. |
| 5. Interfaz web | **Listado, búsqueda, creación y edición de clientes implementados** con Django Templates, ModelForms y HTMX; Tailwind Play CDN solo para desarrollo. | Acceso restringido a usuarios internos autorizados; CSRF y validación del formulario; listado actualizado por HTMX; archivado de clientes y assets locales de producción pendientes. |
| 6. Estimates | **Pendiente de implementación.** Diseño aprobado para propuestas, revisiones, líneas, cálculos decimales y aceptación/rechazo. | Varias propuestas por proyecto y revisiones por propuesta; revisión enviada inmutable; actor/fecha registrados; EUR y tasa fiscal por revisión; redondeo probado; sin descuentos ni borrado histórico. |
| 7. Validación de despliegue | **Pendiente:** configurar PostgreSQL y validar allí las migraciones, restricciones y suite de integración. | Endpoints y permisos documentados; respuestas y errores verificables; suite `TestCase`/`APITestCase` pasa contra PostgreSQL. |
