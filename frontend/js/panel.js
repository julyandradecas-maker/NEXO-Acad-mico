import { NIVELES_ACADEMICOS, TIPOS_PRODUCCION, cerrarSesion, esc, exigirRol, historial, iniciales, llamar, token, urlFoto } from "./api.js";

const ESTADOS = {
    draft: "Borrador · No visible en el directorio",
    submitted: "Pendiente de revisión · Aún no es visible en el directorio",
    changes_requested: "Requiere cambios · Aún no es visible en el directorio",
    rejected: "No aprobado · Aún no es visible en el directorio",
    approved: "Publicado · Visible en el directorio",
};
const PIE = {
    draft: "Un validador académico revisará tu perfil antes de publicarlo.",
    submitted: "Tu solicitud está en revisión. Te avisaremos aquí cuando el validador responda.",
    changes_requested: "Haz los ajustes que pidió el validador y vuelve a enviar.",
    rejected: "Puedes corregir tu perfil y enviarlo otra vez a revisión.",
    approved: "Tu perfil ya es público en el directorio. Si cambias algo, volverá a revisión y no se verá hasta que un validador lo apruebe.",
};
const OBLIGATORIOS = ["first_name", "institution", "country", "main_area_id"];

const $ = (selector) => document.querySelector(selector);
const boton = $(".panel_boton");
const mensaje = $("#panel_mensaje");
const form = $("#panel_form");
const formEditar = $("#panel_editar_form");
const mensajeEditar = $("#panel_editar_mensaje");
const listaIdiomas = $("#panel_idiomas_lista");
const formIdioma = $("#panel_idioma_form");
const mensajeIdiomas = $("#panel_idiomas_mensaje");
const NIVELES = [["basico", "Básico"], ["intermedio", "Intermedio"], ["avanzado", "Avanzado"], ["nativo", "Nativo"]];
const HABILIDADES = [["reading", "Lectura"], ["writing", "Escritura"], ["speaking", "Conversación"]];
const JSON_HEADERS = { "Content-Type": "application/json" };
const TEXTOS_PERFIL = ["position", "institution", "country", "city", "bio", "orcid", "google_scholar", "scopus_id", "researchgate", "linkedin"];
const LISTAS_PERFIL = ["keywords", "research_lines", "competencies"];
const lineas = (texto) => texto.split("\n").map((t) => t.trim()).filter(Boolean);
const detalle = (partes) => partes.filter(Boolean).map(esc).join(" · ");
let perfil;
let areas = [];

function mostrarIdiomas(idiomas) {
    listaIdiomas.innerHTML = idiomas.length
        ? idiomas.map((l) => `
            <li data-id="${l.id}">
                <strong>${esc(l.language)}</strong>
                ${HABILIDADES.map(([campo, texto]) => `
                    <label>${texto}
                        <select name="${campo}" aria-label="${texto} de ${esc(l.language)}">
                            ${NIVELES.map(([valor, nombre]) => `<option value="${valor}"${valor === l[campo] ? " selected" : ""}>${nombre}</option>`).join("")}
                        </select>
                    </label>`).join("")}
                <button type="button" class="panel_idioma_quitar">Quitar<span class="panel_oculto"> ${esc(l.language)}</span></button>
            </li>`).join("")
        : `<li class="panel_idiomas_vacio">Todavía no agregaste idiomas.</li>`;
}
const guardarPerfil = (cambios) => llamar("/profiles/me", {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ...perfil, subarea_ids: perfil.subareas.map((a) => a.id), ...cambios }),
});
const refrescarSiPublicado = async () => {
    if (perfil.status === "approved") mostrar(await llamar("/profiles/me"));
};

function mostrarSubareas(areaId, elegidas = []) {
    const subareas = areas.filter((a) => a.parent_id === areaId);
    $("#editar_subareas").innerHTML = subareas.length
        ? subareas.map((a) => `<label class="panel_check"><input type="checkbox" name="subarea" value="${a.id}"${elegidas.includes(a.id) ? " checked" : ""}> ${esc(a.name)}</label>`).join("")
        : `<p class="panel_ayuda">${areaId ? "Esta área todavía no tiene subáreas en el catálogo." : "Elige primero un área principal."}</p>`;
}

