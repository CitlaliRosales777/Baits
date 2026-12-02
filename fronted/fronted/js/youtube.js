/* YouTube permanece visible mientras suena; el chat solo ejecuta órdenes explícitas. */
(() => {
    'use strict';
    if (!window.MoodsittoAudio || !sesion.token()) return;
    const trigger=document.createElement('button');trigger.type='button';trigger.id='youtube-abrir';trigger.textContent='YouTube';trigger.setAttribute('aria-controls','youtube-panel');trigger.setAttribute('aria-expanded','false');
    document.querySelector('.reproductor-tarjeta').append(trigger);
    const panel=document.createElement('section');panel.id='youtube-panel';panel.className='youtube-panel';panel.hidden=true;panel.setAttribute('role','dialog');panel.setAttribute('aria-labelledby','youtube-titulo');
    panel.innerHTML=`<header><div><span class="youtube-etiqueta">MÚSICA PARA TU MOMENTO</span><h2 id="youtube-titulo">Escucha en YouTube</h2></div><button type="button" id="youtube-cerrar" aria-label="Cerrar y pausar YouTube">×</button></header>
    <form id="youtube-form"><label for="youtube-entrada">Enlace o canción</label><div class="youtube-busqueda"><input id="youtube-entrada" type="text" maxlength="240" placeholder="Pega un enlace de YouTube"><button type="submit">Abrir</button></div></form>
    <p id="youtube-estado" role="status">Pega un enlace o pídelo desde el chat.</p>
    <div id="youtube-resultados" aria-label="Resultados de YouTube"></div>
    <div id="youtube-video" hidden><div id="youtube-montaje"></div></div>
    <a id="youtube-original" target="_blank" rel="noopener noreferrer" hidden>Abrir este video en YouTube</a>
    <div class="youtube-controles"><button type="button" id="youtube-play" disabled>Reproducir</button><button type="button" id="youtube-stop" disabled>Detener</button><label><input type="checkbox" id="youtube-repeat"> Repetir al terminar</label></div>
    <p class="youtube-privacidad">Al abrir un video o buscar, conectas con YouTube/Google. El video permanece visible mientras suena. <a href="https://policies.google.com/privacy" target="_blank" rel="noopener noreferrer">Privacidad de Google</a> · <a href="https://www.youtube.com/t/terms" target="_blank" rel="noopener noreferrer">Condiciones de YouTube</a></p>`;
    document.body.append(panel);
    const input=panel.querySelector('#youtube-entrada'),status=panel.querySelector('#youtube-estado'),results=panel.querySelector('#youtube-resultados'),video=panel.querySelector('#youtube-video'),repeat=panel.querySelector('#youtube-repeat'),play=panel.querySelector('#youtube-play'),stop=panel.querySelector('#youtube-stop');
    let player,ready,selected='',playing=false,videoVisible=false,version=0,searchController,apiScript;
    function inform(text){status.textContent=text;}
    function open(){panel.hidden=false;trigger.setAttribute('aria-expanded','true');window.MoodsittoChat?.minimize();input.focus();}
    function pause(){player?.pauseVideo?.();playing=false;play.textContent='Reproducir';if(player&&selected)inform('En pausa en YouTube.');}
    function close(focus=true){version++;searchController?.abort();pause();panel.hidden=true;trigger.setAttribute('aria-expanded','false');if(focus)trigger.focus();}
    trigger.addEventListener('click',()=>panel.hidden?open():close());panel.querySelector('#youtube-cerrar').addEventListener('click',()=>close());
    panel.addEventListener('keydown',event=>{if(event.key==='Escape'){event.preventDefault();close();}});
    // Solo dominios oficiales e identificadores cerrados; nunca HTML ni URLs aportados por el modelo.
    function videoId(value){
        try {const url=new URL(value);if(!['https:','http:'].includes(url.protocol)||url.username||url.password||url.port)return null;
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
    async function load(id,title='Video de YouTube'){
        const turn=++version;searchController?.abort();pause();open();input.value='https://www.youtube.com/watch?v='+id;inform('Conectando con YouTube…');
        try {await loadApi();if(turn!==version||panel.hidden||!sesion.token())return;
            selected=id;results.replaceChildren();video.hidden=false;const original=panel.querySelector('#youtube-original');original.href='https://www.youtube.com/watch?v='+id;original.hidden=false;repeat.checked=false;window.MoodsittoAudio.stop();
            if(player){player.loadVideoById(id);inform(title+' · Si no comienza, pulsa Reproducir.');return;}
            player=new YT.Player('youtube-montaje',{width:'100%',height:'200',videoId:id,playerVars:{playsinline:1,controls:1,autoplay:0,origin:location.origin},events:{
                onReady:()=>{const iframe=player.getIframe();iframe.title='Reproductor de YouTube';iframe.referrerPolicy='strict-origin-when-cross-origin';play.disabled=false;stop.disabled=false;inform('Pulsa Reproducir para escuchar.');},
                onStateChange:event=>{
                    playing=event.data===YT.PlayerState.PLAYING;play.textContent=playing?'Pausar':'Reproducir';
                    if(playing){if(panel.hidden||document.hidden||!videoVisible){pause();return;}window.MoodsittoAudio.stop();inform('Reproduciendo en YouTube.');}
                    if(event.data===2)inform('En pausa en YouTube.');
                    if(event.data===YT.PlayerState.ENDED){if(repeat.checked&&!panel.hidden&&!document.hidden){player.seekTo(0,true);player.playVideo();}else{inform('El video terminó. Puedes repetirlo cuando quieras.');}}
                },
                onAutoplayBlocked:()=>inform('Tu navegador necesita un toque: pulsa Reproducir.'),
                onError:()=>{pause();inform('Este video no se puede reproducir aquí. Prueba otro enlace o ábrelo en YouTube.');}
            }});
        }catch(error){if(turn===version)inform(error.message);}
    }
    // Si el panel se desplaza y el video deja de verse, la reproducción se pausa.
    new IntersectionObserver(entries=>{videoVisible=entries[entries.length-1].intersectionRatio>=0.98;if(!videoVisible&&playing)pause();},{threshold:[0,0.98,1]}).observe(video);
    play.addEventListener('click',()=>{if(playing)pause();else{window.MoodsittoAudio.stop();player?.playVideo();}});
    stop.addEventListener('click',()=>{player?.stopVideo();playing=false;play.textContent='Reproducir';inform('Reproducción detenida.');});
    async function search(query){
        open();input.value=query;results.replaceChildren();pause();const turn=++version;searchController?.abort();searchController=new AbortController();inform('Comprobando búsqueda…');
        try {const {data:availability}=await api('GET','/youtube/status',undefined,searchController.signal);if(turn!==version)return;
            if(!availability.searchEnabled){inform('La búsqueda aún no está activada. Pega el enlace de la canción para escucharla aquí.');return;}
            inform('Buscando en YouTube…');const {data}=await api('POST','/youtube/search',{query},searchController.signal);if(turn!==version)return;
            for(const item of data.items||[]){if(!/^[A-Za-z0-9_-]{11}$/.test(item.id))continue;const button=document.createElement('button');button.type='button';const title=document.createElement('strong'),channel=document.createElement('small');title.textContent=item.title;channel.textContent=item.channel;button.append(title,channel);button.addEventListener('click',()=>load(item.id,item.title));results.append(button);}
            inform(results.children.length?'Elige un resultado de YouTube para reproducir.':'No encontramos resultados. Prueba con otro nombre.');
        }catch(error){if(turn===version)inform(error.status===429?'Espera un momento antes de volver a buscar.':'No pudimos buscar. Puedes pegar un enlace de YouTube.');}
    }
    panel.querySelector('form').addEventListener('submit',event=>{event.preventDefault();const value=input.value.trim();if(!value)return;const id=videoId(value);if(id)load(id);else if(/https?:|www\./i.test(value))inform('Usa un enlace de video de youtube.com o youtu.be.');else search(value);});
    // La orden original se queda en la conversación; solo una búsqueda explícita llega a Google.
    async function command(text){
        const value=text.trim(),link=value.match(/https?:\/\/[^\s<>]+/i)?.[0];const id=link?videoId(link):null;
        if(id){load(id);return 'Abrí el video en el panel de YouTube. Pulsa Reproducir para escucharlo.';}
        const normalized=value.toLocaleLowerCase('es').normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/[.!¿?¡]+$/g,'').trim();
        if(selected&&/^(?:pausa|pausala|pausalo|pausa la (?:musica|cancion)|pausa youtube)$/.test(normalized)){pause();return 'Pausé YouTube.';}
        if(selected&&/^(?:repite|repitela|repitelo|repite la cancion|repetir)$/.test(normalized)){repeat.checked=true;return 'Activé repetir al terminar en YouTube.';}
        if(selected&&/^(?:detente al terminar|para al terminar|no repitas|no la repitas|no lo repitas)$/.test(normalized)){repeat.checked=false;return 'Al terminar este video se detendrá; no se repetirá.';}
        if(selected&&/^(?:deten|detente|para la musica|deten la musica)$/.test(normalized)){stop.click();return 'Detuve YouTube.';}
        if(selected&&/^(?:continua|reanuda|reproduce|reanuda la musica)$/.test(normalized)){open();return 'El video está listo. Pulsa Reproducir en el panel de YouTube.';}
        const explicit=/^(?:pon(?:me)?|reproduce|busca)\s+(.{1,200}?)\s+en youtube$/i.exec(value)?.[1];
        if(explicit){await search(explicit);return status.textContent;}
        const query=/^(?:pon(?:me)?|reproduce|busca)\s+(?:(?:una?\s+)?(?:m[úu]sica|canci[óo]n)(?:\s+de)?\s+|en youtube\s+)(.{1,200})$/i.exec(value)?.[1];
        if(query){await search(query);return status.textContent;}
        return null;
    }
    window.MoodsittoYoutube={open,close,command,videoId};
    window.MoodsittoAudio.subscribe(state=>{if(state.playing&&playing)pause();});
    document.addEventListener('moodsitto:abrir-chat',()=>{if(innerWidth<1024&&!panel.hidden)close(false);});
    document.addEventListener('visibilitychange',()=>{if(document.hidden)pause();});
    addEventListener('moodsitto:sesion-vencida',()=>{close(false);player?.destroy();player=undefined;selected='';results.replaceChildren();input.value='';});
    addEventListener('pagehide',()=>pause());
})();
