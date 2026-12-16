import { guardarToken, llamar, token } from "./api.js";
if (token()) location.replace("/frontend/html/panel.html");

const form = document.getElementById("registro_form");
const mensaje = document.getElementById("registro_mensaje");
const boton = form.querySelector("button[type=submit]");
let cuentaCreada = false;

form.addEventListener("submit", async (evento) => {
    evento.preventDefault();
    boton.disabled = true;
    mensaje.textContent = "";
    const datos = {
        first_name: form.first_name.value,
        last_name: form.last_name.value,
        member_type: form.member_type.value,
    };
    try {
        if (!cuentaCreada) {
            const { access_token } = await llamar("/auth/register", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ ...datos, email: form.email.value, password: form.password.value }),
            });
            guardarToken(access_token, false);
            cuentaCreada = true;
        }

        await llamar("/profiles/me", {
            method: "PUT",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                ...datos,
                position: form.position.value || null,
                bio: form.bio.value.trim() || null,
                institution: form.institution.value,
                country: form.country.value,
                main_area_id: Number(form.main_area.value),
            }),
        });

        const foto = form.elements.foto.files[0];
        if (foto) {
            const archivo = new FormData();
            archivo.append("file", foto);
            await llamar("/profiles/me/photo", { method: "POST", body: archivo });
        }

        location.href = "/frontend/html/panel.html";
    } catch (error) {
        mensaje.textContent = error.message;
        boton.disabled = false;
    }
});
try {
    for (const area of await llamar("/catalogs/knowledge-areas?only_main=true")) {
        form.main_area.add(new Option(area.name, area.id));
    }
} catch (error) {
    mensaje.textContent = error.message;
}
