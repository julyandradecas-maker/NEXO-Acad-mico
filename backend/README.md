# NEXO Académico — Backend (FastAPI)

API del directorio académico institucional. Tres capas: routers (presentación HTTP) → lógica en cada router + `auth.py` (negocio) → SQLModel/SQLite (datos).

## Ejecutar

Desde la carpeta `backend/` (el entorno virtual ya está creado):

```bash
venv/Scripts/python -m uvicorn app.main:app --reload
```

- Documentación interactiva: http://127.0.0.1:8000/docs
- Al arrancar se crean las tablas en `directorio.db`, el usuario administrador y el catálogo inicial de áreas.
- Configuración en `.env` (`SECRET_KEY`, `ADMIN_EMAIL`, `ADMIN_PASSWORD`, `INSTITUTIONAL_DOMAINS`, `DATABASE_URL`, `CORS_ORIGINS`).
- Datos de demostración: `venv/Scripts/python cargar_demo.py` agrega 15 perfiles ficticios (13 publicados, 2 pendientes) con cuentas `@demo.uide.edu.ec`. Solo agrega y no repite la carga. Sus contraseñas son aleatorias: si hace falta entrar con una, el admin le asigna una nueva.

## Probar

```bash
venv/Scripts/python -m tests.test_api
```

Recorre el flujo completo contra una base temporal (`tests/test.db`): registro → perfil → postulación → revisión → búsqueda pública → reportes y auditoría.

## Roles y endpoints

| Rol | Cómo se obtiene | Qué puede usar |
|-----|-----------------|----------------|
| Visitante | sin token | `GET /directory`, `GET /directory/{id}`, `GET /directory/stats`, `GET /catalogs/*` |
| `member` (docente, investigador, estudiante, graduado) | `POST /auth/register` | `/profiles/me/**`, `POST /applications`, `/notifications` |
| `validator` | lo crea el admin en `POST /admin/users` | `GET /applications`, `POST /applications/{id}/review` |
| `admin` | sembrado desde `.env` | todo lo anterior + `/admin/*` y escritura en `/catalogs/*` |

Autenticación: `POST /auth/login` (form `username`=correo, `password`) devuelve un JWT Bearer. Los correos cuyo dominio esté en `INSTITUTIONAL_DOMAINS` quedan marcados como institucionales.

### Flujo de postulación

1. El usuario completa `PUT /profiles/me` (nombres, institución, país y área principal son obligatorios) y sus ítems anidados.
2. `POST /applications` pasa el perfil a `submitted` y notifica a todos los validadores.
3. El validador revisa `GET /applications` y resuelve con `POST /applications/{id}/review` (`approve`, `reject` o `request_changes`; los dos últimos exigen comentario). Nadie revisa su propia postulación.
4. El postulante recibe la notificación; si hubo correcciones, edita y vuelve a enviar.
5. Un perfil `approved` aparece de inmediato en el directorio público.

Evolución: `GET /applications/{id}/history` devuelve la línea de tiempo de la solicitud (envíos, decisiones con su comentario y retiros), tomada de la auditoría. La ven el dueño del perfil, los validadores y el admin.

Retirar un perfil publicado: validador o admin pueden aplicar `request_changes` o `reject` (con comentario) a un perfil `approved`; sale del directorio y el dueño recibe el aviso. Volver a aprobarlo exige que el dueño lo envíe otra vez.

Cambios en un perfil publicado: cualquier edición del dueño (`PUT /profiles/me`, foto, formación, idiomas o producción) lo devuelve a `submitted`, lo saca del directorio y avisa a los validadores; en el historial queda como envío con el comentario «Cambios en un perfil publicado».

Integridad: con SQLite la API activa `PRAGMA foreign_keys=ON`, así la base rechaza registros que apunten a un perfil, usuario o área inexistente.

No hay publicación directa: todo perfil pasa por el validador. `POST /profiles/me/unpublish` lo retira del directorio y lo devuelve a `draft`; para volver debe postular otra vez.

Contraseña olvidada: `POST /admin/users/{id}/password` (solo admin) asigna una nueva; la auditoría registra quién lo hizo, nunca la contraseña. Cada token lleva una huella de la contraseña con que se emitió (`pwd`), así que al cambiarla se cierran en el acto todas las sesiones abiertas de esa cuenta.

Permisos: `PATCH /admin/users/{id}` cambia rol o activa/desactiva. Una cuenta desactivada no puede entrar y su perfil deja de verse en el directorio, en `GET /directory/{id}` y en las cifras de `GET /directory/stats` (perfiles publicados, instituciones y países, que muestra la portada). El admin no puede quitarse su propio rol ni desactivarse, y una cuenta sin perfil académico (validador o admin) no puede pasar a `member`.

Catálogo: las áreas iniciales se siembran solo si la tabla está vacía; después las administra el admin y sus cambios se conservan al reiniciar.

Fotos: cada `POST /profiles/me/photo` guarda el archivo con un nombre nuevo y borra el anterior, para que los navegadores no sigan mostrando la foto vieja.

### Búsqueda (`GET /directory`)

Simple: `q` (nombre, apellido, institución, país, cargo, palabras clave o líneas de investigación); con varias palabras, cada una debe aparecer en algún campo («ana perez» encuentra a Ana Pérez). Los textos se comparan sin distinguir mayúsculas ni tildes, y `institution`, `degree`, `language` y `keyword` aceptan parte del texto. Avanzada: `country`, `institution`, `area_id`, `subarea_id`, `level`, `degree`, `language`, `keyword`, `publication_kind`. Paginación con `page` y `size`. Cada tarjeta trae foto, nombre, institución, cargo, área principal, idiomas y `profile_url`.

### Auditoría

Cada escritura deja un registro en `auditlog` (quién, qué acción, sobre qué entidad). Consulta: `GET /admin/audit?entity=profile&user_id=...`.

## Producción

`DATABASE_URL` acepta cualquier URL de SQLAlchemy; para PostgreSQL instala `psycopg[binary]` y apunta la variable allí. Las fotos se guardan en `uploads/` y se sirven en `/uploads/...`.
