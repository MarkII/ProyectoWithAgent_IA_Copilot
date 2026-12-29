# Workshop Manager API — arquitectura de referencia

Este documento consolida las decisiones aprobadas para el MVP y distingue esas
decisiones de los supuestos específicos del entrenamiento y de las funcionalidades
futuras. Es la referencia técnica para la implementación posterior; no implica que
las funcionalidades descritas ya estén implementadas.

## 1. Estado del proyecto

El entorno virtual contiene Python 3.15.3, Django 6.1.4, Django REST Framework
3.18.3 y Psycopg 3.3.11. SQLite es el backend activo para desarrollo temporal;
el servidor PostgreSQL aún no está configurado. Las versiones instaladas están
fijadas en `requirements.txt`.

El proyecto Django y las cuatro aplicaciones están creados. `accounts.User`
está configurado y su migración inicial se aplicó en SQLite. Todavía no existen
modelos de negocio ni endpoints funcionales para clientes, proyectos o
presupuestos.

## 2. Decisiones aprobadas

### Arquitectura

- Aplicación web como monolito modular Django, con Django REST Framework (DRF)
  como interfaz API-First.
- Recursos de API bajo `/api/v1/`.
- Aplicaciones iniciales: `accounts`, `customers`, `projects` y `estimates`.
- Una empresa por instalación; no implementar multitenencia en el MVP.
- Crear un modelo propio `User` basado en `AbstractUser` y configurarlo antes
  de la primera migración.
- `Employee` es una entidad diferente de `User`; no forma parte del MVP.
- Autenticación obligatoria y autorización mediante grupos `administrators` y
  `sales`.
- Filtrar los querysets según los permisos del usuario.
- Priorizar archivado/desactivación en lugar de borrar información comercial.
- Usar `BigAutoField` inicialmente. Los identificadores no sustituyen controles
  de autorización.
- Tests con Django `TestCase` y DRF `APITestCase`.

### Clientes

- El nombre es obligatorio.
- Email y teléfono son opcionales y no tienen restricción de unicidad.
- Archivar sin borrar destructivamente el registro ni su historial.

### Proyectos

- Cada proyecto pertenece a un cliente.
- Estados: `active`, `completed` y `cancelled`.
- Transiciones: `active` a `completed` o `cancelled`.
- No se permite reabrir proyectos en el MVP.
- El archivado es independiente del estado.

### Presupuestos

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

Estructura lógica prevista; no todos los archivos tienen que crearse desde el
primer cambio:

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

Las rutas de los módulos se integran bajo `config/api/v1/urls.py`. Las versiones
futuras de API no deben alterar silenciosamente el contrato `/api/v1/`.

### Responsabilidades

- **accounts:** modelo `User`, administración de cuentas en Django Admin y
  permisos/grupos. No define `Employee`.
- **customers:** datos y ciclo de archivado de clientes.
- **projects:** proyectos, relación con cliente, estados y archivado.
- **estimates:** propuestas, revisiones, líneas, importes y transiciones de
  estado.
- **config:** configuración Django y composición de URLs versionadas.

## 4. Relaciones principales

```mermaid
erDiagram
    CUSTOMER ||--o{ PROJECT : "tiene"
    PROJECT ||--o{ ESTIMATE : "contiene propuestas"
    ESTIMATE ||--|{ ESTIMATE_REVISION : "tiene revisiones"
    ESTIMATE_REVISION ||--o{ ESTIMATE_LINE : "contiene líneas"
    USER o|--o{ ESTIMATE_REVISION : "actua en"
```

### Consideraciones del modelo

- `User` usa el `BigAutoField` predeterminado y se deriva de `AbstractUser`.
- `Customer` tiene nombre obligatorio, email/teléfono opcionales y datos de
  archivado. No se impone unicidad de email ni teléfono.
- `Project` referencia obligatoriamente a `Customer` y mantiene estado y
  archivado en campos distintos.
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

La API requiere autenticación. La matriz de permisos se aplica tanto a cada acción
como al queryset: los endpoints de listado no pueden exponer registros que el
usuario no tenga permitido consultar. La visibilidad comercial aprobada comprende
los recursos de la empresa, sin segmentación por vendedor en el MVP.

