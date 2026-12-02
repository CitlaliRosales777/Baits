/* Navegación interna aislada: cambia la vista, conserva URL, historial y reproductor. */
(() => {
    'use strict';
    const paginas = new Set(['dashboard.html','agenda.html','trackingmazz0o.html','perfil.html','bienestar.html','index.html','privacidad.html','terminos.html','contacto.html','login.html','registro.html','recuperar.html','restablecer.html']);
    const frame = document.getElementById('moodsitto-vista');
    const loading = document.getElementById('cargando-espacio');
    const audio = window.MoodsittoAudio;
    function rutaPermitida(ruta) {
        try {
            const url = new URL(ruta, location.origin);
            if (url.origin !== location.origin || !paginas.has(url.pathname.slice(1))) return null;
            return url.pathname + url.search + url.hash;
        } catch { return null; }
    }
    function sesionActiva() { return Boolean(sessionStorage.getItem('moodsitto_apicore_token')); }
    let inicial = true;
    function navegar(ruta, guardar = true) {
        const destino = rutaPermitida(ruta);
        if (!destino) return;
        if (guardar) history.pushState({moodsitto:true}, '', destino);
        loading.hidden = false;
        frame.setAttribute('aria-busy','true');
        if (frame.contentWindow && frame.getAttribute('src')) frame.contentWindow.location.replace(destino);
        else frame.src = destino;
    }
    window.MoodsittoShell = {
        navigate:navegar,
        hash(hash) { history.replaceState({moodsitto:true},'',location.pathname+location.search+hash); }
    };
    frame.addEventListener('load', () => {
        try {
            const win = frame.contentWindow;
            const doc = frame.contentDocument;
            const ruta = rutaPermitida(win.location.href);
            if (!sesionActiva()) {
                audio.stop();
                location.replace(ruta || '/login.html');
                return;
            }
            if (!ruta) return;
            history.replaceState({moodsitto:true},'',ruta);
            document.title = doc.title;
            loading.hidden = true;
            frame.removeAttribute('aria-busy');
            // Los enlaces entre páginas usan el historial del marco, no destruyen su audio.
            doc.addEventListener('click', event => {
                const link = event.target.closest('a[href]');
                if (!link || event.defaultPrevented || event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || link.target === '_blank' || link.hasAttribute('download')) return;
                const url = new URL(link.href, win.location.href);
                if (url.pathname === win.location.pathname && url.origin === location.origin) return;
                if (rutaPermitida(url.href)) { event.preventDefault(); navegar(url.href); }
            });
            win.addEventListener('hashchange',()=>history.replaceState({moodsitto:true},'',win.location.pathname+win.location.search+win.location.hash));
            if (!inicial) {
                const main = doc.querySelector('main');
                main?.setAttribute('tabindex','-1');
                main?.focus({preventScroll:true});
            }
            inicial = false;
        } catch {
            loading.textContent = 'No pudimos abrir la vista. Vuelve a iniciar sesión.';
        }
    });
    addEventListener('popstate',()=>navegar(location.pathname+location.search+location.hash,false));
    const seleccion = document.getElementById('reproductor-pista');
    const volumen = document.getElementById('reproductor-volumen');
    const pausa = document.getElementById('reproductor-pausa');
    pausa.addEventListener('click',()=>audio.toggle());
    document.getElementById('reproductor-detener').addEventListener('click',()=>audio.stop());
    seleccion.addEventListener('change',()=>audio.play({track:seleccion.value}));
    volumen.addEventListener('input',()=>audio.configure({volume:Number(volumen.value)}));
    audio.subscribe(state => {
        document.getElementById('reproductor-global').hidden = !state.active;
        document.documentElement.style.setProperty('--alto-reproductor',state.active ? '76px' : '0px');
        seleccion.value = state.track;
        volumen.value = state.volume;
        pausa.setAttribute('aria-label',state.playing ? 'Pausar sonido' : 'Reanudar sonido');
        pausa.innerHTML = state.playing ? '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5v14M16 5v14"/></svg>' : '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m8 5 11 7-11 7Z"/></svg>';
        const min = Math.floor(state.remaining/60), sec = state.remaining%60;
        document.getElementById('reproductor-tiempo').textContent = `${state.playing ? 'Sonando' : 'En pausa'} · ${min}:${String(sec).padStart(2,'0')}`;
        const status=document.getElementById('reproductor-estado');
        if(status.textContent!==state.message)status.textContent=state.message;
    });
    const ruta = rutaPermitida(new URLSearchParams(location.search).get('vista') || '/dashboard.html') || '/dashboard.html';
    if (!sesionActiva()) location.replace('/login.html?volver='+encodeURIComponent(ruta.slice(1)));
    else { history.replaceState({moodsitto:true},'',ruta); navegar(ruta,false); }
})();
