/* Chat flotante compartido: conversación como contenido principal, sin secretos en cliente. */
(() => {
    'use strict';
    // La burbuja acompaña el espacio personal; no se presenta a visitantes sin sesión.
    if (typeof sesion === 'undefined' || !sesion.token()) return;
    // Las vistas delegan al chat del marco: conserva mensajes, borrador y petición al navegar.
    if(window.parent!==window && window.parent.MoodsittoChat){
        document.querySelectorAll('[data-abrir-chat]').forEach(boton=>boton.addEventListener('click',()=>window.parent.MoodsittoChat.open()));
        if(location.hash==='#chat')window.parent.MoodsittoChat.open();
        return;
    }
    if (document.getElementById('chat-flotante')) return;
    const contenedor=document.createElement('aside');
    contenedor.className='chat-flotante';contenedor.id='chat-flotante';
    // Reutiliza el logo oficial del sitio, con su color original, junto a Hablemos.
    contenedor.innerHTML=`<button type="button" id="chat-abrir" class="chat-burbuja" aria-label="Abrir chat de apoyo" aria-expanded="false" aria-controls="chat-ventana"><img src="img/moodsitto-logo.svg" alt="" width="28" height="28"><span>Hablemos</span></button>
    <section id="chat-ventana" class="chat-ventana chat-simple" role="dialog" aria-modal="false" aria-labelledby="chat-ventana-titulo" hidden>
      <header class="chat-ventana-cabecera"><div><h2 id="chat-ventana-titulo">Moodsitto</h2><p>Asistente de IA</p></div><div class="chat-ventana-botones"><button type="button" id="chat-nuevo" aria-label="Nueva conversación" title="Nueva conversación" hidden><svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><path d="M12 5v14M5 12h14"/></svg></button><button type="button" id="chat-cerrar" aria-label="Minimizar chat" title="Minimizar"><svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><path d="M5 12h14"/></svg></button></div></header>
      <div class="chat-mensajes" id="chat-mensajes" role="log" aria-label="Conversación" aria-relevant="additions"></div>
      <p id="chat-estado" class="chat-estado" role="status">Conectando…</p>
      <a id="chat-acceso" class="boton boton-secundario" href="login.html" hidden>Iniciar sesión para conversar</a>
      <div id="chat-permiso" class="chat-permiso" hidden><p>Groq procesará tus mensajes y, con contexto personal activo, emociones recientes, agenda y tu forma de trato para responder. Las sugerencias musicales usan un catálogo cerrado de piano e instrumental de Moodsitto. Solo al reproducir conectas con YouTube, sin enviar tus notas ni datos de cuenta. <a href="privacidad.html#asistente">Privacidad</a>.</p><label><input id="chat-consentimiento" type="checkbox"><span>Acepto el chat y las sugerencias musicales</span></label></div>
      <form id="chat-form" class="chat-compositor" hidden>
        <label class="solo-lectores" for="chat-texto">Mensaje para Moodsitto</label><textarea id="chat-texto" rows="2" maxlength="1500" required aria-describedby="chat-contador" placeholder="Escribe lo que tienes en mente…"></textarea>
        <button class="boton" type="submit" id="chat-enviar" aria-label="Enviar mensaje"><svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><path d="m5 12 7-7 7 7M12 5v14"/></svg></button><small class="solo-lectores" id="chat-contador">0 de 1500 caracteres</small>
      </form>
      <details class="chat-info"><summary>IA · Música y privacidad</summary><label><input id="chat-musica-auto" type="checkbox"> Reproducir sugerencias musicales automáticamente</label><p>Las canciones se muestran aquí para escucharlas con un clic. Si activas esta opción, se elegirá una sugerencia cuando acompañe la conversación. <a href="https://policies.google.com/privacy" target="_blank" rel="noopener noreferrer">Privacidad de Google</a> · <a href="https://www.youtube.com/t/terms" target="_blank" rel="noopener noreferrer">Condiciones de YouTube</a>.</p><p>Puede equivocarse; no ofrece terapia ni atención de emergencia. La conversación permanece al cambiar de sección. Se borra al recargar, cerrar esta pestaña, cerrar sesión o empezar una nueva.</p><label><input id="chat-contexto" type="checkbox" checked> Incluir emociones, agenda y mi forma de trato</label><p>Consulta hasta 20 registros emocionales y 50 recordatorios vigentes; no todo el historial. La forma de trato se elige en <a href="perfil.html">Mi perfil</a>. <a href="privacidad.html#asistente">Más información</a>.</p></details>
    </section>`;
    document.body.append(contenedor);
    const ventana=document.getElementById('chat-ventana');
    const abrir=document.getElementById('chat-abrir');
    function mostrar(activa){
        ventana.hidden=!activa;abrir.setAttribute('aria-expanded',String(activa));
        if(activa){document.getElementById('chat-cerrar').focus();document.dispatchEvent(new Event('moodsitto:abrir-chat'));}
        else{abrir.focus();document.dispatchEvent(new Event('moodsitto:cerrar-chat'));}
    }
    abrir.addEventListener('click',()=>mostrar(ventana.hidden));
    window.MoodsittoChat={open:()=>mostrar(true),minimize:()=>mostrar(false)};
    document.getElementById('chat-cerrar').addEventListener('click',()=>mostrar(false));
    ventana.addEventListener('keydown',evento=>{if(evento.key==='Escape'){evento.preventDefault();mostrar(false);}});
    document.querySelectorAll('[data-abrir-chat]').forEach(boton=>boton.addEventListener('click',()=>mostrar(true)));
    const acceso=document.getElementById('chat-acceso');
    acceso.href='login.html?volver='+encodeURIComponent(location.pathname.split('/').pop()+'#chat');
    if(location.hash==='#chat') mostrar(true);
    // Se carga tras el marcado y comprueba disponibilidad al abrir, sin enviar aún contexto personal.
    const script=document.createElement('script');script.src='js/chat.js?v=20261202-youtube-mood-2';document.body.append(script);
})();
