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
    // Preferencia visual de esta pestaña; no detiene ni modifica el motor de audio.
    let miniOculto=sessionStorage.getItem('moodsitto_mini_oculto')==='1';
    document.body.classList.toggle('ocultar-mini-movil',miniOculto);
    function visibilidadMini(oculto){
        miniOculto=Boolean(oculto);sessionStorage.setItem('moodsitto_mini_oculto',miniOculto?'1':'0');
        document.body.classList.toggle('ocultar-mini-movil',miniOculto);document.body.classList.remove('mini-ampliado');
        document.getElementById('reproductor-global').classList.add('mini-compacto');
        document.getElementById('reproductor-ampliar').setAttribute('aria-expanded','false');
        document.getElementById('reproductor-ampliar').setAttribute('aria-label','Ampliar reproductor');
        document.getElementById('reproductor-ajustes').hidden=true;
        document.getElementById('reproductor-opciones').setAttribute('aria-expanded','false');
        frame.contentWindow?.dispatchEvent(new Event('moodsitto:mini-visibilidad'));
    }
    function navegar(ruta, guardar = true) {
        const destino = rutaPermitida(ruta);
        if (!destino) return;
        if (guardar) history.pushState({moodsitto:true}, '', destino);
        if(window.MoodsittoCarga)MoodsittoCarga.mostrar(loading,{continuar:inicial});else loading.hidden=false;
        frame.setAttribute('aria-busy','true');
        if (frame.contentWindow && frame.getAttribute('src')) frame.contentWindow.location.replace(destino);
        else frame.src = destino;
    }
    window.MoodsittoShell = {
        navigate:navegar,
        playerHidden:()=>miniOculto,
        setPlayerHidden:visibilidadMini,
        clearSession() {
            audio.stop();
            window.dispatchEvent(new Event('moodsitto:sesion-vencida'));
        },
        hash(hash) { history.replaceState({moodsitto:true},'',location.pathname+location.search+hash); }
    };
    // Una respuesta 401 del chat global cierra también la vista interior.
    addEventListener('moodsitto:sesion-vencida',()=>{
        audio.stop();
        if(!sesionActiva())location.replace('/login.html?motivo=sesion');
    });
    document.addEventListener('click',event=>{
        const link=event.target.closest('#chat-flotante a[href]');
        if(!link||event.defaultPrevented||event.button!==0||event.ctrlKey||event.metaKey||event.shiftKey||event.altKey||link.target==='_blank')return;
        if(rutaPermitida(link.href)){event.preventDefault();navegar(link.href);}
    });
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
            if(window.MoodsittoCarga)MoodsittoCarga.ocultar(loading);else loading.hidden=true;
            frame.removeAttribute('aria-busy');
            loading.classList.remove('carga-inicial');
            // Da aire al footer sin reservar una franja fuera de la página.
            const estilo=doc.createElement('style');estilo.textContent='body.app-shell{padding-bottom:calc(10.5rem + env(safe-area-inset-bottom,0px))}@media(min-width:64rem){body.app-shell{padding-bottom:6rem}}';doc.head.append(estilo);
            // Los enlaces entre páginas usan el historial del marco, no destruyen su audio.
            doc.addEventListener('click', event => {
                if(event.target.closest('[data-abrir-youtube]')){window.MoodsittoYoutube?.open();return;}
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
    document.getElementById('reproductor-ocultar').addEventListener('click',()=>{
        visibilidadMini(true);
        const doc=frame.contentDocument;const destino=doc?.getElementById('audio-visibilidad');
        if(destino&&destino.getClientRects().length)destino.focus();else doc?.querySelector('main')?.focus({preventScroll:true});
    });
    audio.tracks.forEach(track=>seleccion.add(new Option(track.name,track.id)));
    const mezclaOption=new Option('Mi mezcla','mezcla');mezclaOption.disabled=true;seleccion.add(mezclaOption);
    document.getElementById('reproductor-mezclar').addEventListener('click',event=>{event.preventDefault();navegar('/bienestar.html#sonidos');});
    const ampliar=document.getElementById('reproductor-ampliar');
    ampliar.addEventListener('click',()=>{
        const compacto=document.getElementById('reproductor-global').classList.toggle('mini-compacto');
        document.body.classList.toggle('mini-ampliado',!compacto);ampliar.setAttribute('aria-expanded',String(!compacto));ampliar.setAttribute('aria-label',compacto?'Ampliar reproductor':'Contraer reproductor');
        if(compacto){document.getElementById('reproductor-ajustes').hidden=true;document.getElementById('reproductor-opciones').setAttribute('aria-expanded','false');}
    });
    const volumen = document.getElementById('reproductor-volumen');
    const duracion = document.getElementById('reproductor-duracion');
    const pausa = document.getElementById('reproductor-pausa');
    pausa.addEventListener('click',()=>audio.toggle());
    document.getElementById('reproductor-detener').addEventListener('click',()=>audio.stop());
    seleccion.addEventListener('change',()=>audio.snapshot().playing?audio.play({track:seleccion.value}):audio.configure({track:seleccion.value}));
    volumen.addEventListener('input',()=>audio.configure({volume:Number(volumen.value)}));
    duracion.addEventListener('change',()=>{
        audio.configure({duration:Number(duracion.value)});
        if(audio.snapshot().active)audio.stop('Duración actualizada. Pulsa Reproducir cuando quieras.');
    });
    const opciones=document.getElementById('reproductor-opciones');
    const ajustes=document.getElementById('reproductor-ajustes');
    function cerrarAjustes(){ajustes.hidden=true;opciones.setAttribute('aria-expanded','false');}
    opciones.addEventListener('click',()=>{ajustes.hidden=!ajustes.hidden;opciones.setAttribute('aria-expanded',String(!ajustes.hidden));});
    document.addEventListener('keydown',event=>{if(event.key==='Escape'&&!ajustes.hidden){cerrarAjustes();opciones.focus();}});
    audio.subscribe(state => {
        seleccion.value = state.layers.length>1?'mezcla':state.track;
        mezclaOption.textContent=state.layers.length+' sonidos';
        volumen.value = state.volume;
        duracion.value=state.duration;
        document.getElementById('reproductor-volumen-valor').textContent=state.volume+' %';
        pausa.disabled=state.busy;
        document.getElementById('reproductor-detener').disabled=!state.active;
        pausa.setAttribute('aria-label',state.busy?'Cargando sonido':state.playing?'Pausar sonido':state.active?'Reanudar sonido':'Reproducir sonido');
        pausa.innerHTML = state.playing ? '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5v14M16 5v14"/></svg>' : '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m8 5 11 7-11 7Z"/></svg>';
        const min = Math.floor(state.remaining/60), sec = state.remaining%60;
        document.getElementById('reproductor-tiempo').textContent = state.busy?'Cargando…':!state.active?(state.message.startsWith('No ')||state.message.startsWith('Pulsa Reproducir aquí')?'Reintentar':'Reproducir'):`${state.playing ? 'Sonando' : 'En pausa'} · ${min}:${String(sec).padStart(2,'0')}`;
        const status=document.getElementById('reproductor-estado');
        if(status.textContent!==state.message)status.textContent=state.message;
    });
    const ruta = rutaPermitida(new URLSearchParams(location.search).get('vista') || '/dashboard.html') || '/dashboard.html';
    if (!sesionActiva()) location.replace('/login.html?volver='+encodeURIComponent(ruta.slice(1)));
    else { history.replaceState({moodsitto:true},'',ruta); navegar(ruta,false); }
})();
