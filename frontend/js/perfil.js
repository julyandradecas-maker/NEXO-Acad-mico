import { NIVELES_ACADEMICOS as NIVELES, TIPOS_MIEMBRO as TIPOS, TIPOS_PRODUCCION as PRODUCCION, esc, iniciales, llamar, token, urlFoto } from "./api.js";

const DOMINIO = { basico: "Básico", intermedio: "Intermedio", avanzado: "Avanzado", nativo: "Nativo" };
const REDES = [["orcid", "ORCID", "https://orcid.org/"], ["google_scholar", "Google Scholar"], ["scopus_id", "Scopus Author ID", "https://www.scopus.com/authid/detail.uri?authorId="], ["researchgate", "ResearchGate"], ["linkedin", "LinkedIn"]];
const ICONOS = {
    edificio: '<path d="M3 21h18M6 21V7l6-4 6 4v14M9 10h1M14 10h1M9 14h1M14 14h1M10 21v-3h4v3"/>',
    ubicacion: '<path d="M20 10c0 5-8 11-8 11S4 15 4 10a8 8 0 1 1 16 0Z"/><circle cx="12" cy="10" r="2.5"/>',
    persona: '<circle cx="12" cy="7" r="4"/><path d="M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2"/>',
    correo: '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/>',
};

