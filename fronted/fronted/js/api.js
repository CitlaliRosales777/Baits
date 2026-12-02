/* conexion con la api de moodsitto */
// Desarrollo local conserva el puerto de APIcore. Producción usa /api bajo HTTPS.
// El despliegue puede sobrescribir la ruta con meta[name="moodsitto-api"].
const apiConfigurada = document.querySelector('meta[name="moodsitto-api"]')?.content;
const esDesarrollo = ['localhost', '127.0.0.1', '[::1]'].includes(location.hostname);
const API_URL = (apiConfigurada || (esDesarrollo ? `${location.protocol}//${location.hostname}:8000` : '/api')).replace(/\/$/, '');

/* mensajes de error */
const ERRORES = {
    "Invalid credentials": "Correo o contraseña incorrectos.",
    "Email already exists": "Ya existe una cuenta con ese correo.",
    "Username already exists": "Ese nombre de usuario ya está en uso.",
    "Email is not a valid email address": "El correo no es válido.",
    "Phone must contain only digits, spaces, +, - or ()": "El teléfono contiene caracteres no permitidos.",
    "EmergencyPhone must contain only digits, spaces, +, - or ()": "El teléfono de emergencia contiene caracteres no permitidos.",
    "BirthDate must be a date like 2026-01-31": "La fecha de nacimiento no es válida.",
    "Name must be 45 chars max": "El nombre no puede superar 45 caracteres.",
    "PaternalSurname must be 25 chars max": "El apellido paterno no puede superar 25 caracteres.",
    "MaternalSurname must be 25 chars max": "El apellido materno no puede superar 25 caracteres.",
    "Database unavailable": "La base de datos no está disponible."
};

/* traduce los mensajes de la api */
function traducirError(mensaje, estado) {
    if (ERRORES[mensaje]) return ERRORES[mensaje];
    if (estado === 401) return "Tu sesión venció o tus datos son incorrectos.";
    if (estado === 429) return "Demasiados intentos. Intenta más tarde.";
    if (estado >= 500) return "El servidor no está disponible.";
    return typeof mensaje === "string" ? mensaje : "Ocurrió un error inesperado.";
}

/* datos de la sesion */
// Guarda esta sesión por separado para evitar reutilizar el token de la otra API.
const claveSesion = "moodsitto_apicore";
const sesion = {
    token() {
        return sessionStorage.getItem(claveSesion + "_token");
    },

    usuario() {
        try {
            return JSON.parse(sessionStorage.getItem(claveSesion + "_usuario") || "null");
        } catch (error) {
            return null;
        }
    },

    guardar(token, usuario) {
        sessionStorage.setItem(claveSesion + "_token", token);
        sessionStorage.setItem(claveSesion + "_usuario", JSON.stringify(usuario));
    },

    borrar() {
        sessionStorage.removeItem(claveSesion + "_token");
        sessionStorage.removeItem(claveSesion + "_usuario");
        localStorage.removeItem(claveSesion + "_token");
        localStorage.removeItem(claveSesion + "_usuario");
        // El marco borra el chat y detiene el audio antes de abandonar una vista autenticada.
        if(window.parent!==window && window.parent.MoodsittoShell)window.parent.MoodsittoShell.clearSession();
    }
};
// Retira las credenciales persistentes de versiones antiguas; se requiere un nuevo acceso.
localStorage.removeItem(claveSesion + '_token');
localStorage.removeItem(claveSesion + '_usuario');

/* envia solicitudes al servidor */
async function api(metodo, ruta, datos, signal) {
    const opciones = {
        method: metodo,
        headers: {},
        cache: "no-store",
        signal: signal || AbortSignal.timeout(12000)
    };

    const token = sesion.token();

    if (token) {
        opciones.headers["Authorization"] = "Bearer " + token;
    }

    if (datos !== undefined) {
        opciones.headers["Content-Type"] = "application/json";
        opciones.body = JSON.stringify(datos);
    }

    let respuesta;

    try {
        respuesta = await fetch(API_URL + ruta, opciones);
    } catch (causa) {
        const error = new Error(causa.name === 'TimeoutError' || causa.name === 'AbortError'
            ? 'La solicitud tardó demasiado. Conservamos tus datos; vuelve a intentar.'
            : 'No pudimos conectar con el servicio. Revisa tu conexión y vuelve a intentar.');
        error.status = 0;
        throw error;
    }

    const cuerpo = respuesta.status === 204
        ? null
        : await respuesta.json().catch(() => null);

    if (!respuesta.ok) {
        if (respuesta.status === 401 && ruta !== "/auth/login") {
            sesion.borrar();
            window.dispatchEvent(new Event('moodsitto:sesion-vencida'));
        }

        const error = new Error(traducirError(cuerpo?.error, respuesta.status));
        error.status = respuesta.status;
        throw error;
    }

    if (respuesta.status !== 204 && cuerpo === null) {
        const error = new Error('El servicio devolvió una respuesta incompleta. Vuelve a intentar.');
        error.status = 502;
        throw error;
    }
    return cuerpo;
}

/* obtiene el id del usuario desde el token */
function idDelToken(token) {
    try {
        const parte = token.split(".")[1]
            .replace(/-/g, "+")
            .replace(/_/g, "/");

        const contenido = JSON.parse(
            atob(parte.padEnd(Math.ceil(parte.length / 4) * 4, "="))
        );

        if (!contenido.sub) {
            throw new Error("Token sin usuario");
        }

        return contenido.sub;
    } catch (error) {
        throw new Error("No se pudo leer la sesión.");
    }
}

/* APIcore acepta un correo o un nombre de usuario en el mismo campo. */
async function iniciarSesion(identificador, contrasena) {
    const login = await api("POST", "/auth/login", {
        Username: identificador,
        Password: contrasena
    });

    const token = login?.data?.token;

    if (!token) {
        throw new Error("El servidor no devolvió una sesión válida.");
    }

    try {
        sesion.guardar(token, null);

        const id = idDelToken(token);
        const perfil = await api("GET", "/users/" + encodeURIComponent(id));

        if (!perfil?.data) {
            throw new Error("No se pudieron obtener tus datos.");
        }

        // Completa la preferencia del registro antes de abrir el primer chat, con el token de su dueño.
        let pendiente;
        try{pendiente=JSON.parse(sessionStorage.getItem('moodsitto_tratamiento_registro')||'null');}
        catch{sessionStorage.removeItem('moodsitto_tratamiento_registro');}
        if(pendiente&&Number(pendiente.userId)===Number(id)&&['femenino','masculino','neutro'].includes(pendiente.tratamiento)){
            await api('PUT','/tablero/bienestar/tratamiento',{tratamiento:pendiente.tratamiento});
            sessionStorage.removeItem('moodsitto_tratamiento_registro');
        }
        sesion.guardar(token, perfil.data);
        return perfil.data;
    } catch (error) {
        sesion.borrar();
        throw error;
    }
}

/* cierra la sesion */
async function cerrarSesion() {
    try {
        await api("POST", "/auth/logout");
    } finally {
        sesion.borrar();
    }
}
