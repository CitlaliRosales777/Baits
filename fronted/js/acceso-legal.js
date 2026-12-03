/* Mejoras compartidas: se cargan antes de auth.js/main.js para validar antes de enviar. */
(() => {
    "use strict";
    const form = document.querySelector('#login-form, #registro-form');
    if (!form) return;
    const registro = form.id === 'registro-form';
    const password = form.querySelector('input[type="password"]');

    /* Cada contraseña tiene un control independiente, accesible por teclado. */
    function agregarVisibilidad(input) {
        const grupo = document.createElement('div');
        grupo.className = 'clave-control';
        input.before(grupo);
        grupo.append(input);
        const boton = document.createElement('button');
        boton.type = 'button';
        boton.className = 'clave-mostrar';
        boton.textContent = 'Mostrar';
        boton.setAttribute('aria-controls', input.id);
        boton.setAttribute('aria-label', 'Mostrar ' + (input.name === 'confirmacion' ? 'confirmación de contraseña' : 'contraseña'));
        boton.setAttribute('aria-pressed', 'false');
        boton.addEventListener('click', () => {
            const visible = input.type === 'password';
            input.type = visible ? 'text' : 'password';
            boton.textContent = visible ? 'Ocultar' : 'Mostrar';
            boton.setAttribute('aria-pressed', String(visible));
            boton.setAttribute('aria-label', (visible ? 'Ocultar ' : 'Mostrar ') + (input.name === 'confirmacion' ? 'confirmación de contraseña' : 'contraseña'));
        });
        grupo.append(boton);
        /* Al salir de la pestaña se vuelve a ocultar el contenido sensible. */
        document.addEventListener('visibilitychange', () => {
            if (document.hidden && input.type === 'text') boton.click();
        });
    }

    if (registro && password) {
        password.minLength = 8;
        password.autocomplete = 'new-password';
        const ayuda = document.createElement('p');
        ayuda.id = 'clave-ayuda';
        ayuda.className = 'ayuda-campo';
        ayuda.textContent = 'Usa al menos 8 caracteres. Puedes pegar una contraseña de tu gestor.';
        password.setAttribute('aria-describedby', ayuda.id);
        password.after(ayuda);
        const etiqueta = document.createElement('label');
        etiqueta.htmlFor = 'confirmacion';
        etiqueta.textContent = 'Confirmar contraseña';
        const confirmar = document.createElement('input');
        confirmar.type = 'password';
        confirmar.id = 'confirmacion';
        confirmar.name = 'confirmacion';
        confirmar.required = true;
        confirmar.autocomplete = 'new-password';
        ayuda.after(etiqueta, confirmar);
        const verificar = () => confirmar.setCustomValidity(confirmar.value !== password.value ? 'Las contraseñas no coinciden.' : '');
        confirmar.addEventListener('input', verificar);
        password.addEventListener('input', verificar);

        /* Los documentos se ofrecen antes de crear la cuenta; no se finge consentimiento legal. */
        const aviso = document.createElement('p');
        aviso.className = 'aviso-registro';
        aviso.innerHTML = 'Antes de crear tu cuenta, consulta el <a href="privacidad.html">aviso de privacidad</a> y los <a href="terminos.html">términos de uso</a>. Versión de demostración.';
        form.querySelector('button[type="submit"]').before(aviso);
    }
    form.querySelectorAll('input[type="password"]').forEach(agregarVisibilidad);

    if (!registro) {
        /* No se muestra una recuperación ficticia: la API aún no ofrece ese flujo. */
        const ayuda = document.createElement('details');
        ayuda.className = 'ayuda-acceso';
        ayuda.innerHTML = '<summary>¿Olvidaste tu contraseña?</summary><p>La recuperación automática aún no está disponible en esta demostración. No envíes tu contraseña por correo. Consulta <a href="contacto.html">contacto y soporte</a>.</p>';
        form.after(ayuda);
    }

    /* Validación junto a cada campo, conservando todos los valores ante errores. */
    form.noValidate = true;
    const instrucciones = document.createElement('p');
    instrucciones.className = 'ayuda-campo';
    instrucciones.textContent = 'Los campos marcados con * son obligatorios.';
    form.prepend(instrucciones);
    const campos = [...form.querySelectorAll('input')];
    campos.forEach((campo, indice) => {
        if (campo.required) {
            const label = form.querySelector('label[for="' + campo.id + '"]');
            if (label) label.append(' *');
        }
        const error = document.createElement('p');
        error.id = 'error-campo-' + indice;
        error.className = 'error-campo';
        error.hidden = true;
        const ancla = campo.closest('.clave-control') || campo;
        ancla.after(error);
        campo.setAttribute('aria-describedby', [campo.getAttribute('aria-describedby'), error.id].filter(Boolean).join(' '));
        const validar = () => {
            const invalido = !campo.validity.valid;
            campo.setAttribute('aria-invalid', String(invalido));
            error.textContent = invalido ? (campo.validity.valueMissing ? 'Completa este campo.' : campo.validationMessage) : '';
            error.hidden = !invalido;
            return !invalido;
        };
        campo.addEventListener('blur', validar);
        campo.addEventListener('input', () => { if (campo.getAttribute('aria-invalid') === 'true') validar(); });
        campo._validarAcceso = validar;
    });
    let enviando = false;
    form.addEventListener('submit', evento => {
        const validos = campos.map(campo => campo._validarAcceso());
        if (enviando || validos.includes(false)) {
            evento.preventDefault();
            evento.stopImmediatePropagation();
            if (!enviando) {
                const primero = campos[validos.indexOf(false)];
                const detalle = primero.closest('details');
                if (detalle) detalle.open = true;
                primero.focus();
            }
            return;
        }
        enviando = true;
        form.setAttribute('aria-busy', 'true');
        /* El controlador existente restaura el botón al terminar la solicitud. */
        const boton = form.querySelector('button[type="submit"]');
        const observador = new MutationObserver(() => {
            if (!boton.disabled) {
                enviando = false;
                form.removeAttribute('aria-busy');
                observador.disconnect();
            }
        });
        observador.observe(boton, { attributes: true, attributeFilter: ['disabled'] });
        // Las ramas de maqueta no hacen solicitudes ni deshabilitan el botón.
        queueMicrotask(() => {
            if (!boton.disabled) {
                enviando = false;
                form.removeAttribute('aria-busy');
                observador.disconnect();
            }
        });
    }, true);
})();
