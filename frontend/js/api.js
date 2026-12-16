export const API = "http://127.0.0.1:8000";

export const token = () => localStorage.getItem("token") || sessionStorage.getItem("token");
export function guardarToken(valor, recordar) {
    cerrarSesion();
    (recordar ? localStorage : sessionStorage).setItem("token", valor);
}

export function cerrarSesion() {
    localStorage.removeItem("token");
    sessionStorage.removeItem("token");
}

export async function llamar(ruta, opciones = {}) {
    const headers = { ...opciones.headers };
    if (token()) headers.Authorization = "Bearer " + token();
    const respuesta = await fetch(API + ruta, { ...opciones, headers }).catch(() => {
        throw new Error("No se pudo conectar con el servidor, revisa que la API esté encendida");
    });
    if (respuesta.status === 401) cerrarSesion();
    const datos = await respuesta.json().catch(() => null);
    if (!respuesta.ok) {
        const detalle = datos && datos.detail;
        if (typeof detalle === "string") throw new Error(detalle);
        throw new Error(respuesta.status >= 500 ? "El servidor tuvo un error, intenta de nuevo en unos minutos" : "Revisa los datos del formulario");
    }
    return datos;
}

export const PAGINA_DE_ROL = { member: "/frontend/html/panel.html", validator: "/frontend/html/validador.html", admin: "/frontend/html/admin.html" };
export const NOMBRE_DE_ROL = { member: "Miembro", validator: "Validador académico", admin: "Administrador" };
export const ESTADOS_PERFIL = { draft: "Borrador", submitted: "Pendiente de revisión", changes_requested: "Esperando ajustes", rejected: "Rechazado", approved: "Publicado" };
export const EVENTOS_SOLICITUD = { submit: "Solicitud enviada", approve: "Aprobada y publicada", reject: "Rechazada", request_changes: "Correcciones solicitadas", unpublish: "Retirada del directorio por su dueño", publish: "Publicada sin revisión" };
export const fecha = (iso, conHora = false) => new Date(iso).toLocaleString("es", { day: "numeric", month: "short", year: "numeric", ...(conHora && { hour: "2-digit", minute: "2-digit" }) });
export const historial = (eventos) => eventos.length
    ? eventos.map((e) => `<li><strong>${EVENTOS_SOLICITUD[e.action] ?? esc(e.action)}</strong> · ${fecha(e.created_at, true)}${e.comment ? `<p>${esc(e.comment)}</p>` : ""}</li>`).join("")
    : `<li class="panel_historial_vacio">Todavía no hay movimientos.</li>`;
export const TIPOS_MIEMBRO = { docente: "Docente", investigador: "Investigador/a", estudiante: "Estudiante", graduado: "Graduado/a" };
export const NIVELES_ACADEMICOS = { licenciatura: "Licenciatura", especializacion: "Especialización", maestria: "Maestría", doctorado: "Doctorado (PhD)", posdoctorado: "Posdoctorado" };
export const TIPOS_PRODUCCION = { articulo: "Artículo científico", libro: "Libro", capitulo_libro: "Capítulo de libro", patente: "Patente", proyecto: "Proyecto de investigación", direccion_tesis: "Dirección de tesis" };
export async function exigirRol(...roles) {
    let destino = "/frontend/html/login.html";
    if (token()) {
        try {
            const usuario = await llamar("/auth/me");
            if (roles.includes(usuario.role)) return usuario;
            destino = PAGINA_DE_ROL[usuario.role];
        } catch (error) {
            if (token()) throw error;
        }
    }
    location.replace(destino);
    return new Promise(() => {});
}

export const iniciales = (p) => [p.first_name, p.last_name].map((n) => n.trim().charAt(0)).join("").toUpperCase();
export const urlFoto = (ruta) => API + ruta;
export const esc = (texto) => String(texto ?? "").replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
