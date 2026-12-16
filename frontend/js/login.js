import { PAGINA_DE_ROL, guardarToken, llamar } from "./api.js";

const form = document.querySelector(".login_form");
const mensaje = document.getElementById("login_mensaje");
const olvido = document.querySelector(".login_enlace");

olvido.addEventListener("click", () => {
    const ayuda = document.getElementById("login_olvido");
    ayuda.hidden = !ayuda.hidden;
    olvido.setAttribute("aria-expanded", String(!ayuda.hidden));
});

form.addEventListener("submit", async (evento) => {
    evento.preventDefault();
    mensaje.textContent = "";
    try {
        const { access_token } = await llamar("/auth/login", { method: "POST", body: new URLSearchParams(new FormData(form)) });
        guardarToken(access_token, form.recordar.checked);
        const { role } = await llamar("/auth/me");
        location.href = PAGINA_DE_ROL[role];
    } catch (error) {
        mensaje.textContent = error.message;
    }
});
