/* formularios y sesion de moodsitto */
const paginaActual = window.location.pathname.split("/").pop() || "index.html";
// Cuidarme pertenece al mismo espacio autenticado que emociones, agenda y perfil.
const paginasPrivadas = ["dashboard.html", "agenda.html", "perfil.html", "trackingmazz0o.html", "bienestar.html"];

/* muestra mensajes en los formularios */
function mostrarMensaje(elemento, texto, esError = false) {
    if (!elemento) return;

    elemento.textContent = texto;
    elemento.classList.toggle("error", esError);
}

/* evita enviar un formulario dos veces */
async function conBotonOcupado(formulario, textoOcupado, tarea) {
    const boton = formulario.querySelector('button[type="submit"]');
    if (!boton || boton.disabled) return;

    const textoOriginal = boton.textContent;
    boton.disabled = true;
    boton.textContent = textoOcupado;

    try {
        await tarea();
    } finally {
        boton.disabled = false;
        boton.textContent = textoOriginal;
    }
}

function destinoTrasLogin() {
    const destino = new URLSearchParams(location.search).get("volver") || "";
    return [...paginasPrivadas, 'bienestar.html'].includes(destino.split("#")[0]) ? destino : "dashboard.html";
}

/* protege las paginas del usuario */
if (paginasPrivadas.includes(paginaActual) && !sesion.token()) {
    window.location.replace("login.html?volver=" + encodeURIComponent(paginaActual + location.hash));
}

/* iniciar sesion */
const formularioLogin = document.getElementById("login-form");

// Cualquier petición autenticada puede detectar una sesión vencida, no solo el perfil.
window.addEventListener('moodsitto:sesion-vencida', () => {
    if (paginasPrivadas.includes(paginaActual)) {
        location.replace('login.html?motivo=sesion&volver=' + encodeURIComponent(paginaActual + location.hash));
    }
});

if (formularioLogin) {
    const mensaje = document.getElementById("login-mensaje");
    if (new URLSearchParams(location.search).get('motivo') === 'sesion') {
        mostrarMensaje(mensaje, 'Tu sesión terminó. Inicia sesión para continuar.');
    }
    if (new URLSearchParams(location.search).get('motivo') === 'cuenta-creada') {
        mostrarMensaje(mensaje, sessionStorage.getItem('moodsitto_tratamiento_registro')
            ? 'Tu cuenta se creó. Inicia sesión para terminar de guardar la forma de trato elegida y abrir tu espacio.'
            : 'Tu cuenta se creó. Inicia sesión para abrir tu espacio.');
    }

    formularioLogin.addEventListener("submit", async (evento) => {
        evento.preventDefault();
        mostrarMensaje(mensaje, "");

        const identificador = formularioLogin.elements.namedItem("mail").value.trim();
        const contrasena = formularioLogin.elements.namedItem("passw").value;

        // La carga acompaña la autenticación real; se retira si falla y continúa en el marco.
        let carga=document.getElementById('carga-acceso');
        if(!carga){carga=document.createElement('div');carga.id='carga-acceso';carga.className='carga-acceso';carga.setAttribute('role','status');document.body.append(carga);}
        if(window.MoodsittoCarga)MoodsittoCarga.mostrar(carga);
        else{carga.textContent='Preparando tu espacio…';carga.hidden=false;}

        await conBotonOcupado(formularioLogin, "Ingresando…", async () => {
            try {
                await iniciarSesion(identificador, contrasena);
                window.location.assign(destinoTrasLogin());
            } catch (error) {
                if(window.MoodsittoCarga)MoodsittoCarga.ocultar(carga);else carga.hidden=true;
                mostrarMensaje(mensaje, error.message, true);
            }
        });
    });
}

/* registrar nuevo usuario */
const formularioRegistro = document.getElementById("registro-form");

