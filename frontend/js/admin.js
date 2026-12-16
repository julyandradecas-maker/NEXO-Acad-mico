import { ESTADOS_PERFIL, EVENTOS_SOLICITUD, NIVELES_ACADEMICOS, NOMBRE_DE_ROL, TIPOS_MIEMBRO, TIPOS_PRODUCCION, cerrarSesion, esc, exigirRol, fecha, llamar } from "./api.js";

const JSON_HEADERS = { "Content-Type": "application/json" };
const REPORTES = [
    ["users_by_role", "Usuarios por rol", NOMBRE_DE_ROL],
    ["profiles_by_status", "Perfiles por estado", ESTADOS_PERFIL],
    ["approved_by_main_area", "Publicados por área"],
    ["approved_by_country", "Publicados por país"],
    ["approved_by_institution", "Publicados por institución"],
    ["approved_by_member_type", "Publicados por tipo de miembro", TIPOS_MIEMBRO],
    ["education_by_level", "Formación por nivel", NIVELES_ACADEMICOS],
    ["publications_by_kind", "Producción por tipo", TIPOS_PRODUCCION],
];
const ACCIONES_AUDITORIA = { create: "Creó", update: "Modificó", delete: "Eliminó", reset_password: "Asignó contraseña nueva", ...EVENTOS_SOLICITUD };
const ENTIDADES = { user: "Usuario", profile: "Perfil", education: "Formación", languages: "Idioma", publications: "Producción", knowledge_area: "Área" };
const $ = (selector) => document.querySelector(selector);
const formUsuario = $("#admin_usuario_form");
const formArea = $("#admin_area_form");
const tablaUsuarios = $("#admin_usuarios");
const listaAreas = $("#admin_areas");
const filtroPerfiles = $("#admin_perfiles_estado");
let yo;
let areas = [];
let correos = {};

function avisar(elemento, texto, ok = false) {
    elemento.classList.toggle("panel_mensaje_ok", ok);
    elemento.textContent = texto;
}

async function cargarReportes() {
    const datos = await llamar("/admin/reports");
    $("#admin_reportes").innerHTML = REPORTES.map(([clave, titulo, nombres = {}]) => {
        const filas = Object.entries(datos[clave]).sort((a, b) => b[1] - a[1]);
        return `
            <article class="gestion_reporte">
                <h3>${titulo}</h3>
                ${filas.length
                    ? `<ul>${filas.map(([valor, n]) => `<li><span>${esc(nombres[valor] ?? valor)}</span><strong>${n}</strong></li>`).join("")}</ul>`
                    : `<p class="gestion_vacio">Sin datos todavía.</p>`}
            </article>`;
    }).join("");
}

async function cargarPerfiles() {
    $("#admin_perfiles_mensaje").textContent = "";
    try {
        const perfiles = await llamar(`/applications?status_=${filtroPerfiles.value}`);
        const revisable = filtroPerfiles.value === "submitted" || filtroPerfiles.value === "approved";
        $("#admin_perfiles").innerHTML = perfiles.length
            ? perfiles.map((p) => `
                <li>
                    <div>
                        <strong>${esc(p.first_name)} ${esc(p.last_name)}</strong>
                        <span>${[p.institution, p.email, `Actualizado el ${fecha(p.updated_at)}`].filter(Boolean).map(esc).join(" · ")}</span>
                    </div>
                    <a class="gestion_mini" href="/frontend/html/perfil.html?id=${p.id}">Ver perfil<span class="panel_oculto"> de ${esc(p.first_name)}</span></a>
                    ${revisable ? `<a class="gestion_mini" href="/frontend/html/validador.html?id=${p.id}">Revisar<span class="panel_oculto"> a ${esc(p.first_name)}</span></a>` : ""}
                </li>`).join("")
            : `<li class="panel_registros_vacio">No hay perfiles en este estado.</li>`;
    } catch (error) {
        $("#admin_perfiles_mensaje").textContent = error.message;
    }
}

