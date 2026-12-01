/* Navegación, accesibilidad y perfil compartidos. Sin datos de ejemplo ni HTML de usuario. */
(() => {
    'use strict';
    const pagina = location.pathname.split('/').pop();
    const privada = ['dashboard.html', 'agenda.html', 'trackingmazz0o.html', 'perfil.html'].includes(pagina) || (pagina === 'bienestar.html' && Boolean(sesion.token()));
    const header = document.querySelector('.encabezado');
    const movimientoReducido = localStorage.getItem('moodsitto_movimiento') === 'reducido';
    document.documentElement.classList.toggle('movimiento-reducido', movimientoReducido);

    // El estado de red informa sin sustituir la confirmación del servidor.
    const red = document.createElement('div');
    red.className = 'estado-red';
    red.setAttribute('role', 'status');
    red.textContent = 'Sin conexión. Conservamos lo que estás escribiendo; vuelve a guardar cuando recuperes la conexión.';
    header?.after(red);
    const actualizarRed = () => red.classList.toggle('visible', !navigator.onLine);
    addEventListener('online', actualizarRed);
    addEventListener('offline', actualizarRed);
    actualizarRed();

    if (pagina === 'bienestar.html' && !privada) {
        // Las herramientas de autocuidado también están disponibles sin crear una cuenta.
        const menu=header.querySelector('nav');
        menu.className='nav-publica';
        menu.replaceChildren(...[['index.html','Inicio'],['login.html','Iniciar sesión'],['registro.html','Crear cuenta']].map(([href,texto])=>{
            const enlace=document.createElement('a');enlace.href=href;enlace.textContent=texto;return enlace;
        }));
    }
    if (privada) {
        document.body.classList.add('app-shell');
        const menu = header.querySelector('.menu-principal');
        // Etiqueta breve en móvil sin cambiar el nombre accesible del destino.
        const diario=menu.querySelector('[href="trackingmazz0o.html"]');
        if(diario){
            diario.setAttribute('aria-label','Mis emociones');
            diario.replaceChildren(...[['nav-label-largo','Mis emociones'],['nav-label-corto','Emociones']].map(([clase,texto])=>{
                const etiqueta=document.createElement('span');etiqueta.className=clase;etiqueta.textContent=texto;etiqueta.setAttribute('aria-hidden','true');return etiqueta;
            }));
        }
        const agenda = document.createElement('a');
        agenda.href = 'agenda.html';
        agenda.className = 'menu-enlace';
        agenda.dataset.icono = 'calendario';
        agenda.textContent = 'Mi agenda';
        menu.children[1]?.after(agenda);
        const bienestar = document.createElement('a');
        bienestar.href = 'bienestar.html';
        bienestar.className = 'menu-enlace';
        bienestar.dataset.icono = 'cuidar';
        bienestar.textContent = 'Cuidarme';
        if (pagina === 'bienestar.html') bienestar.setAttribute('aria-current', 'page');
        agenda.before(bienestar);
        // Un único destino activo, con rutas distintas para inicio y agenda.
        menu.querySelectorAll('a').forEach(enlace => {
            const actual = enlace.getAttribute('href') === pagina;
            enlace.classList.toggle('activo', actual);
            if (actual) enlace.setAttribute('aria-current', 'page');
            else enlace.removeAttribute('aria-current');
        });
        // Conserva enlaces antiguos sin volver a mezclar ambas pantallas.
        if (pagina === 'dashboard.html' && location.hash === '#agenda') location.replace('agenda.html');
        const usuario = sesion.usuario();
        const identidad = document.createElement('a');
        identidad.className = 'sesion-identidad';
        identidad.href = 'perfil.html';
        identidad.setAttribute('aria-label', 'Abrir mi perfil');
        const iniciales = document.createElement('span');
        iniciales.setAttribute('aria-hidden', 'true');
        iniciales.textContent = [usuario?.Name, usuario?.PaternalSurname].filter(Boolean).map(n => Array.from(n.trim())[0]).join('').toUpperCase() || 'M';
        const nombre = document.createElement('small');
        nombre.textContent = usuario?.Name || 'Mi cuenta';
        identidad.append(iniciales, nombre);
        header.append(identidad);
        const pie = document.createElement('a');
        pie.className = 'nav-pie';
        pie.href = 'contacto.html';
        pie.textContent = 'Ayuda y privacidad';
        header.append(pie);
    }

    // Los formularios de acceso conservan un contexto legible, sin interrumpir el registro.
    if (document.body.classList.contains('pagina-acceso')) {
        const contexto = document.createElement('aside');
        contexto.className = 'acceso-contexto';
        contexto.innerHTML = '<h2>Haz espacio para lo que sientes.</h2><p>Un lugar para poner en palabras tus emociones y organizar tu día, a tu ritmo.</p><img src="img/cuaderno-moodsitto.webp" alt="" width="960" height="1200">';
        document.querySelector('.pagina-formulario')?.prepend(contexto);
    }

    // Confirmación nativa de dialog: Escape cancela y el foco vuelve al control de origen.
    window.confirmarProducto = (titulo, descripcion) => new Promise(resolve => {
        const origen = document.activeElement;
        const dialogo = document.createElement('dialog');
        dialogo.className = 'confirmacion-producto';
        dialogo.setAttribute('aria-labelledby', 'confirmacion-titulo');
        dialogo.setAttribute('aria-describedby', 'confirmacion-descripcion');
        dialogo.innerHTML = '<h2 id="confirmacion-titulo"></h2><p id="confirmacion-descripcion"></p><form method="dialog" class="acciones-confirmacion"><button class="boton boton-secundario" value="cancelar" autofocus>Cancelar</button><button class="boton boton-peligro" value="eliminar">Eliminar</button></form>';
        dialogo.querySelector('h2').textContent = titulo;
        dialogo.querySelector('p').textContent = descripcion;
        dialogo.addEventListener('close', () => {
            const aceptado = dialogo.returnValue === 'eliminar';
            dialogo.remove();
            origen?.focus();
            resolve(aceptado);
        }, { once: true });
        document.body.append(dialogo);
        dialogo.showModal();
    });

    const form = document.getElementById('editar-perfil');
    if (!form) return;
    const botonEditar = document.getElementById('abrir-edicion-perfil');
    const mensaje = document.getElementById('estado-perfil');
    const botonGuardar = form.querySelector('[type="submit"]');
    const botonCancelar = document.getElementById('cancelar-edicion-perfil');
    const campos = ['Name', 'PaternalSurname', 'MaternalSurname', 'Phone', 'EmergencyPhone'];
    botonEditar.addEventListener('click', () => {
        const datos = sesion.usuario() || {};
        campos.forEach(campo => { form.elements.namedItem(campo).value = datos[campo] || ''; });
        form.hidden = false;
        document.querySelector('.datos-perfil').hidden = true;
        botonEditar.hidden = true;
        mensaje.textContent = '';
        form.elements.namedItem('Name').focus();
    });
    botonCancelar.addEventListener('click', () => {
        form.hidden = true;
        document.querySelector('.datos-perfil').hidden = false;
        botonEditar.hidden = false;
        botonEditar.focus();
    });
    form.addEventListener('submit', async evento => {
        evento.preventDefault();
        if (botonGuardar.disabled) return;
        const datos = Object.fromEntries(campos.map(campo => [campo, form.elements.namedItem(campo).value.trim()]));
        if (!datos.Name || !datos.PaternalSurname) {
            mensaje.textContent = 'Completa tu nombre y apellido paterno.';
            return;
        }
        botonGuardar.disabled = botonCancelar.disabled = true;
        botonGuardar.textContent = 'Guardando…';
        mensaje.textContent = '';
        form.setAttribute('aria-busy', 'true');
        try {
            const id = encodeURIComponent(idDelToken(sesion.token()));
            await api('PATCH', '/users/' + id, datos);
            const respuesta = await api('GET', '/users/' + id);
            if (!respuesta?.data) throw new Error('No pudimos confirmar los datos actualizados. Vuelve a consultar tu perfil.');
            sesion.guardar(sesion.token(), respuesta.data);
            llenarPerfil(respuesta.data);
            form.hidden = true;
            botonEditar.hidden = false;
            mensaje.textContent = 'Tus datos se actualizaron.';
            botonEditar.focus();
        } catch (error) {
            mensaje.textContent = error.message;
        } finally {
            botonGuardar.disabled = botonCancelar.disabled = false;
            botonGuardar.textContent = 'Guardar cambios';
            form.removeAttribute('aria-busy');
        }
    });
    const movimiento = document.getElementById('preferencia-movimiento');
    movimiento.checked = movimientoReducido;
    movimiento.addEventListener('change', () => {
        localStorage.setItem('moodsitto_movimiento', movimiento.checked ? 'reducido' : 'sistema');
        document.documentElement.classList.toggle('movimiento-reducido', movimiento.checked);
        document.getElementById('estado-preferencias').textContent = 'Preferencia guardada en este navegador.';
    });
})();