Solo el grupo `administrators` puede archivar. No se exponen operaciones que
eliminen registros comerciales de forma destructiva. La administración de cuentas
se efectúa desde Django Admin.

El mecanismo concreto para autenticación de clientes externos no está definido
por esta arquitectura. No incorporar JWT ni OAuth2 sin una necesidad justificada
y aprobación previa.

Principios de implementación:

- Denegar acceso anónimo a recursos empresariales.
- No serializar contraseñas, credenciales ni campos internos innecesarios.
- Validar datos y transiciones en serializers; proteger también invariantes
  persistentes con restricciones de base de datos cuando corresponda.
- No aceptar del cliente importes derivados que el servidor puede calcular.
- Usar transacciones para operaciones compuestas, como crear una revisión con
  sus líneas, si su atomicidad lo requiere.
- Evitar consultas N+1 mediante `select_related`/`prefetch_related` según los
  endpoints y verificar permisos sobre cada queryset.
- Mantener secretos fuera del repositorio y usar HTTPS en despliegues.

### Recursos iniciales

Rutas representativas del contrato previsto:

- `/api/v1/customers/` y `/api/v1/customers/{id}/`
- `/api/v1/projects/` y `/api/v1/projects/{id}/`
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

`completed` y `cancelled` no se reabren en el MVP. Archivar no modifica el estado.
El archivado no elimina ni modifica las propuestas o revisiones relacionadas.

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

El modelo `User` se definió antes de su primera migración. Las migraciones
posteriores de modelos de negocio deberán conservar las dependencias de
`AUTH_USER_MODEL`. Las pruebas de integración de producción deberán ejecutarse
contra PostgreSQL; SQLite no será el único verificador del esquema o las
restricciones.

## 8. Estrategia de testing

- **Django `TestCase`:** modelos, restricciones, cálculos y reglas de dominio.
- **DRF `APITestCase`:** endpoints, autenticación, permisos, serialización y
  respuestas HTTP.
- Probar acceso anónimo denegado, accesos permitidos por grupo y denegaciones para
  operaciones de archivado de `sales`.
- Probar que email/teléfono no tienen unicidad y que se aceptan como opcionales.
- Probar transiciones de proyectos, ausencia de reapertura y archivado
  independiente.
- Probar varias propuestas por proyecto, varias revisiones, inmutabilidad tras
  enviar y actor/fecha de aceptación o rechazo.
- Probar cálculos con `Decimal`, tasa fiscal guardada por revisión y redondeo
  `ROUND_HALF_UP` a dos decimales.
- Probar que no hay borrado destructivo del historial comercial.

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
| 2. Accounts | **Modelo `User(AbstractUser)`, `AUTH_USER_MODEL`, registro en Django Admin y migración inicial aplicados en SQLite.** Queda pendiente configurar grupos/permisos y sus pruebas. | `accounts.0001_initial` crea `User`; migración aplicada; grupos, permisos y pruebas de acceso se completarán antes de exponer recursos de negocio. |
| 3. Customers | Modelo y API de clientes, validación de nombre/contacto y archivado. | Nombre obligatorio; email/teléfono opcionales y no únicos; `sales` puede acceder a recursos empresariales; solo `administrators` archiva; tests en PostgreSQL pasan. |
| 4. Projects | Cliente relacionado, estados aprobados, transiciones y archivado independiente. | FK obligatoria al cliente; solo se permiten transiciones desde `active`; no hay reapertura; archivar no borra historial; pruebas de permisos y reglas pasan. |
| 5. Estimates | Propuestas, revisiones, líneas, cálculos decimales y aceptación/rechazo. | Varias propuestas por proyecto y revisiones por propuesta; revisión enviada inmutable; actor/fecha registrados; EUR y tasa fiscal por revisión; redondeo probado; sin descuentos ni borrado histórico. |
| 6. Contrato API | Revisar rutas `/api/v1/`, documentación y tests de integración completos. | Endpoints y permisos documentados; respuestas y errores verificables; suite `TestCase`/`APITestCase` pasa contra PostgreSQL. |
