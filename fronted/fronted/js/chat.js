/* Conversación en memoria: consentimiento explícito, sin diario, claves ni HTML del modelo. */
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
    let mensajes=[];let consentimientoVersion;let ocupado=false;let generacion=0;let controlador;
    function agregar(role,content){
        const entrada=document.createElement('article');entrada.className='chat-mensaje chat-'+role;
        const autor=document.createElement('strong');autor.textContent=role==='user'?'Tú':'Moodsitto · IA';
        const cuerpo=document.createElement('p');cuerpo.textContent=content;
        entrada.append(autor,cuerpo);lista.append(entrada);lista.hidden=false;
        entrada.scrollIntoView({block:'nearest'});
    }
    texto.addEventListener('input',()=>{document.getElementById('chat-contador').textContent=`${texto.value.length} de 1500 caracteres`;});
    async function disponibilidad(){
        if(!sesion.token()){
            estado.textContent='Puedes usar todas las herramientas de esta página sin iniciar sesión. Para conversar, entra a tu cuenta.';
            acceso.hidden=false;return;
        }
        try{
            const {data}=await api('GET','/chat/status');
            if(!data?.enabled){estado.textContent='El chat no está disponible en este momento. Puedes hacer una pausa, reflexionar o explorar los recursos de esta página.';return;}
            consentimientoVersion=data.consent;
            form.hidden=false;nuevo.hidden=false;
            estado.textContent='Puedes empezar por lo que te preocupa. Tú decides cuánto compartir.';
        }catch{
            estado.textContent='No pudimos comprobar la disponibilidad del chat. Las demás herramientas siguen disponibles.';
        }
    }
    form.addEventListener('submit',async evento=>{
        evento.preventDefault();
        const contenido=texto.value.trim();
        if(ocupado || !contenido || !consentimiento.checked) return;
        // El límite conserva pares completos y evita reenviar una conversación sin su contexto.
        if(mensajes.length>=20 || mensajes.reduce((total,m)=>total+Array.from(m.content).length,Array.from(contenido).length)>18000){estado.textContent='Esta conversación llegó a su límite. Puedes comenzar una nueva cuando quieras.';nuevo.focus();return;}
        const propuesta=[...mensajes,{role:'user',content:contenido}];
        const turno=generacion;const token=sesion.token();controlador=new AbortController();
        const timeout=setTimeout(()=>controlador?.abort(),25000);
        ocupado=true;enviar.disabled=true;nuevo.disabled=true;texto.readOnly=true;consentimiento.disabled=true;
        form.setAttribute('aria-busy','true');estado.textContent='Preparando una respuesta…';
        try{
            const {data}=await api('POST','/chat',{consent:consentimientoVersion,messages:propuesta},controlador.signal);
            if(turno!==generacion || sesion.token()!==token) return;
            if(typeof data?.reply!=='string' || !data.reply.trim()) throw new Error('Respuesta incompleta');
            mensajes=[...propuesta,{role:'assistant',content:data.reply}];
            agregar('user',contenido);agregar('assistant',data.reply);
            texto.value='';texto.dispatchEvent(new Event('input'));
            estado.textContent='Puedes continuar o empezar una nueva conversación.';
        }catch(error){
            if(turno!==generacion) return;
            // El texto queda intacto. Un error nunca se presenta como una respuesta del asistente.
            estado.textContent=error.status===429?'El chat está ocupado. Espera un momento; tu texto sigue aquí.':'No pudimos recibir la respuesta. Tu texto sigue aquí para que puedas volver a intentar.';
        }finally{
            clearTimeout(timeout);controlador=undefined;
            ocupado=false;enviar.disabled=false;nuevo.disabled=false;texto.readOnly=false;consentimiento.disabled=false;
            form.removeAttribute('aria-busy');if(!form.hidden) texto.focus();
        }
    });
    nuevo.addEventListener('click',()=>{
        mensajes=[];lista.replaceChildren();lista.hidden=true;texto.value='';texto.dispatchEvent(new Event('input'));
        consentimiento.checked=false;estado.textContent='Conversación anterior eliminada de esta página.';texto.focus();
    });
    addEventListener('moodsitto:sesion-vencida',()=>{
        generacion++;controlador?.abort();
        mensajes=[];lista.replaceChildren();lista.hidden=true;form.hidden=true;nuevo.hidden=true;acceso.hidden=false;
        estado.textContent='Tu sesión terminó. Inicia sesión para volver a conversar.';
    });
    // No deja una conversación personal en la caché de navegación del navegador.
    addEventListener('pagehide',()=>{generacion++;controlador?.abort();mensajes=[];lista.replaceChildren();lista.hidden=true;texto.value='';consentimiento.checked=false;});
    disponibilidad();
})();