function llenarEdicion(p) {
    formEditar.first_name.value = p.first_name;
    formEditar.last_name.value = p.last_name;
    if (p.country && ![...formEditar.country.options].some((o) => o.value === p.country)) formEditar.country.add(new Option(p.country));
    for (const campo of TEXTOS_PERFIL) formEditar[campo].value = p[campo] ?? "";
    for (const campo of LISTAS_PERFIL) formEditar[campo].value = p[campo].join("\n");
    formEditar.main_area_id.value = p.main_area_id ?? "";
    mostrarSubareas(p.main_area_id, p.subareas.map((a) => a.id));
}

function coleccion({ clave, ruta, form: formulario, nombre, describir, vacio }) {
    const lista = formulario.parentElement.querySelector(".panel_registros");
    const avisos = formulario.querySelector(".panel_mensaje");
    const titulo = formulario.querySelector("h3");
    const enviar = formulario.querySelector("button[type=submit]");
    const cancelar = formulario.querySelector(".panel_cancelar");
    const textos = [titulo.textContent, enviar.textContent];
    let editando = null;

    const modo = (item) => {
        editando = item ? item.id : null;
        titulo.textContent = item ? `Editar: ${nombre(item)}` : textos[0];
        enviar.textContent = item ? "Guardar cambios" : textos[1];
        cancelar.hidden = !item;
        if (!item) formulario.reset();
    };

    const pintar = () => {
        lista.innerHTML = perfil[clave].length
            ? perfil[clave].map((x) => `
                <li data-id="${x.id}">
                    <div>${describir(x)}</div>
                    <button type="button" class="panel_item_editar">Editar<span class="panel_oculto"> ${esc(nombre(x))}</span></button>
                    <button type="button" class="panel_idioma_quitar">Quitar<span class="panel_oculto"> ${esc(nombre(x))}</span></button>
                </li>`).join("")
            : `<li class="panel_registros_vacio">${vacio}</li>`;
    };

    formulario.addEventListener("submit", async (evento) => {
        evento.preventDefault();
        const datos = {};
        for (const [campo, valor] of new FormData(formulario)) datos[campo] = valor.trim() || null;
        avisos.textContent = "";
        try {
            const guardado = await llamar(editando ? `${ruta}/${editando}` : ruta, {
                method: editando ? "PUT" : "POST",
                headers: JSON_HEADERS,
                body: JSON.stringify(datos),
            });
            perfil[clave] = editando ? perfil[clave].map((x) => (x.id === guardado.id ? guardado : x)) : [...perfil[clave], guardado];
            modo(null);
            pintar();
            await refrescarSiPublicado();
        } catch (error) {
            avisos.textContent = error.message;
        }
    });

    cancelar.addEventListener("click", () => modo(null));

    lista.addEventListener("click", async (evento) => {
        const fila = evento.target.closest("li[data-id]");
        if (!fila) return;
        const id = Number(fila.dataset.id);
        if (evento.target.closest(".panel_item_editar")) {
            const item = perfil[clave].find((x) => x.id === id);
            for (const campo of formulario.elements) if (campo.name) campo.value = item[campo.name] ?? "";
            modo(item);
            formulario.elements[0].focus();
        } else if (evento.target.closest(".panel_idioma_quitar")) {
            avisos.textContent = "";
            try {
                await llamar(`${ruta}/${id}`, { method: "DELETE" });
                perfil[clave] = perfil[clave].filter((x) => x.id !== id);
                if (editando === id) modo(null);
                pintar();
                await refrescarSiPublicado();
            } catch (error) {
                avisos.textContent = error.message;
            }
        }
    });

    return pintar;
}

const formFormacion = $("#panel_formacion_form");
const pintarFormacion = coleccion({
    clave: "education",
    ruta: "/profiles/me/education",
    form: formFormacion,
    nombre: (e) => e.degree_title,
    describir: (e) => `<strong>${esc(e.degree_title)}</strong><span>${detalle([NIVELES_ACADEMICOS[e.level], e.university, e.country, e.graduation_year, e.knowledge_area])}</span>`,
    vacio: "Todavía no agregaste títulos.",
});

const pintarProduccion = coleccion({
    clave: "publications",
    ruta: "/profiles/me/publications",
    form: $("#panel_produccion_form"),
    nombre: (x) => x.title,
    describir: (x) => `<small>${TIPOS_PRODUCCION[x.kind]}</small><strong>${esc(x.title)}</strong><span>${detalle([x.venue, x.year])}</span>`,
    vacio: "Todavía no agregaste producción científica.",
});

