# Manual de usuario — NEXO Académico

NEXO Académico es el directorio de perfiles académicos de la institución. Según tu rol, puedes buscar expertos, publicar tu perfil, validar solicitudes o administrar la plataforma.

## Visitante (sin iniciar sesión)

1. Entra a la página de inicio y baja a **Comunidad**.
2. **Búsqueda simple:** escribe un nombre, apellido, institución o país y pulsa **Buscar**. No importan las mayúsculas ni las tildes, y puedes escribir el nombre completo (por ejemplo, «ana perez»).
3. **Búsqueda avanzada:** abre **Búsqueda avanzada** y combina filtros: área, subárea, título obtenido, nivel académico, idioma, país, tipo de producción científica o palabra clave.
4. **Quitar filtros** limpia la búsqueda.
5. Los resultados salen de 12 en 12, con el total debajo. **Ver más perfiles** carga los siguientes.
6. Pulsa el nombre de una persona para ver su perfil completo. Desde ahí, **Contactar** abre tu correo con su dirección.

Solo se muestran perfiles aprobados por un validador.

## Académico, estudiante o graduado

### Crear tu cuenta

1. Pulsa **Iniciar sesión** y luego **Crear mi perfil académico**.
2. Completa tus datos, tu institución, país y área principal. La foto es opcional.
3. Al terminar entras a **Mi panel**.

### Completar tu perfil

En **Mi panel** puedes:

- **Cambiar tu foto:** con el botón sobre tu avatar (JPG, PNG o WebP, hasta 2 MB).
- **Datos personales y profesionales:** nombres, cargo, institución, país, ciudad, biografía, área principal, subáreas, palabras clave, líneas de investigación, competencias y redes académicas. Pulsa **Guardar cambios**.
- **Idiomas:** agrega cada idioma con su nivel de lectura, escritura y conversación. Los niveles se cambian directamente en la lista.
- **Formación académica y producción científica:** agrega, edita o quita cada registro.

El correo electrónico es el de tu cuenta y no se cambia desde el panel.

### Publicarte en el directorio

1. Completa lo obligatorio: nombres, institución, país y área principal. La lista **Antes de enviar** marca lo que falta.
2. Pulsa **Enviar a revisión**. Un validador académico recibe el aviso.
3. Sigue tu solicitud en el panel:

| Estado | Qué significa | Qué puedes hacer |
|--------|---------------|------------------|
| Borrador | Aún no la enviaste | Completar y enviar |
| Pendiente de revisión | El validador todavía no decide | Esperar |
| Requiere cambios | El validador pidió ajustes | Leer su comentario, corregir y volver a enviar |
| No aprobado | La solicitud fue rechazada | Leer el comentario, corregir y volver a enviar |
| Publicado | Visible en el directorio | **Ver mi perfil público** o **Quitar del directorio** |

**Historial de tu solicitud** muestra cada paso con su fecha y los comentarios del validador.

Si cambias algo de un perfil publicado (datos, foto, formación, idiomas o producción), vuelve a **Pendiente de revisión** y no se verá en el directorio hasta que un validador lo apruebe otra vez.

Si quitas tu perfil del directorio, vuelve a borrador y tendrás que enviarlo otra vez a revisión.

## Validador académico

Tu cuenta la crea el administrador. Al iniciar sesión entras a **Postulaciones al directorio**.

1. **Avisos:** cada solicitud nueva aparece aquí, y también cada perfil publicado que su dueño cambió («Cambios en un perfil publicado»), que vuelve a **Pendientes**. Usa **Marcar como leído** cuando la atiendas.
2. **Solicitudes:** elige el estado (**Pendientes**, Esperando ajustes, Rechazadas, Publicadas) y pulsa **Revisar**.
3. **Ficha del postulante:** muestra sus datos y marca en cursiva "Sin dato" lo que falta. **Ver el perfil completo** abre todo su perfil, aunque no esté publicado. Debajo está el historial de la solicitud.
4. **Decidir** (solo en pendientes):
   - **Aprobar y publicar:** el perfil aparece al instante en el directorio.
   - **Solicitar correcciones** o **Rechazar:** escribe un comentario (es obligatorio) para que el postulante sepa qué cambiar.
5. **Retirar un perfil publicado:** en **Publicadas**, abre el perfil y usa **Solicitar correcciones** o **Rechazar** con un comentario. Sale del directorio y el dueño recibe el aviso.

No puedes revisar tu propia solicitud.

## Administrador

Al iniciar sesión entras a **Panel de administración**:

- **Reportes:** usuarios por rol, perfiles por estado y perfiles publicados por área, país, institución y tipo de miembro; formación por nivel y producción por tipo.
- **Perfiles y solicitudes:** lista por estado (empieza en **Pendientes de revisión**). **Ver perfil** abre el perfil; **Revisar** te lleva a la ficha de validación de esa persona.
- **Usuarios y permisos:**
  - **Crear usuario:** correo, contraseña inicial y rol. Si es miembro, también nombres, apellidos y tipo.
  - En la tabla cambias el **rol** o desactivas una cuenta con **Activa**. Una cuenta desactivada no puede entrar y su perfil deja de verse en el directorio hasta que la vuelvas a activar.
  - **Cambiar** (columna Contraseña): abre, debajo de esa cuenta, un campo para escribir la contraseña nueva; pulsa **Guardar** (o **Cancelar**). Sirve para quien la olvidó y para cambiar la tuya. Entrégasela por un medio privado y confirma antes que el pedido viene de su correo registrado. Las sesiones que esa cuenta tuviera abiertas se cierran al instante.
  - Tu propia cuenta está bloqueada para que no pierdas el acceso. Un validador o admin no puede pasar a miembro, porque no tiene perfil académico.
- **Áreas de conocimiento:** agrega áreas principales o subáreas (eligiendo a qué área pertenecen), renómbralas o elimínalas. No se puede eliminar un área que usa algún perfil o que tiene subáreas.
- **Actividad reciente:** las últimas operaciones registradas (quién, qué y cuándo).
- El enlace **Postulaciones** del encabezado abre la página del validador, donde también puedes aprobar perfiles.

## Mensajes frecuentes

| Mensaje | Qué hacer |
|---------|-----------|
| No se pudo conectar con el servidor | La API está apagada: iníciala (ver README) |
| Revisa los datos del formulario | Algún campo no cumple el formato o el largo permitido |
| Correo o contraseña incorrectos | Revisa tus datos. Si olvidaste la contraseña, pulsa **¿La olvidaste?** y escribe al administrador desde tu correo registrado; te asignará una nueva |
| Usuario desactivado | Tu cuenta fue desactivada: habla con el administrador |
| Te devuelve al inicio de sesión | La sesión dura 8 horas; vuelve a entrar |
