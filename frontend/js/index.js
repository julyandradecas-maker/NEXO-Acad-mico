import { NOMBRE_DE_ROL, PAGINA_DE_ROL, esc, iniciales, llamar, token, urlFoto } from "./api.js";

const ICONO_INSTITUCION = `<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><rect x="4" y="2" width="16" height="20" rx="2"/><path d="M9 22v-4h6v4"/><path d="M8 6h.01M12 6h.01M16 6h.01M8 10h.01M12 10h.01M16 10h.01M8 14h.01M12 14h.01M16 14h.01"/></svg>`;
const ICONO_IDIOMAS = `<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><circle cx="12" cy="12" r="10"/><path d="M2 12h20"/><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/></svg>`;

const tarjeta = (p) => `
    <article class="tarjeta">
        <div class="tarjeta_foto">
            ${p.photo_url ? `<img src="${urlFoto(p.photo_url)}" alt="">` : `<span aria-hidden="true">${esc(iniciales(p))}</span>`}
        </div>
        <div class="tarjeta_cuerpo">
            <div class="tarjeta_fila">
                <p class="tarjeta_area">${esc(p.main_area)}</p>
                <span class="tarjeta_flecha" aria-hidden="true">→</span>
            </div>
            <h2 class="tarjeta_nombre"><a href="/frontend/html/perfil.html?id=${p.id}">${esc(p.first_name)} ${esc(p.last_name)}</a></h2>
            <p class="tarjeta_cargo">${esc(p.position)}</p>
            <p class="tarjeta_institucion">${ICONO_INSTITUCION}${esc(p.institution)}</p>
            ${p.languages.length ? `<p class="tarjeta_idiomas">${ICONO_IDIOMAS}<span class="tarjeta_oculto">Idiomas:</span> ${p.languages.map(esc).join(" · ")}</p>` : ""}
            <ul class="tarjeta_etiquetas">${p.keywords.slice(0, 2).map((k) => `<li>${esc(k)}</li>`).join("")}</ul>
        </div>
    </article>`;

if (token()) {
    try {
        const usuario = await llamar("/auth/me");
        const p = usuario.role === "member" ? await llamar("/profiles/me") : null;
        const enlace = document.querySelector(".navegador_login");
        enlace.href = PAGINA_DE_ROL[usuario.role];
        enlace.className = "navegador_usuario";
        enlace.innerHTML = `<span class="navegador_iniciales" aria-hidden="true">${esc(p ? iniciales(p) : usuario.email.charAt(0).toUpperCase())}</span>${esc(p ? p.first_name : NOMBRE_DE_ROL[usuario.role])}`;
    } catch {
    }
}

llamar("/directory/stats").then((c) => {
    const cifras = document.querySelectorAll(".estadistica_numero");
    [c.profiles, c.institutions, c.countries].forEach((n, i) => { cifras[i].textContent = n.toLocaleString("es"); });
}).catch(() => document.querySelector(".estadisticas").remove());  // sin datos, mejor no mostrar la franja vacía

const contenedor = document.getElementById("comunidad_perfiles");
const buscador = document.querySelector(".pagina_principal_buscador");
const pie = document.querySelector(".comunidad_mas");
const contador = pie.querySelector("span");
const botonMas = pie.querySelector("button");
const POR_PAGINA = 12;
let filtros = new URLSearchParams();
let pagina = 1;
async function buscar(siguiente = false) {
    if (!siguiente) filtros = new URLSearchParams([...new FormData(buscador)].filter(([, valor]) => valor.trim()));
    const numero = siguiente ? pagina + 1 : 1;
    botonMas.disabled = true;
    try {
        const { items, total } = await llamar(`/directory?${new URLSearchParams([...filtros, ["size", POR_PAGINA], ["page", numero]])}`);
        pagina = numero;
        if (siguiente) contenedor.insertAdjacentHTML("beforeend", items.map(tarjeta).join(""));
        else contenedor.innerHTML = items.length
            ? items.map(tarjeta).join("")
            : `<p class="comunidad_vacio">${filtros.size ? "No encontramos profesionales con esa búsqueda." : "Aún no hay perfiles publicados."}</p>`;
        const vistos = Math.min(pagina * POR_PAGINA, total);
        contador.textContent = `Mostrando ${vistos} de ${total} ${total === 1 ? "perfil" : "perfiles"}`;
        pie.hidden = !total;
        botonMas.hidden = vistos >= total;
    } catch (error) {
        if (siguiente) {
            contador.textContent = error.message;
        } else {
            contenedor.innerHTML = `<p class="comunidad_vacio">${esc(error.message)}</p>`;
            pie.hidden = true;
        }
    } finally {
        botonMas.disabled = false;
    }
}

botonMas.addEventListener("click", () => buscar(true));

let areas = [];
function actualizarSubareas() {
    const elegida = Number(buscador.area_id.value);
    const subareas = areas.filter((a) => a.parent_id === elegida);
    const select = buscador.subarea_id;
    select.length = 1;
    select.options[0].text = !elegida ? "Elige primero un área" : subareas.length ? "Cualquier subárea" : "Esta área no tiene subáreas";
    for (const area of subareas) select.add(new Option(area.name, area.id));
    select.disabled = !subareas.length;
}

buscador.addEventListener("submit", (evento) => {
    evento.preventDefault();
    buscar();
});

buscador.area_id.addEventListener("change", actualizarSubareas);

buscador.querySelector(".buscador_limpiar").addEventListener("click", () => {
    buscador.reset();
    actualizarSubareas();
    buscar();
});

try {
    areas = await llamar("/catalogs/knowledge-areas");
    for (const area of areas.filter((a) => a.parent_id === null)) {
        buscador.area_id.add(new Option(area.name, area.id));
    }
} catch {
}
await buscar();
