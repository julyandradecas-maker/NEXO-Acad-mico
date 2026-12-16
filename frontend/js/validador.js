import { ESTADOS_PERFIL, NOMBRE_DE_ROL, TIPOS_MIEMBRO, cerrarSesion, esc, exigirRol, fecha, historial, llamar } from "./api.js";

const REDES = [["orcid", "ORCID"], ["google_scholar", "Google Scholar"], ["scopus_id", "Scopus"], ["researchgate", "ResearchGate"], ["linkedin", "LinkedIn"]];
const $ = (selector) => document.querySelector(selector);
const unir = (partes) => partes.filter(Boolean).map(esc).join(" · ");
const lista = $("#validador_lista");
const filtro = $("#validador_estado");
const avisos = $("#validador_avisos");
const revision = $("#validador_revision");
const formRevision = $("#revision_form");
const mensajeRevision = $("#revision_mensaje");
let abierta = null;

async function cargarLista() {
    $("#validador_mensaje").textContent = "";
    try {
        const perfiles = await llamar(`/applications?status_=${filtro.value}`);
        lista.innerHTML = perfiles.length
            ? perfiles.map((p) => `
                <li data-id="${p.id}">
                    <div>
                        <strong>${esc(p.first_name)} ${esc(p.last_name)}</strong>
                        <span>${unir([p.institution, p.main_area?.name, `Actualizado el ${fecha(p.updated_at)}`])}</span>
                    </div>
                    <button type="button" class="gestion_mini">Revisar<span class="panel_oculto"> a ${esc(p.first_name)} ${esc(p.last_name)}</span></button>
                </li>`).join("")
            : `<li class="panel_registros_vacio">No hay solicitudes en este estado.</li>`;
    } catch (error) {
        $("#validador_mensaje").textContent = error.message;
    }
}

async function cargarAvisos() {
    $("#avisos_mensaje").textContent = "";
    try {
        const nuevos = await llamar("/notifications?unread_only=true");
        avisos.innerHTML = nuevos.length
            ? nuevos.map((n) => `
                <li data-id="${n.id}">
                    <span>${esc(n.message)}</span>
                    <small>${fecha(n.created_at)}</small>
                    <button type="button">Marcar como leído</button>
                </li>`).join("")
            : `<li class="gestion_vacio">No tienes avisos nuevos.</li>`;
    } catch (error) {
        $("#avisos_mensaje").textContent = error.message;
    }
}

async function abrir(id) {
    const [p, eventos] = await Promise.all([llamar(`/applications/${id}`), llamar(`/applications/${id}/history`)]);
    abierta = p;
    $("#revision_titulo").textContent = `${p.first_name} ${p.last_name}`;
    revision.querySelector(".panel_estado").dataset.estado = p.status;
    $("#revision_estado").textContent = ESTADOS_PERFIL[p.status];
    const datos = [
        ["Correo", p.email],
        ["Tipo de miembro", TIPOS_MIEMBRO[p.member_type]],
        ["Institución", p.institution],
        ["Cargo", p.position],
        ["Ubicación", [p.city, p.country].filter(Boolean).join(", ")],
        ["Área principal", p.main_area?.name],
        ["Subáreas", p.subareas.map((a) => a.name).join(", ")],
        ["Formación académica", p.education.length ? `${p.education.length} título(s)` : ""],
        ["Producción científica", p.publications.length ? `${p.publications.length} registro(s)` : ""],
        ["Idiomas", p.languages.map((l) => l.language).join(", ")],
        ["Redes académicas", REDES.filter(([campo]) => p[campo]).map(([, nombre]) => nombre).join(", ")],
    ];
    $("#revision_datos").innerHTML = datos.map(([etiqueta, valor]) => `
        <dt>${etiqueta}</dt><dd>${valor ? esc(valor) : '<span class="gestion_falta">Sin dato</span>'}</dd>`).join("");
    $("#revision_ver").href = `/frontend/html/perfil.html?id=${p.id}`;
    $("#revision_historial").innerHTML = historial(eventos);
    formRevision.reset();
    formRevision.hidden = p.status !== "submitted" && p.status !== "approved";
    formRevision.querySelector("[value=approve]").hidden = p.status === "approved";
    $("#revision_publicado").hidden = p.status !== "approved";
    revision.hidden = false;
}

async function abrirYMostrar(id) {
    mensajeRevision.textContent = "";
    try {
        await abrir(id);
        $("#revision_titulo").focus({ preventScroll: true });
        revision.scrollIntoView({ behavior: "smooth" });
    } catch (error) {
        $("#validador_mensaje").textContent = error.message;
    }
}

lista.addEventListener("click", (evento) => {
    const fila = evento.target.closest("li[data-id]");
    if (fila && evento.target.closest("button")) abrirYMostrar(Number(fila.dataset.id));
});

formRevision.addEventListener("submit", async (evento) => {
    evento.preventDefault();
    const action = evento.submitter.value;
    const nombre = `${abierta.first_name} ${abierta.last_name}`;
    if (action === "reject" && !confirm(`¿Rechazar la postulación de ${nombre}?`)) return;
    const botones = formRevision.querySelectorAll("button");
    for (const b of botones) b.disabled = true;
    mensajeRevision.textContent = "";
    mensajeRevision.classList.remove("panel_mensaje_ok");
    try {
        const p = await llamar(`/applications/${abierta.id}/review`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ action, comment: formRevision.comment.value.trim() || null }),
        });
        await abrir(p.id);
        mensajeRevision.classList.add("panel_mensaje_ok");
        mensajeRevision.textContent = `Listo: la postulación de ${nombre} quedó como «${ESTADOS_PERFIL[p.status]}» y se le avisó.`;
        cargarLista();
    } catch (error) {
        mensajeRevision.textContent = error.message;
    } finally {
        for (const b of botones) b.disabled = false;
    }
});

avisos.addEventListener("click", async (evento) => {
    const fila = evento.target.closest("li[data-id]");
    if (!fila || !evento.target.closest("button")) return;
    try {
        await llamar(`/notifications/${fila.dataset.id}/read`, { method: "POST" });
        await cargarAvisos();
    } catch (error) {
        $("#avisos_mensaje").textContent = error.message;
    }
});

filtro.addEventListener("change", cargarLista);
$(".panel_salir").addEventListener("click", cerrarSesion);

try {
    const usuario = await exigirRol("validator", "admin");
    $(".panel_iniciales").textContent = usuario.email.charAt(0).toUpperCase();
    $(".panel_usuario_nombre").textContent = NOMBRE_DE_ROL[usuario.role];
    $("#gestion_admin").hidden = usuario.role !== "admin";
    await Promise.all([cargarLista(), cargarAvisos()]);
    const pedido = new URLSearchParams(location.search).get("id");
    if (/^\d+$/.test(pedido ?? "")) await abrirYMostrar(Number(pedido));
} catch (error) {
    $("#validador_mensaje").textContent = error.message;
}
