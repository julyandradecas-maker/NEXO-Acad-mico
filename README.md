# NEXO Académico — Plataforma de Networking Académico

Directorio institucional para registrar, validar, buscar y consultar perfiles académicos de docentes, investigadores, estudiantes y graduados.

- Documentación técnica: este archivo.
- Referencia de la API (endpoints, reglas del flujo): [backend/README.md](backend/README.md) y la documentación interactiva en http://127.0.0.1:8000/docs.
- Manual de usuario por rol: [MANUAL_DE_USUARIO.md](MANUAL_DE_USUARIO.md).

## Cómo ejecutarlo

1. **API** (desde `backend/`, con el entorno virtual ya instalado):

   ```bash
   venv/Scripts/python -m uvicorn app.main:app --reload
   ```

   Al arrancar crea las tablas en `backend/directorio.db`, el usuario administrador (credenciales en `backend/.env`) y el catálogo inicial de áreas de conocimiento.

   **Datos de demostración** (opcional, una sola vez): `venv/Scripts/python cargar_demo.py` agrega 15 personas ficticias (docentes, investigadores, estudiantes y graduados): 13 publicadas y 2 pendientes de revisión. Solo agrega; si ya están cargadas, no hace nada.

2. **Sitio web**: abrir la carpeta del proyecto en VS Code y servir `index.html` con Live Server (puerto 5501). Las páginas usan rutas absolutas `/frontend/...`, por eso se sirven desde la raíz del proyecto.

## Arquitectura en tres capas

| Capa | Dónde está | Qué hace |
|------|------------|----------|
| **Presentación** | `index.html`, `frontend/html/*.html`, `frontend/css/*.css`, `frontend/js/*.js` | Páginas y formularios. Cada página tiene su script; `frontend/js/api.js` centraliza la comunicación con la API (token, errores, escape de texto, textos de estados). |
| **Negocio** | `backend/app/routers/*.py`, `backend/app/auth.py` | API REST con FastAPI: reglas del flujo de postulación, validaciones, autenticación con JWT, contraseñas con bcrypt y permisos por rol (`require(Role...)`), auditoría. |
| **Datos** | `backend/app/models.py`, `backend/app/db.py`, SQLite | Entidades y relaciones con SQLModel, sesión de base de datos, claves foráneas validadas por la base. `DATABASE_URL` permite cambiar a PostgreSQL. |

La presentación nunca toca la base: todo pasa por la API (JSON sobre HTTP). Los permisos se verifican en el backend; la redirección por rol del frontend es solo comodidad.

```
Directorio academico/
├── index.html                 Inicio: directorio público y buscador
├── frontend/
│   ├── html/                  login, registro, panel (miembro), perfil, validador, admin
│   ├── css/                   un archivo por página + gestion.css (validador y admin)
│   ├── js/                    un script por página + api.js (compartido)
│   └── img/
└── backend/
    ├── app/
    │   ├── main.py            arranque, CORS, siembra inicial
    │   ├── config.py          configuración desde .env
    │   ├── db.py              motor, sesión y registro de auditoría
    │   ├── models.py          entidades y esquemas de entrada/salida
    │   ├── auth.py            contraseñas, tokens y guardas de rol
    │   └── routers/           auth, profiles, directory, applications, catalogs, admin, notifications
    ├── cargar_demo.py         datos de demostración (15 perfiles ficticios)
    └── tests/test_api.py      prueba de extremo a extremo
```

## Modelo de datos

```mermaid
erDiagram
    USER ||--o| PROFILE : "tiene (solo miembros)"
    PROFILE ||--o{ EDUCATION : "formación académica"
    PROFILE ||--o{ LANGUAGE : "idiomas"
    PROFILE ||--o{ PUBLICATION : "producción científica"
    KNOWLEDGEAREA ||--o{ PROFILE : "área principal"
    PROFILE ||--o{ PROFILESUBAREA : "subáreas"
    KNOWLEDGEAREA ||--o{ PROFILESUBAREA : "subárea elegida"
    KNOWLEDGEAREA ||--o{ KNOWLEDGEAREA : "área padre"
    PROFILE ||--o{ REVIEW : "revisiones"
    USER ||--o{ REVIEW : "validador que decide"
    USER ||--o{ NOTIFICATION : "avisos"
    USER ||--o{ AUDITLOG : "operaciones"
```

- **user**: correo único, contraseña cifrada, rol (`admin`, `validator`, `member`), activo, institucional (dominio del correo).
- **profile**: datos personales, cargo, biografía, tipo de miembro, área principal, palabras clave, líneas de investigación, competencias, redes académicas (ORCID, Google Scholar, Scopus, ResearchGate, LinkedIn) y **estado** (`draft`, `submitted`, `changes_requested`, `rejected`, `approved`).
- **education**, **language**, **publication**: uno a muchos con el perfil; niveles y tipos son listas cerradas (enums).
- **knowledgearea**: catálogo jerárquico (área → subáreas); **profilesubarea** une perfiles con subáreas (muchos a muchos).
- **review**: cada decisión del validador; **notification**: avisos internos; **auditlog**: quién hizo qué, sobre qué y cuándo.

