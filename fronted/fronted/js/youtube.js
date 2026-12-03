/* YouTube permanece visible mientras suena; el chat solo ejecuta órdenes explícitas. */
(() => {
    'use strict';
    if (!window.MoodsittoAudio || !sesion.token()) return;
    const trigger=document.createElement('button');trigger.type='button';trigger.id='youtube-abrir';trigger.textContent='Tu canción';trigger.hidden=true;trigger.setAttribute('aria-controls','youtube-panel');trigger.setAttribute('aria-expanded','false');
    document.querySelector('.reproductor-tarjeta').append(trigger);
    const panel=document.createElement('section');panel.id='youtube-panel';panel.className='youtube-panel';panel.hidden=true;panel.setAttribute('role','dialog');panel.setAttribute('aria-labelledby','youtube-titulo');
    panel.innerHTML=`<header><div><span class="youtube-etiqueta">YOUTUBE</span><h2 id="youtube-titulo">Tu música</h2></div><button type="button" id="youtube-cerrar" aria-label="Cerrar y pausar YouTube">×</button></header>
    <div id="youtube-video" hidden><div id="youtube-montaje"></div></div>
    <div class="youtube-controles"><label><input type="checkbox" id="youtube-repeat"> Repetir</label><a id="youtube-original" target="_blank" rel="noopener noreferrer" hidden>Abrir en YouTube ↗</a></div>
    <p id="youtube-estado" role="status"></p>`;
    document.body.append(panel);
    const status=panel.querySelector('#youtube-estado'),video=panel.querySelector('#youtube-video'),repeat=panel.querySelector('#youtube-repeat');
    let player,ready,selected='',playing=false,videoVisible=false,version=0,apiScript;
    let catalogPromise;const approvedIds=new Set();
    function catalog(){if(!catalogPromise)catalogPromise=api('GET','/youtube/status').then(({data})=>{if(!data.restrictedCatalog||!Array.isArray(data.items))throw new Error('Catálogo no disponible');data.items.forEach(item=>approvedIds.add(item.id));return data.items;}).catch(error=>{catalogPromise=undefined;throw error;});return catalogPromise;}
    let suggestionsGeneration=0;const suggestionRequests=new Set();
    function inform(text){status.textContent=text;}
    // Dos superficies visibles: el video conserva su iframe y el chat aprovecha el espacio restante.
    function layout(){
        const chat=document.getElementById('chat-ventana'),active=!panel.hidden&&chat&&!chat.hidden;
        document.body.classList.toggle('youtube-con-chat',Boolean(active));
        if(!active){document.body.classList.remove('youtube-espacio-corto');return;}
        let closeMusic=document.getElementById('chat-cerrar-musica');if(!closeMusic){closeMusic=document.createElement('button');closeMusic.id='chat-cerrar-musica';closeMusic.type='button';closeMusic.textContent='Música ×';closeMusic.setAttribute('aria-label','Cerrar música');closeMusic.addEventListener('click',()=>close(false));chat.querySelector('.chat-ventana-botones').append(closeMusic);}
        const viewport=window.visualViewport,top=(viewport?.offsetTop||0)+8,bottom=(viewport?.offsetTop||0)+(viewport?.height||innerHeight)-8;
        document.body.classList.toggle('youtube-espacio-corto',(viewport?.height||innerHeight)<600);
        const bubble=document.getElementById('chat-abrir').getBoundingClientRect();
        const bottomY=Math.min(bottom,(viewport?.height||innerHeight)<700?bottom:bubble.top-12),playerHeight=panel.getBoundingClientRect().height;
        const height=Math.max(170,Math.min(490,bottomY-top-playerHeight-8));
        document.body.style.setProperty('--chat-musica-bottom',Math.max(8,innerHeight-bottomY)+'px');
        document.body.style.setProperty('--chat-musica-height',height+'px');
        document.body.style.setProperty('--video-musica-bottom',(innerHeight-bottomY+height+8)+'px');
    }
    function open(){if(!selected)return;panel.hidden=false;trigger.hidden=false;trigger.setAttribute('aria-expanded','true');layout();if(document.getElementById('chat-ventana')?.hidden)panel.querySelector('#youtube-cerrar').focus();}
    function pause(){player?.pauseVideo?.();playing=false;if(player&&selected)inform('En pausa');}
    function stop(){player?.stopVideo();playing=false;inform('Reproducción detenida');}
    function close(focus=true){version++;pause();panel.hidden=true;trigger.setAttribute('aria-expanded','false');layout();if(focus)trigger.focus();}
    trigger.addEventListener('click',()=>panel.hidden?open():close());panel.querySelector('#youtube-cerrar').addEventListener('click',()=>close());
    panel.addEventListener('keydown',event=>{if(event.key==='Escape'){event.preventDefault();close();}});
    // Solo dominios oficiales e identificadores cerrados; nunca HTML ni URLs aportados por el modelo.
    function videoId(value){
        try {const url=new URL(value);if(!['https:','http:'].includes(url.protocol)||url.href.split('/')[2].includes('@')||url.port)return null;
            const host=url.hostname.toLowerCase();let id;
            if(host==='youtu.be')id=url.pathname.slice(1);
            else if(['youtube.com','www.youtube.com','m.youtube.com','music.youtube.com'].includes(host))id=url.pathname==='/watch'?url.searchParams.get('v'):/^\/(?:shorts|embed|live)\/([^/]+)\/?$/.exec(url.pathname)?.[1];
            return /^[A-Za-z0-9_-]{11}$/.test(id||'')?id:null;
        } catch{return null;}
    }
    function loadApi(){
        if(window.YT?.Player)return Promise.resolve();if(ready)return ready;
        ready=new Promise((resolve,reject)=>{
            const timer=setTimeout(()=>{ready=undefined;apiScript?.remove();reject(new Error('No pudimos conectar con YouTube. Vuelve a intentar.'));},15000);
            window.onYouTubeIframeAPIReady=()=>{clearTimeout(timer);resolve();};
            apiScript=document.createElement('script');apiScript.src='https://www.youtube.com/iframe_api';apiScript.onerror=()=>{clearTimeout(timer);ready=undefined;apiScript.remove();reject(new Error('No pudimos conectar con YouTube. Revisa tu conexión.'));};document.head.append(apiScript);
        });return ready;
    }
    async function load(id,title='Video de YouTube',{autoplay=false}={}){
        let track;try{track=(await catalog()).find(item=>item.id===id);}catch{return false;}if(!track)return false;title=track.title;
        const turn=++version;pause();selected=id;open();panel.querySelector('#youtube-titulo').textContent=title;inform('Conectando…');
        try {await loadApi();if(turn!==version||panel.hidden||!sesion.token())return;
            video.hidden=false;const original=panel.querySelector('#youtube-original');original.href='https://www.youtube.com/watch?v='+id;original.hidden=false;repeat.checked=false;window.MoodsittoAudio.stop();
            if(player){player.loadVideoById(id);inform('');return true;}
            player=new YT.Player('youtube-montaje',{width:'100%',height:'200',videoId:id,playerVars:{playsinline:1,controls:1,autoplay:0,origin:location.origin},events:{
                onReady:()=>{const iframe=player.getIframe();iframe.title='Reproductor de YouTube';iframe.referrerPolicy='strict-origin-when-cross-origin';inform('');if(autoplay&&turn===version&&!panel.hidden&&!document.hidden)player.playVideo();},
                onStateChange:event=>{
                    playing=event.data===YT.PlayerState.PLAYING;
                    if(playing){const current=player.getVideoData?.()?.video_id||selected;if(!approvedIds.has(current)){stop();inform('Este video no pertenece al catálogo de Moodsitto.');return;}if(panel.hidden||document.hidden||!videoVisible){pause();return;}window.MoodsittoAudio.stop();inform('');}
                    if(event.data===2)inform('En pausa');
                    if(event.data===YT.PlayerState.ENDED){if(repeat.checked&&!panel.hidden&&!document.hidden){player.seekTo(0,true);player.playVideo();}else{inform('Terminó');}}
                },
                onAutoplayBlocked:()=>inform('Toca ▶ en el video para escuchar.'),
                onError:()=>{pause();inform('Este video no se puede reproducir aquí.');}
            }});return true;
        }catch(error){if(turn===version)inform(error.message);}
    }
    // Si el panel se desplaza y el video deja de verse, la reproducción se pausa.
    new IntersectionObserver(entries=>{videoVisible=entries[entries.length-1].intersectionRatio>=0.98;if(!videoVisible&&playing)pause();},{threshold:[0,0.98,1]}).observe(video);
    // La orden original se queda en la conversación; solo una búsqueda explícita llega a Google.
    async function command(text){
        const value=text.trim(),link=value.match(/https?:\/\/[^\s<>]+/i)?.[0];const id=link?videoId(link):null;
        if(id){try{const allowed=await load(id,'Tu canción',{autoplay:true});return allowed?'Aquí está el video que elegiste.':'Ese enlace no pertenece al catálogo de bienestar de Moodsitto. Puedes elegir piano, instrumental, descanso o concentración.';}catch{return 'No pudimos consultar el catálogo de Moodsitto. Inténtalo en un momento.';}}
        const normalized=value.toLocaleLowerCase('es').normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/[.!¿?¡]+$/g,'').trim();
        if(/\b(?:no quiero (?:mas )?musica|prefiero silencio)\b/.test(normalized)){pause();cancelSuggestions();const auto=document.getElementById('chat-musica-auto');if(auto)auto.checked=false;}
        if(selected&&/^(?:pausa|pausala|pausalo|pausa la (?:musica|cancion)|pausa youtube)$/.test(normalized)){pause();return 'Pausé YouTube.';}
        if(selected&&/^(?:repite|repitela|repitelo|repite la cancion|repetir)$/.test(normalized)){repeat.checked=true;return 'Activé repetir al terminar en YouTube.';}
        if(selected&&/^(?:detente al terminar|para al terminar|no repitas|no la repitas|no lo repitas)$/.test(normalized)){repeat.checked=false;return 'Al terminar este video se detendrá; no se repetirá.';}
        if(selected&&/^(?:deten|detente|para la musica|deten la musica)$/.test(normalized)){stop();return 'Detuve YouTube.';}
        if(selected&&/^(?:continua|reanuda|reproduce|reanuda la musica)$/.test(normalized)){open();player?.playVideo();return 'Retomamos tu canción.';}
        const explicit=/^(?:pon(?:me)?|reproduce|busca)\s+(.{1,200}?)\s+en youtube$/i.exec(value)?.[1];
        if(explicit)return {reply:'Música para acompañarte, dentro del catálogo de Moodsitto.',musicQuery:explicit};
        const query=/^(?:pon(?:me)?|reproduce|busca)\s+(?:(?:(?:una?|la)\s+)?(?:m[úu]sica|canci[óo]n)(?:\s+de)?\s+|en youtube\s+)(.{1,200})$/i.exec(value)?.[1];
        if(query)return {reply:'Música para acompañarte, dentro del catálogo de Moodsitto.',musicQuery:query};
        return null;
    }
    // Catálogo cerrado: ninguna nota, nombre ni frase del diario se convierte en consulta externa.
    const moods={calma:{query:'piano instrumental relajante',label:'Algo tranquilo para acompañarte'},alegria:{query:'música alegre positiva',label:'Música para celebrar tu momento'},descanso:{query:'música ambiental suave para descansar',label:'Un momento para descansar'},concentracion:{query:'lofi instrumental para estudiar',label:'Música para concentrarte'},compania:{query:'piano suave acústico',label:'Algo suave para acompañarte'}};
    function cancelSuggestions(){suggestionsGeneration++;suggestionRequests.forEach(c=>c.abort());suggestionRequests.clear();version++;}
    function recommend(mood,container,query=null){
        const choice=query?{query,label:'Canciones de YouTube'}:moods[mood];if(!choice)return;
        const card=document.createElement('div');card.className='chat-musica';const label=document.createElement('span');label.textContent=choice.label;
        const note=document.createElement('small');note.setAttribute('role','status');note.textContent='Buscando canciones en YouTube…';card.append(label,note);container.append(card);
        const generation=suggestionsGeneration,controller=new AbortController();suggestionRequests.add(controller);
        // El consentimiento del chat incluye búsquedas de estilos generales; no se vuelve a preguntar por cada canción.
        void (async()=>{try{
            const {data:availability}=await api('GET','/youtube/status',undefined,controller.signal);
            if(!availability.searchEnabled)throw new Error('La búsqueda de YouTube no está disponible en este momento.');
            const {data}=await api('POST','/youtube/search',{query:choice.query},controller.signal);
            if(generation!==suggestionsGeneration||!card.isConnected)return;
            const items=(data.items||[]).filter(item=>/^[A-Za-z0-9_-]{11}$/.test(item.id)).slice(0,3);
            note.textContent=items.length?'YouTube':'No encontramos canciones con esa búsqueda.';
            const log=container.closest('[role="log"]'),follow=log&&log.scrollHeight-log.scrollTop-log.clientHeight<120;
            for(const item of items){const button=document.createElement('button');button.type='button';button.className='chat-cancion';const title=document.createElement('strong'),channel=document.createElement('small');title.textContent='▶ '+item.title;channel.textContent=item.channel;button.append(title,channel);button.addEventListener('click',()=>load(item.id,item.title,{autoplay:true}));card.append(button);}
            if(follow)log.scrollTop=log.scrollHeight;
            if(items.length&&document.getElementById('chat-musica-auto')?.checked)await load(items[0].id,items[0].title,{autoplay:true});
        }catch(error){if(!controller.signal.aborted&&card.isConnected)note.textContent=error.status===400?'Ese contenido no está en nuestro catálogo. Elige piano, instrumental, descanso o concentración.':error.status===429?'Espera un momento antes de buscar más canciones.':'No pudimos cargar las canciones. Inténtalo de nuevo en un momento.';}
        finally{suggestionRequests.delete(controller);}})();
    }
    window.MoodsittoYoutube={open,close,command,videoId,recommend,recommendQuery:(query,container)=>recommend(null,container,query),cancelSuggestions,state:()=>({selected,playing,visible:!panel.hidden,withChat:document.body.classList.contains('youtube-con-chat'),repeat:repeat.checked})};
    window.MoodsittoAudio.subscribe(state=>{if(state.playing&&playing)pause();});
    document.addEventListener('moodsitto:abrir-chat',layout);
    document.addEventListener('moodsitto:cerrar-chat',layout);
    new ResizeObserver(layout).observe(panel);
    addEventListener('resize',layout);window.visualViewport?.addEventListener('resize',layout);window.visualViewport?.addEventListener('scroll',layout);
    document.addEventListener('visibilitychange',()=>{if(document.hidden)pause();});
    addEventListener('moodsitto:sesion-vencida',()=>{cancelSuggestions();close(false);player?.destroy();player=undefined;selected='';trigger.hidden=true;});
    addEventListener('pagehide',()=>pause());
})();
