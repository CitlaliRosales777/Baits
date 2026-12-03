/* Conversación en memoria: consentimiento explícito, contexto de cuenta consentido, sin claves ni HTML del modelo. */
(() => {
    'use strict';
    const form=document.getElementById('chat-form');
    if(!form) return;
    const estado=document.getElementById('chat-estado');
    const texto=document.getElementById('chat-texto');
    const consentimiento=document.getElementById('chat-consentimiento');
    const enviar=document.getElementById('chat-enviar');
    const nuevo=document.getElementById('chat-nuevo');
    const lista=document.getElementById('chat-mensajes');
    const acceso=document.getElementById('chat-acceso');
    const permiso=document.getElementById('chat-permiso');
    const contexto=document.getElementById('chat-contexto');
    consentimiento.addEventListener('change',()=>{if(consentimiento.checked){permiso.hidden=true;form.hidden=false;estado.textContent='';texto.focus();}});
    let mensajes=[];let consentimientoVersion;let ocupado=false;let generacion=0;let controlador;
    function agregar(role,content){
        const entrada=document.createElement('article');entrada.className='chat-mensaje chat-'+role;
        const autor=document.createElement('strong');autor.textContent=role==='user'?'Tú':'Moodsitto · IA';
        const cuerpo=document.createElement('p');cuerpo.textContent=content;
        entrada.append(autor,cuerpo);lista.append(entrada);lista.hidden=false;
        lista.scrollTop=lista.scrollHeight;return entrada;
    }
    texto.addEventListener('keydown',evento=>{if(evento.key==='Enter'&&!evento.shiftKey&&!evento.isComposing){evento.preventDefault();if(!ocupado)form.requestSubmit();}});
    texto.addEventListener('input',()=>{document.getElementById('chat-contador').textContent=`${texto.value.length} de 1500 caracteres`;});
    async function disponibilidad(){
        if(!sesion.token()){
            estado.textContent='Tu sesión terminó. Inicia sesión para volver a conversar.';
            acceso.hidden=false;return;
        }
        try{
            const {data}=await api('GET','/chat/status');
            if(!data?.enabled){estado.textContent='El chat no está disponible en este momento. Puedes hacer una pausa, reflexionar o explorar los recursos de esta página.';return;}
            consentimientoVersion=data.consent;
            permiso.hidden=false;nuevo.hidden=false;
            estado.textContent='';
        }catch{
            estado.textContent='No pudimos comprobar la disponibilidad del chat. Las demás herramientas siguen disponibles.';
        }
    }
    form.addEventListener('submit',async evento=>{
        evento.preventDefault();
        const contenido=texto.value.trim();
        if(ocupado || !contenido || !consentimiento.checked) return;
        // El límite conserva pares completos y evita reenviar una conversación sin su contexto.
        if(mensajes.length>=100 || mensajes.reduce((total,m)=>total+Array.from(m.content).length,Array.from(contenido).length)>60000){estado.textContent='Esta conversación llegó a su límite. Puedes comenzar una nueva cuando quieras.';nuevo.focus();return;}
        const propuesta=[...mensajes,{role:'user',content:contenido}];
        const turno=generacion;const token=sesion.token();controlador=new AbortController();
        const timeout=setTimeout(()=>controlador?.abort(),25000);
        ocupado=true;enviar.disabled=true;nuevo.disabled=true;texto.readOnly=true;consentimiento.disabled=true;contexto.disabled=true;
        form.setAttribute('aria-busy','true');estado.textContent='Preparando una respuesta…';
        try{
            // Las acciones musicales se ejecutan localmente; el modelo no inventa vídeos ni éxito.
            const musical=await window.MoodsittoYoutube?.command(contenido);
            const {data}=musical?{data:typeof musical==='string'?{reply:musical}:musical}:await api('POST','/chat',{consent:consentimientoVersion,context:contexto.checked,messages:propuesta},controlador.signal);
            if(turno!==generacion || sesion.token()!==token) return;
            if(typeof data?.reply!=='string' || !data.reply.trim()) throw new Error('Respuesta incompleta');
            mensajes=[...propuesta,{role:'assistant',content:data.reply}];
            agregar('user',contenido);const respuesta=agregar('assistant',data.reply);
            if(data.musicQuery)window.MoodsittoYoutube?.recommendQuery(data.musicQuery,respuesta);
            if(data.music?.mood)window.MoodsittoYoutube?.recommend(data.music.mood,respuesta);
            texto.value='';texto.dispatchEvent(new Event('input'));
            estado.textContent='';
        }catch(error){
            if(turno!==generacion) return;
            // Una actualización del consentimiento conserva el borrador y pide aceptar la versión vigente.
            if(error.status===400&&error.message.includes('Confirma el envío')){
                consentimiento.checked=false;form.hidden=true;permiso.hidden=false;await disponibilidad();
                estado.textContent='Revisa y acepta el contexto que se compartirá para continuar.';return;
            }
            // El texto queda intacto. Un error nunca se presenta como una respuesta del asistente.
            estado.textContent=error.status===429?'El chat está ocupado. Espera un momento; tu texto sigue aquí.':'No pudimos recibir la respuesta. Tu texto sigue aquí para que puedas volver a intentar.';
        }finally{
            clearTimeout(timeout);controlador=undefined;
            ocupado=false;enviar.disabled=false;nuevo.disabled=false;texto.readOnly=false;consentimiento.disabled=false;contexto.disabled=false;
            form.removeAttribute('aria-busy');if(!form.hidden && !document.getElementById('chat-ventana').hidden) texto.focus();
        }
    });
    nuevo.addEventListener('click',()=>{
        window.MoodsittoYoutube?.cancelSuggestions();
        mensajes=[];lista.replaceChildren();lista.hidden=true;texto.value='';texto.dispatchEvent(new Event('input'));
        consentimiento.checked=false;form.hidden=true;permiso.hidden=false;estado.textContent='';consentimiento.focus();
    });
    addEventListener('moodsitto:sesion-vencida',()=>{
        generacion++;controlador?.abort();
        mensajes=[];lista.replaceChildren();lista.hidden=true;form.hidden=true;permiso.hidden=true;nuevo.hidden=true;acceso.hidden=false;
        estado.textContent='Tu sesión terminó. Inicia sesión para volver a conversar.';
    });
    // No deja una conversación personal en la caché de navegación del navegador.
    addEventListener('pagehide',()=>{generacion++;controlador?.abort();mensajes=[];lista.replaceChildren();lista.hidden=true;texto.value='';consentimiento.checked=false;form.hidden=true;permiso.hidden=!consentimientoVersion||!sesion.token();estado.textContent='';});
    let consultado=false;
    document.addEventListener('moodsitto:abrir-chat',()=>{if(!consultado){consultado=true;disponibilidad();}});
    if(!document.getElementById('chat-ventana').hidden){consultado=true;disponibilidad();}
})();