const icono = (nombre) => `<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">${ICONOS[nombre]}</svg>`;
const enlace = (valor, base) => (/^https?:\/\//i.test(valor) ? valor : base ? base + valor : null);
const unir = (partes) => partes.filter(Boolean).map(esc).join(" · ");
const etiquetas = (items) => (items.length ? `<ul class="perfil_etiquetas">${items.map((t) => `<li>${esc(t)}</li>`).join("")}</ul>` : "");
const vinetas = (items) => (items.length ? `<ul class="perfil_lista">${items.map((t) => `<li>${esc(t)}</li>`).join("")}</ul>` : "");
const seccion = (titulo, contenido) => (contenido ? `<section class="perfil_seccion"><h2>${titulo}</h2>${contenido}</section>` : "");

function mostrar(p) {
    const nombre = `${p.first_name} ${p.last_name}`;
    document.title = `${nombre} | NEXO Académico`;

    const meta = [
        p.institution && `<li>${icono("edificio")}${esc(p.institution)}</li>`,
        (p.city || p.country) && `<li>${icono("ubicacion")}${esc([p.city, p.country].filter(Boolean).join(", "))}</li>`,
        `<li>${icono("persona")}${TIPOS[p.member_type]}</li>`,
    ].filter(Boolean).join("");

    const proyectos = p.publications.filter((x) => x.kind === "proyecto").length;

    const formacion = p.education.map((e) => `
        <li><strong>${esc(e.degree_title)}</strong><span>${unir([NIVELES[e.level], e.university, e.country, e.graduation_year])}</span></li>`).join("");

    const idiomas = p.languages.length ? `
        <div class="perfil_tabla">
            <table>
                <thead><tr><th scope="col">Idioma</th><th scope="col">Lectura</th><th scope="col">Escritura</th><th scope="col">Conversación</th></tr></thead>
                <tbody>${p.languages.map((l) => `<tr><th scope="row">${esc(l.language)}</th><td>${DOMINIO[l.reading]}</td><td>${DOMINIO[l.writing]}</td><td>${DOMINIO[l.speaking]}</td></tr>`).join("")}</tbody>
            </table>
        </div>` : "";

    const produccion = p.publications.map((x) => {
        const url = enlace(x.url || "");
        const titulo = url ? `<a href="${esc(url)}" target="_blank" rel="noopener">${esc(x.title)}</a>` : esc(x.title);
        return `<li><small>${PRODUCCION[x.kind]}</small><strong>${titulo}</strong><span>${unir([x.venue, x.year])}</span></li>`;
    }).join("");

    const redes = REDES.filter(([campo]) => p[campo]).map(([campo, etiqueta, base]) => {
        const url = enlace(p[campo], base);
        return url ? `<li><a href="${esc(url)}" target="_blank" rel="noopener">${etiqueta}</a></li>` : `<li>${etiqueta}: ${esc(p[campo])}</li>`;
    }).join("");

    const cuerpo = [
        seccion("Áreas de conocimiento", etiquetas([p.main_area?.name, ...p.subareas.map((a) => a.name)].filter(Boolean))),
        seccion("Palabras clave", etiquetas(p.keywords)),
        seccion("Líneas de investigación", vinetas(p.research_lines)),
        seccion("Competencias y certificaciones", vinetas(p.competencies)),
        seccion("Formación académica", formacion && `<ul class="perfil_items">${formacion}</ul>`),
        seccion("Idiomas", idiomas),
        seccion("Producción científica", produccion && `<ul class="perfil_items">${produccion}</ul>`),
        seccion("Redes académicas", redes && `<ul class="perfil_redes">${redes}</ul>`),
    ].join("");

    document.getElementById("perfil").innerHTML = `
        <section class="perfil_portada">
            <div class="perfil_cabecera">
                <div class="perfil_foto_marco">
                    <div class="perfil_foto">
                        ${p.photo_url ? `<img src="${urlFoto(p.photo_url)}" alt="Foto de ${esc(nombre)}">` : `<span aria-hidden="true">${esc(iniciales(p))}</span>`}
                    </div>
                </div>
                <div class="perfil_datos">
                    ${p.main_area ? `<p class="perfil_area">${esc(p.main_area.name)}</p>` : ""}
                    <h1>${esc(nombre)}</h1>
                    ${p.position ? `<p class="perfil_cargo">${esc(p.position)}</p>` : ""}
                    <ul class="perfil_meta">${meta}</ul>
                    <a class="perfil_boton" href="mailto:${esc(p.email)}">${icono("correo")} Contactar a ${esc(p.first_name)}</a>
                </div>
            </div>
        </section>

        <div class="perfil_contenido">
            <div class="perfil_principal">
                <section class="perfil_tarjeta perfil_sobre">
                    <h2 class="perfil_titulo">Sobre mí</h2>
                    ${p.bio
                        ? `<p class="perfil_bio">${esc(p.bio)}</p>`
                        : `<p class="perfil_bio perfil_bio_vacia">${esc(p.first_name)} todavía no ha escrito una descripción.</p>`}
                    <dl class="perfil_cifras">
                        <div><dt>Publicaciones</dt><dd>${p.publications.length - proyectos}</dd></div>
                        <div><dt>Proyectos</dt><dd>${proyectos}</dd></div>
                        <div><dt>Idiomas</dt><dd>${p.languages.length}</dd></div>
                    </dl>
                </section>
                ${cuerpo ? `<div class="perfil_tarjeta perfil_cuerpo">${cuerpo}</div>` : ""}
            </div>
        </div>`;
}

const id = new URLSearchParams(location.search).get("id");
try {
    if (!/^\d+$/.test(id ?? "")) throw new Error("Perfil no encontrado");
    let p;
    try {
        p = await llamar(`/directory/${id}`);
    } catch (error) {
        if (!token()) throw error;
        p = await llamar(`/applications/${id}`).catch(() => { throw error; });
    }
    mostrar(p);
    if (p.status !== "approved") {
        document.getElementById("perfil").insertAdjacentHTML("afterbegin", `
            <p class="perfil_aviso">Vista de revisión: este perfil todavía no está publicado en el directorio. <a href="/frontend/html/validador.html">Volver a las postulaciones</a></p>`);
    }
} catch (error) {
    document.getElementById("perfil").innerHTML = `
        <p class="perfil_vacio">${esc(error.message)}. <a href="/index.html#main_comunidad">Volver al directorio</a></p>`;
}