Integridad: claves foráneas activas en SQLite, correo único, borrado de áreas bloqueado si están en uso, y cada cambio se guarda junto con su registro de auditoría en la misma transacción.

## Roles y permisos

| Rol | Páginas | Qué puede hacer (verificado en la API) |
|-----|---------|------------------------------------------|
| Visitante (sin sesión) | Inicio, perfil público | Buscar, filtrar y ver solo perfiles aprobados |
| Académico / Estudiante / Graduado (`member`) | Panel | Editar su perfil, formación, idiomas, áreas, producción; enviar a revisión; ver la evolución de su solicitud; retirarse del directorio |
| Validador académico (`validator`) | Validación | Ver solicitudes por estado, revisar la información del postulante, aprobar, rechazar, pedir correcciones o retirar un perfil publicado |
| Administrador (`admin`) | Administración y Validación | Todo lo del validador, más reportes, perfiles por estado, crear usuarios, cambiar roles, activar o desactivar cuentas, asignar contraseña nueva a quien la olvidó, áreas de conocimiento y actividad de auditoría |

## Flujo de postulación

```
draft ──Enviar a revisión──▶ submitted (pendiente) ──aprobar──▶ approved (público)
                                   │                               │
                                   ├──pedir correcciones──▶ changes_requested ──reenviar──▶ submitted
                                   └──rechazar──▶ rejected ──corregir y reenviar──▶ submitted
approved ──retirar (validador/admin, con comentario)──▶ changes_requested o rejected
approved ──el dueño se retira──▶ draft
approved ──el dueño cambia algo──▶ submitted (vuelve a revisión)
```

Cada paso queda en la auditoría y se ve como línea de tiempo en el panel del miembro y en la ficha del validador. Los perfiles que no están `approved` no aparecen en el directorio ni en su URL pública.

## Validaciones y manejo de errores

- **Formularios**: campos obligatorios, longitudes máximas (biografía 1000, idioma 40), años entre 1900 y 2100, correo con formato válido, contraseña de 8 a 72 caracteres.
- **API**: los mismos límites con Pydantic/SQLModel (responde 422), más reglas de negocio con mensajes en español: 401 sin sesión, 403 sin permiso, 404 no existe, 409 estado no permitido, 413/415 para fotos de más de 2 MB o que no son JPG, PNG ni WebP.
- **Frontend**: `api.js` muestra el mensaje de la API; si la API está apagada, avisa que no se pudo conectar; ante un error 500, pide intentar más tarde; si la sesión venció (401), la cierra.

## Pruebas

### Automática (API completa)

```bash
cd backend
venv/Scripts/python -m tests.test_api
```

Usa una base temporal (`tests/test.db`), no la real. Cubre los 8 puntos de la Parte 7 de la guía:

| Punto | Qué se comprueba en `tests/test_api.py` |
|-------|------------------------------------------|
| 1. Registro e inicio de sesión | Registro, correo duplicado (409), login, cuenta desactivada (403), contraseña nueva asignada por el admin (la vieja deja de servir y se cierran las sesiones abiertas con ella) |
| 2. Gestión de perfiles | Edición completa del perfil, biografía demasiado larga (422), cambio de foto, foto de más de 2 MB (413) |
| 3. Formación, idiomas y áreas | Alta, edición y baja de formación, idiomas y producción; área y subáreas |
| 4. Búsqueda | Búsqueda simple por nombre, palabra clave, línea y cargo; nombre completo, sin tildes y en mayúsculas |
| 5. Filtros avanzados | Cada filtro con resultado y sin resultado |
| 6. Acceso por rol | Visitante sin permisos de edición, miembro sin acceso al validador (403), validador sin acceso al admin, el admin no se quita sus propios permisos |
| 7. Postulación y aprobación | Envío, correcciones, reenvío, aprobación, rechazo sin comentario (422), revisar la propia solicitud (403), retirar un publicado, un publicado que cambia vuelve a revisión, historial de estados |
| 8. Base de datos | Lo guardado se recupera en el directorio y el perfil; claves foráneas rechazan datos huérfanos; catálogo persistente |

### Manual (en el navegador)

1. Registrarse en `registro.html` y comprobar que el panel muestra "Borrador".
2. Completar el perfil, agregar formación, idiomas y producción; recargar y comprobar que todo sigue ahí.
3. Pulsar **Enviar a revisión**: el estado pasa a "Pendiente de revisión" y el perfil no aparece en el inicio.
4. Entrar como validador: la solicitud aparece en **Pendientes** y en **Avisos**; pedir correcciones con comentario.
5. Volver como miembro: se ve el comentario y el historial; reenviar.
6. Aprobar como validador: el perfil aparece en el directorio del inicio y en su página pública.
7. Probar la búsqueda simple y cada filtro avanzado en el inicio, y **Quitar filtros**.
8. Entrar como admin: revisar reportes, perfiles por estado, crear un usuario, cambiar un rol y ver la actividad reciente.
9. Abrir `admin.html` con sesión de miembro o validador: redirige a su propia página.