async function mostrarHistorial(p) {
    const eventos = await llamar(`/applications/${p.id}/history`).catch(() => []);
    $("#panel_historial").innerHTML = historial(eventos);
    $("#panel_historial_bloque").hidden = !eventos.length;
    const ultimo = eventos.at(-1);
    const caja = $("#panel_comentario");
    caja.hidden = !((p.status === "changes_requested" || p.status === "rejected") && ultimo?.comment);
    if (!caja.hidden) caja.querySelector("p").textContent = ultimo.comment;
}

function mostrar(p) {
    perfil = p;
    const nombre = `${p.first_name} ${p.last_name}`;
    $(".panel_iniciales").textContent = iniciales(p);
    $(".panel_usuario_nombre").textContent = nombre;
    $(".panel_intro h1").textContent = `Hola, ${p.first_name}.`;

    $(".panel_estado").dataset.estado = p.status;
    $("#panel_estado_texto").textContent = ESTADOS[p.status];

    for (const li of document.querySelectorAll(".panel_requisitos li")) {
        const listo = Boolean(p[li.dataset.campo]);
        li.className = listo ? "panel_listo" : "panel_pendiente";
        li.querySelector(".panel_oculto").textContent = listo ? "Completo:" : "Pendiente:";
    }

    boton.hidden = p.status === "approved" || p.status === "submitted";
    $(".panel_pie p").textContent = PIE[p.status];
    mostrarHistorial(p);
    for (const control of form.querySelectorAll(".panel_campo [name]")) {
        control.disabled = Boolean(p[control.name]);
        control.closest(".panel_campo").hidden = control.disabled;
    }
    form.hidden = OBLIGATORIOS.every((campo) => p[campo]);
    $("#panel_ver").hidden = p.status !== "approved";
    $("#panel_quitar").hidden = p.status !== "approved";
    $("#panel_ver").href = `/frontend/html/perfil.html?id=${p.id}`;

    $(".panel_avatar").innerHTML = p.photo_url ? `<img src="${urlFoto(p.photo_url)}" alt="">` : esc(iniciales(p));
    $("#panel_foto_texto").textContent = p.photo_url ? "Cambiar foto" : "Añadir foto";
    $(".panel_resumen_nombre").textContent = nombre;
    $(".panel_resumen_cargo").textContent = p.position || "Sin cargo registrado";
    $(".panel_resumen_bio").textContent = p.bio ?? "";
    $(".panel_resumen_bio").hidden = !p.bio;
    $("#panel_resumen_lugar").textContent = [p.institution, p.country].filter(Boolean).join(" · ");
    $(".panel_resumen_institucion").hidden = !p.institution && !p.country;
    $(".panel_etiquetas").innerHTML = p.main_area ? `<li>${esc(p.main_area.name)}</li>` : "";
    mostrarIdiomas(p.languages);
    pintarFormacion();
    pintarProduccion();
}

form.addEventListener("submit", async (evento) => {
    evento.preventDefault();
    boton.disabled = true;
    mensaje.textContent = "";
    try {
        const faltantes = Object.fromEntries(new FormData(form));
        if (Object.keys(faltantes).length) await guardarPerfil(faltantes);
        mostrar(await llamar("/applications", { method: "POST" }));
    } catch (error) {
        mensaje.textContent = error.message;
    } finally {
        boton.disabled = false;
    }
});

$("#panel_quitar").addEventListener("click", async () => {
    if (!confirm("¿Quitar tu perfil del directorio? Dejará de ser visible y, para volver, tendrás que enviarlo otra vez a revisión.")) return;
    mensaje.textContent = "";
    try {
        mostrar(await llamar("/profiles/me/unpublish", { method: "POST" }));
    } catch (error) {
        mensaje.textContent = error.message;
    }
});

const inputFoto = $(".panel_foto input");
inputFoto.addEventListener("change", async () => {
    const archivo = inputFoto.files[0];
    if (!archivo) return;
    const datos = new FormData();
    datos.append("file", archivo);
    $("#panel_foto_mensaje").textContent = "";
    try {
        mostrar(await llamar("/profiles/me/photo", { method: "POST", body: datos }));
    } catch (error) {
        $("#panel_foto_mensaje").textContent = error.message;
    }
    inputFoto.value = "";
});

