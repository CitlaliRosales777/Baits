/* Recuperación pública: el token vive solo en memoria y nunca en storage ni en la URL de la API. */
(() => {
    'use strict';
    const form = document.querySelector('#recuperar-form, #restablecer-form');
    if (!form) return;
    const reset = form.id === 'restablecer-form';
    const mensaje = document.querySelector('#recuperacion-mensaje');
    const submit = form.querySelector('[type="submit"]');
    let token = '';
    if (reset) {
        token = new URLSearchParams(location.hash.slice(1)).get('token') || '';
        // El fragmento no llega al servidor y se retira antes de cualquier petición de la página.
        history.replaceState(null, '', location.pathname);
        if (!/^[a-f0-9]{64}$/.test(token)) {
            form.hidden = true;
            mensaje.textContent = 'Este enlace no es válido. Solicita uno nuevo para cambiar tu contraseña.';
            mensaje.classList.add('error');
        }
        const password = form.querySelector('#contrasena');
        const confirmation = form.querySelector('#confirmacion');
        const comparar = () => confirmation.setCustomValidity(password.value === confirmation.value ? '' : 'Las contraseñas no coinciden.');
        password.addEventListener('input', comparar);
        confirmation.addEventListener('input', comparar);
    }
    form.addEventListener('submit', async event => {
        event.preventDefault();
        if (!form.reportValidity() || submit.disabled) return;
        submit.disabled = true;
        form.setAttribute('aria-busy', 'true');
        mensaje.textContent = reset ? 'Guardando tu nueva contraseña…' : 'Procesando tu solicitud…';
        mensaje.classList.remove('error');
        try {
            // Petición pública explícita: nunca se adjunta una sesión que pudiera estar abierta.
            const response = await fetch(API_URL + (reset ? '/auth/reset-password' : '/auth/forgot-password'), {
                method: 'POST', credentials: 'omit', cache: 'no-store', referrerPolicy: 'no-referrer',
                headers: { 'Content-Type': 'application/json' }, signal: AbortSignal.timeout(15000),
                body: JSON.stringify(reset ? { Token: token, Password: form.querySelector('#contrasena').value } : { Email: form.querySelector('#correo').value.trim() })
            });
            const data = await response.json();
            if (!response.ok) throw new Error(response.status === 503 ? 'La recuperación no está disponible temporalmente. Inténtalo más tarde.' : response.status === 429 ? 'Has realizado varios intentos. Espera unos minutos antes de volver a intentarlo.' : (data.error || 'No pudimos completar la solicitud. Inténtalo de nuevo.'));
            mensaje.textContent = reset ? 'Tu contraseña ya está actualizada. Por seguridad, cerramos las sesiones anteriores. Puedes iniciar sesión de nuevo.' : 'Si existe una cuenta activa con ese correo, recibirás un enlace que dura 15 minutos. Revisa también tu carpeta de spam. Si solicitaste varios, usa el más reciente.';
            if (reset) {
                token = '';
                sesion.borrar();
                form.reset();
                form.hidden = true;
            } else {
                submit.textContent = 'Solicitar otro enlace';
            }
            mensaje.tabIndex = -1;
            mensaje.focus();
        } catch (error) {
            mensaje.textContent = error.name === 'TimeoutError' || error.name === 'TypeError' ? 'No pudimos conectar. Conservamos tus datos para que puedas volver a intentarlo.' : error.message;
            mensaje.classList.add('error');
        } finally {
            submit.disabled = false;
            form.removeAttribute('aria-busy');
        }
    });
})();