async function cargarAuditoria() {
    const registros = await llamar("/admin/audit?limit=30");
    $("#admin_auditoria").innerHTML = registros.map((r) => `
        <tr>
            <td>${fecha(r.created_at, true)}</td>
            <td>${esc(correos[r.user_id] ?? (r.user_id ? `#${r.user_id}` : "—"))}</td>
            <td>${esc(ACCIONES_AUDITORIA[r.action] ?? r.action)}</td>
            <td>${esc(ENTIDADES[r.entity] ?? r.entity)}${r.entity_id ? ` #${r.entity_id}` : ""}${r.detail ? `<br><small>${esc(r.detail)}</small>` : ""}</td>
        </tr>`).join("");
}

async function cargarUsuarios() {
    const usuarios = await llamar("/admin/users");
    correos = Object.fromEntries(usuarios.map((u) => [u.id, u.email]));
    tablaUsuarios.innerHTML = usuarios.map((u) => {
        const propio = u.id === yo.id ? " disabled" : "";
        return `
            <tr data-id="${u.id}">
                <td>${esc(u.email)}${propio ? " <small>(tu cuenta)</small>" : ""}</td>
                <td><select name="role" aria-label="Rol de ${esc(u.email)}"${propio}>
                    ${Object.entries(NOMBRE_DE_ROL).map(([valor, nombre]) => `<option value="${valor}"${valor === u.role ? " selected" : ""}>${nombre}</option>`).join("")}
                </select></td>
                <td><input type="checkbox" name="is_active" aria-label="Cuenta activa de ${esc(u.email)}"${u.is_active ? " checked" : ""}${propio}></td>
                <td>${fecha(u.created_at)}</td>
                <td><button type="button" class="gestion_mini" data-accion="clave" aria-expanded="false">Cambiar<span class="panel_oculto"> contraseña de ${esc(u.email)}</span></button></td>
            </tr>`;
    }).join("");
}

async function cargarAreas() {
    areas = await llamar("/catalogs/knowledge-areas");
    const principales = areas.filter((a) => a.parent_id === null);
    const fila = (a) => `
        <div class="gestion_fila" data-id="${a.id}">
            <span>${esc(a.name)}</span>
            <button type="button" class="gestion_mini" data-accion="renombrar">Renombrar<span class="panel_oculto"> ${esc(a.name)}</span></button>
            <button type="button" class="gestion_mini gestion_mini_quitar" data-accion="eliminar">Eliminar<span class="panel_oculto"> ${esc(a.name)}</span></button>
        </div>`;
    listaAreas.innerHTML = principales.map((p) => {
        const subareas = areas.filter((a) => a.parent_id === p.id);
        return `
            <article class="gestion_area">
                ${fila(p)}
                <ul>${subareas.length ? subareas.map((s) => `<li>${fila(s)}</li>`).join("") : `<li class="gestion_vacio">Sin subáreas.</li>`}</ul>
            </article>`;
    }).join("");

    const padre = $("#area_padre");
    const elegido = padre.value;
    padre.innerHTML = `<option value="">Ninguna: es un área principal</option>`
        + principales.map((a) => `<option value="${a.id}">${esc(a.name)}</option>`).join("");
    if (principales.some((a) => String(a.id) === elegido)) padre.value = elegido;
}

function ajustarCamposDeMiembro() {
    const miembro = formUsuario.role.value === "member";
    for (const campo of formUsuario.querySelectorAll("[data-miembro]")) {
        campo.hidden = !miembro;
        for (const control of campo.querySelectorAll("input, select")) control.disabled = !miembro;
    }
}

formUsuario.role.addEventListener("change", ajustarCamposDeMiembro);

formUsuario.addEventListener("submit", async (evento) => {
    evento.preventDefault();
    const mensaje = $("#admin_usuario_mensaje");
    const boton = formUsuario.querySelector("button");
    boton.disabled = true;
    avisar(mensaje, "");
    try {
        const datos = Object.fromEntries(new FormData(formUsuario));
        const creado = await llamar("/admin/users", { method: "POST", headers: JSON_HEADERS, body: JSON.stringify(datos) });
        formUsuario.reset();
        ajustarCamposDeMiembro();
        avisar(mensaje, `Cuenta creada: ${creado.email} (${NOMBRE_DE_ROL[creado.role]}).`, true);
        await Promise.all([cargarUsuarios(), cargarReportes()]);
        cargarAuditoria();
    } catch (error) {
        avisar(mensaje, error.message);
    } finally {
        boton.disabled = false;
    }
});

tablaUsuarios.addEventListener("change", async (evento) => {
    const control = evento.target;
    if (control.name !== "role" && control.name !== "is_active") return;
    const fila = control.closest("tr");
    const mensaje = $("#admin_usuarios_mensaje");
    const cambio = control.name === "role" ? { role: control.value } : { is_active: control.checked };
    avisar(mensaje, "");
    try {
        const u = await llamar(`/admin/users/${fila.dataset.id}`, { method: "PATCH", headers: JSON_HEADERS, body: JSON.stringify(cambio) });
        avisar(mensaje, `${u.email}: ${NOMBRE_DE_ROL[u.role]}, cuenta ${u.is_active ? "activa" : "desactivada"}.`, true);
        cargarReportes();
        cargarAuditoria();
    } catch (error) {
        avisar(mensaje, error.message);
        await cargarUsuarios();
    }
});
function cerrarClave() {
    const abierta = tablaUsuarios.querySelector(".gestion_fila_clave");
    if (!abierta) return null;
    const boton = abierta.previousElementSibling.querySelector("[data-accion=clave]");
    boton.setAttribute("aria-expanded", "false");
    abierta.remove();
    return boton;
}

tablaUsuarios.addEventListener("click", (evento) => {
    if (evento.target.closest("[data-accion=cancelar_clave]")) return cerrarClave()?.focus();
    const boton = evento.target.closest("[data-accion=clave]");
    if (!boton) return;
    const estabaAbierta = boton.getAttribute("aria-expanded") === "true";
    cerrarClave();
    if (estabaAbierta) return;
    const fila = boton.closest("tr");
    const propia = Number(fila.dataset.id) === yo.id;
    fila.insertAdjacentHTML("afterend", `
        <tr class="gestion_fila_clave">
            <td colspan="5">
                <form class="gestion_clave" data-id="${fila.dataset.id}">
                    <div class="panel_campo">
                        <label for="clave_nueva">Nueva contraseña para ${esc(correos[fila.dataset.id])}</label>
                        <input type="password" id="clave_nueva" name="password" minlength="8" maxlength="72" autocomplete="new-password" required>
                    </div>
                    <button type="submit" class="panel_boton">Guardar</button>
                    <button type="button" class="gestion_mini" data-accion="cancelar_clave">Cancelar</button>
                    <small>Entre 8 y 72 caracteres. ${propia ? "Al guardar tendrás que volver a iniciar sesión." : "Entrégasela por un medio privado; sus sesiones abiertas se cerrarán."}</small>
                    <p class="panel_mensaje" role="alert"></p>
                </form>
            </td>
        </tr>`);
    boton.setAttribute("aria-expanded", "true");
    $("#clave_nueva").focus();
});

tablaUsuarios.addEventListener("keydown", (evento) => {
    if (evento.key === "Escape" && evento.target.closest(".gestion_fila_clave")) cerrarClave()?.focus();
});

tablaUsuarios.addEventListener("submit", async (evento) => {
    evento.preventDefault();
    const form = evento.target;
    const guardar = form.querySelector("[type=submit]");
    const correo = correos[form.dataset.id];
    guardar.disabled = true;
    try {
        await llamar(`/admin/users/${form.dataset.id}/password`, { method: "POST", headers: JSON_HEADERS, body: JSON.stringify({ password: form.password.value }) });
        if (Number(form.dataset.id) === yo.id) {
            cerrarSesion();
            return location.assign("/frontend/html/login.html");
        }
        cerrarClave()?.focus();
        avisar($("#admin_usuarios_mensaje"), `${correo} ya puede entrar con su nueva contraseña.`, true);
        cargarAuditoria();
    } catch (error) {
        avisar(form.querySelector(".panel_mensaje"), error.message);
        guardar.disabled = false;
    }
});

formArea.addEventListener("submit", async (evento) => {
    evento.preventDefault();
    const mensaje = $("#admin_areas_mensaje");
    const nombre = $("#area_nombre");
    avisar(mensaje, "");
    try {
        const nueva = await llamar("/catalogs/knowledge-areas", {
            method: "POST",
            headers: JSON_HEADERS,
            body: JSON.stringify({ name: nombre.value.trim(), parent_id: Number($("#area_padre").value) || null }),
        });
        nombre.value = "";
        await cargarAreas();
        cargarAuditoria();
        avisar(mensaje, `Se agregó «${nueva.name}».`, true);
    } catch (error) {
        avisar(mensaje, error.message);
    }
});

listaAreas.addEventListener("click", async (evento) => {
    const boton = evento.target.closest("button[data-accion]");
    if (!boton) return;
    const area = areas.find((a) => a.id === Number(boton.closest("[data-id]").dataset.id));
    const mensaje = $("#admin_areas_mensaje");
    avisar(mensaje, "");
    try {
        if (boton.dataset.accion === "renombrar") {
            const nombre = prompt(`Nuevo nombre para «${area.name}»:`, area.name)?.trim();
            if (!nombre || nombre === area.name) return;
            await llamar(`/catalogs/knowledge-areas/${area.id}`, { method: "PUT", headers: JSON_HEADERS, body: JSON.stringify({ name: nombre, parent_id: area.parent_id }) });
            avisar(mensaje, `«${area.name}» ahora se llama «${nombre}».`, true);
        } else {
            if (!confirm(`¿Eliminar «${area.name}» del catálogo?`)) return;
            await llamar(`/catalogs/knowledge-areas/${area.id}`, { method: "DELETE" });
            avisar(mensaje, `Se eliminó «${area.name}».`, true);
        }
        await cargarAreas();
        cargarAuditoria();
    } catch (error) {
        avisar(mensaje, error.message);
    }
});

filtroPerfiles.addEventListener("change", cargarPerfiles);
$(".panel_salir").addEventListener("click", cerrarSesion);

try {
    yo = await exigirRol("admin");
    $(".panel_iniciales").textContent = yo.email.charAt(0).toUpperCase();
    $(".panel_usuario_nombre").textContent = NOMBRE_DE_ROL[yo.role];
    await Promise.all([cargarReportes(), cargarUsuarios(), cargarAreas(), cargarPerfiles()]);
    await cargarAuditoria();
} catch (error) {
    $("#admin_mensaje").textContent = error.message;
}