if (formularioRegistro) {
    const mensaje = document.getElementById("registro-mensaje");

    formularioRegistro.addEventListener("submit", async (evento) => {
        evento.preventDefault();
        mostrarMensaje(mensaje, "");

        const f = formularioRegistro.elements;

        /* datos que necesita apicore */
        const datos = {
            Name: f.namedItem("name").value.trim(),
            PaternalSurname: f.namedItem("lastname1").value.trim(),
            MaternalSurname: f.namedItem("lastname2").value.trim(),
            BirthDate: f.namedItem("date_b").value,
            Phone: f.namedItem("phone").value.trim(),
            EmergencyPhone: f.namedItem("emer_phone").value.trim(),
            Email: f.namedItem("mail").value.trim(),
            Password: f.namedItem("passw").value,
            UserStatus: "Active"
        };

        /* quita los campos opcionales vacios */
        Object.keys(datos).forEach((campo) => {
            if (datos[campo] === "") delete datos[campo];
        });

        await conBotonOcupado(formularioRegistro, "Creando cuenta…", async () => {
            try {
                const creada=await api("POST", "/users", datos);
                // El enum pendiente se vincula al ID recién creado; nunca se guarda la contraseña.
                // Si falla el acceso o MongoDB, iniciar sesión permite reintentar sin crear otra cuenta.
                const tratamiento=f.namedItem('tratamiento')?.value||'sin_preferencia';
                if(tratamiento!=='sin_preferencia')sessionStorage.setItem('moodsitto_tratamiento_registro',JSON.stringify({userId:Number(creada.ID),tratamiento}));
                // La cuenta ya existe aunque falle el acceso posterior: evitar otro registro.
                try {
                    await iniciarSesion(datos.Email, datos.Password);
                    window.location.assign("dashboard.html");
                } catch {
                    window.location.assign('login.html?motivo=cuenta-creada');
                }
            } catch (error) {
                mostrarMensaje(mensaje, error.message, true);
            }
        });
    });
}

/* actualiza el menu cuando hay sesion */
const usuario = sesion.usuario();
const conSesion = Boolean(sesion.token() && usuario);

document.querySelectorAll("[data-sesion]").forEach(elemento => {
    elemento.hidden = (elemento.dataset.sesion === "activa") !== conSesion;
});

document.querySelector(".pie-arriba")?.addEventListener("click", evento => {
    evento.preventDefault();
    document.getElementById("arriba").focus({ preventScroll: true });
    window.scrollTo(0, 0);
});

if (conSesion && ["login.html", "registro.html"].includes(paginaActual)) {
    window.location.replace(destinoTrasLogin());
}

const botonSalir = document.getElementById("cerrar-sesion");
if (conSesion && botonSalir) {
    botonSalir.addEventListener("click", async () => {
        botonSalir.disabled = true;
        botonSalir.textContent = "Cerrando sesión…";
        try {
            await cerrarSesion();
        } catch (error) {
            /* la sesion local se borra aunque falle el servidor */
        }

        sessionStorage.removeItem("moodsitto_recordatorios_temporales");
        window.location.assign("index.html");
    });
}

/* muestra los datos del usuario en perfil */
function llenarPerfil(datos) {
    if (!datos || !document.getElementById("perfil-nombre")) return;

    const nombres = [datos.Name, datos.PaternalSurname, datos.MaternalSurname].filter(Boolean);
    const iniciales = document.getElementById("perfil-iniciales");
    if (nombres.length) {
        iniciales.removeAttribute("data-icono");
        iniciales.textContent = nombres.slice(0, 2).map(parte => Array.from(parte.trim())[0]).join("").toUpperCase();
    }
    const nacimiento = new Date(String(datos.BirthDate).slice(0, 10) + "T12:00:00");

    const campos = {
        "perfil-nombre": nombres.join(" ") || "Mi cuenta",
        "perfil-usuario": datos.Username || "",
        "perfil-correo": datos.Email || "",
        "perfil-telefono": datos.Phone || "",
        "perfil-emergencia": datos.EmergencyPhone || "",
        "perfil-nacimiento": Number.isFinite(nacimiento.getTime())
            ? nacimiento.toLocaleDateString("es-MX", { dateStyle: "long" })
            : ""
    };

    for (const id in campos) {
        const campo = document.getElementById(id);
        if (campo) campo.textContent = campos[id] || "Sin registrar";
    }
    document.querySelector(".datos-perfil").hidden = false;
    mostrarMensaje(document.getElementById("mensaje-conexion"), "");
}

/* comprueba que la sesion siga activa */
if (paginasPrivadas.includes(paginaActual) && sesion.token()) {
    (async () => {
        try {
            const id = idDelToken(sesion.token());
            const perfil = await api("GET", "/users/" + encodeURIComponent(id));

            if (!perfil?.data) throw new Error("No se pudo cargar el perfil.");
            sesion.guardar(sesion.token(), perfil.data);
            llenarPerfil(perfil.data);
        } catch (error) {
            if (error.status === 401 || !sesion.token()) {
                sesion.borrar();
                sessionStorage.removeItem("moodsitto_recordatorios_temporales");
                window.location.replace("login.html?volver=" + encodeURIComponent(paginaActual + location.hash));
            } else {
                const aviso = document.getElementById("mensaje-conexion");
                mostrarMensaje(aviso, error.message, true);
            }
        }
    })();
}