formEditar.addEventListener("submit", async (evento) => {
    evento.preventDefault();
    const guardar = formEditar.querySelector("button");
    guardar.disabled = true;
    mensajeEditar.textContent = "";
    mensajeEditar.classList.remove("panel_mensaje_ok");
    try {
        const cambios = {
            first_name: formEditar.first_name.value.trim(),
            last_name: formEditar.last_name.value.trim(),
            main_area_id: Number(formEditar.main_area_id.value) || null,
            subarea_ids: [...formEditar.querySelectorAll("[name=subarea]:checked")].map((c) => Number(c.value)),
        };
        for (const campo of TEXTOS_PERFIL) cambios[campo] = formEditar[campo].value.trim() || null;
        for (const campo of LISTAS_PERFIL) cambios[campo] = lineas(formEditar[campo].value);
        const estaba = perfil.status;
        const p = await guardarPerfil(cambios);
        mostrar(p);
        llenarEdicion(p);
        mensajeEditar.classList.add("panel_mensaje_ok");
        mensajeEditar.textContent = estaba === "approved" && p.status === "submitted"
            ? "Cambios guardados. Tu perfil volvió a revisión y no se verá hasta que lo aprueben."
            : "Cambios guardados.";
    } catch (error) {
        mensajeEditar.textContent = error.message;
    } finally {
        guardar.disabled = false;
    }
});

formIdioma.addEventListener("submit", async (evento) => {
    evento.preventDefault();
    const datos = Object.fromEntries(new FormData(formIdioma));
    const nombre = datos.language.trim();
    datos.language = nombre.charAt(0).toUpperCase() + nombre.slice(1);
    if (perfil.languages.some((l) => l.language.toLowerCase() === datos.language.toLowerCase())) {
        mensajeIdiomas.textContent = `${datos.language} ya está en tu lista. Cambia sus niveles arriba.`;
        return;
    }
    mensajeIdiomas.textContent = "";
    try {
        const nuevo = await llamar("/profiles/me/languages", { method: "POST", headers: JSON_HEADERS, body: JSON.stringify(datos) });
        perfil.languages = [...perfil.languages, nuevo];
        mostrarIdiomas(perfil.languages);
        formIdioma.reset();
        await refrescarSiPublicado();
    } catch (error) {
        mensajeIdiomas.textContent = error.message;
    }
});
listaIdiomas.addEventListener("change", async (evento) => {
    const fila = evento.target.closest("li[data-id]");
    const datos = { language: fila.querySelector("strong").textContent };
    for (const [campo] of HABILIDADES) datos[campo] = fila.querySelector(`[name=${campo}]`).value;
    mensajeIdiomas.textContent = "";
    try {
        const actualizado = await llamar(`/profiles/me/languages/${fila.dataset.id}`, { method: "PUT", headers: JSON_HEADERS, body: JSON.stringify(datos) });
        perfil.languages = perfil.languages.map((l) => (l.id === actualizado.id ? actualizado : l));
        await refrescarSiPublicado();
    } catch (error) {
        mensajeIdiomas.textContent = error.message;
        mostrarIdiomas(perfil.languages);
    }
});

listaIdiomas.addEventListener("click", async (evento) => {
    const quitar = evento.target.closest(".panel_idioma_quitar");
    if (!quitar) return;
    const id = Number(quitar.closest("li").dataset.id);
    mensajeIdiomas.textContent = "";
    try {
        await llamar(`/profiles/me/languages/${id}`, { method: "DELETE" });
        perfil.languages = perfil.languages.filter((l) => l.id !== id);
        mostrarIdiomas(perfil.languages);
        formIdioma.language.focus();
        await refrescarSiPublicado();
    } catch (error) {
        mensajeIdiomas.textContent = error.message;
    }
});

formEditar.main_area_id.addEventListener("change", () => mostrarSubareas(Number(formEditar.main_area_id.value) || null));

$(".panel_salir").addEventListener("click", cerrarSesion);

try {
    await exigirRol("member");
    areas = await llamar("/catalogs/knowledge-areas");
    for (const area of areas.filter((a) => a.parent_id === null)) {
        form.main_area_id.add(new Option(area.name, area.id));
        formEditar.main_area_id.add(new Option(area.name, area.id));
    }
    formEditar.country.innerHTML = formFormacion.country.innerHTML = form.country.innerHTML;
    const p = await llamar("/profiles/me");
    mostrar(p);
    llenarEdicion(p);
} catch (error) {
    if (!token()) location.replace("/frontend/html/login.html");
    mensaje.textContent = error.message;
}
