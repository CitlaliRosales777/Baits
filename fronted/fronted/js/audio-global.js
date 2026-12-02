/* Un único elemento de audio nativo permanece vivo mientras cambia la vista privada. */
(() => {
    'use strict';
    if (window.parent !== window && window.parent.MoodsittoAudio) {
        window.MoodsittoAudio = window.parent.MoodsittoAudio;
        return;
    }
    if (window.MoodsittoAudio) return;
    const tracks = [
        {id:'musica',name:'Música suave'}, {id:'lluvia',name:'Lluvia'},
        {id:'mar',name:'Olas del mar'}, {id:'bosque',name:'Bosque y aves'},
        {id:'rio',name:'Río'}, {id:'fogata',name:'Fogata'},
        {id:'noche',name:'Noche y grillos'}, {id:'viento',name:'Viento'}
    ];
    const media = document.createElement('audio');
    media.id='moodsitto-audio';media.preload='none';
    media.setAttribute('playsinline','');media.setAttribute('aria-hidden','true');
    document.body.append(media);
    const listeners=new Set(), instanceId=crypto.randomUUID();
    let track='lluvia',volume=35,duration=10,active=false,busy=false;
    let left=duration*60,end=0,timer,version=0,message='Elige un sonido y pulsa Reproducir.';
    function snapshot() {
        return {active,playing:active&&!media.paused,busy,track,volume,duration,instanceId,
            remaining:active&&!media.paused?Math.max(0,Math.ceil((end-Date.now())/1000)):left,
            message,audioTime:media.currentTime,readyState:media.readyState,mediaError:media.error?.code||null};
    }
    function notify() {
        const state=snapshot();
        listeners.forEach(fn=>{try{fn(state);}catch{listeners.delete(fn);}});
        try { if('mediaSession' in navigator)navigator.mediaSession.playbackState=active?(media.paused?'paused':'playing'):'none'; } catch {}
    }
    function stop(text='El audio está detenido.') {
        version++;clearInterval(timer);timer=undefined;
        active=false;busy=false;media.pause();
        // Libera la descarga y cualquier respuesta pendiente al cerrar la sesión.
        media.removeAttribute('src');media.load();left=duration*60;message=text;notify();
    }
    function tick() {
        if(active&&!media.paused&&Date.now()>=end){stop('El tiempo de escucha terminó.');return;}
        notify();
    }
    function configure(options={}) {
        if(active && options.track!==undefined && options.track!==track && tracks.some(item=>item.id===options.track))stop('Sonido actualizado. Pulsa Reproducir cuando quieras.');
        if(tracks.some(item=>item.id===options.track))track=options.track;
        if([5,10,20,30,60].includes(Number(options.duration)))duration=Number(options.duration);
        if(options.volume!==undefined){
            volume=Math.max(0,Math.min(100,Number(options.volume)||0));
            // iOS puede reservar el volumen al dispositivo; no se crea un AudioContext auxiliar.
            try{media.volume=volume/100;}catch{}
        }
        if(!active)left=duration*60;
        notify();
    }
    function resume() {
        const turn=++version;
        busy=true;message='Cargando sonido…';notify();
        end=Date.now()+left*1000;
        // play() se invoca en el mismo gesto de toque, antes de cualquier await o descarga.
        let result;
        try { result=media.play(); } catch(error) { result=Promise.reject(error); }
        return Promise.resolve(result).then(()=>{
            if(turn!==version)return;
            busy=false;active=true;message='El sonido continúa al cambiar de sección.';
            clearInterval(timer);timer=setInterval(tick,500);notify();
        }).catch(error=>{
            if(turn!==version)return;
            stop(error.name==='NotAllowedError'?'Pulsa Reproducir aquí para permitir el audio.':'No se pudo cargar el sonido. Revisa tu conexión y vuelve a intentar.');
        });
    }
    function play(options={}) {
        stop();configure(options);active=true;
        media.src=new URL('audio/'+track+'.mp3',document.baseURI).href;
        try{media.volume=volume/100;}catch{}
        try {
            if('mediaSession' in navigator)navigator.mediaSession.metadata=new MediaMetadata({title:tracks.find(item=>item.id===track).name,artist:'Moodsitto',album:'Un momento para ti'});
        } catch {}
        return resume();
    }
    function toggle() {
        if(busy)return;
        if(!active)return play();
        if(media.paused)return resume();
        left=snapshot().remaining;version++;media.pause();clearInterval(timer);message='Audio en pausa.';notify();
    }
    media.addEventListener('error',()=>{if(active)stop('No se pudo cargar el sonido. Elige otra pista o vuelve a intentar.');});
    // Repite sobre el mismo elemento: algunos WebKit pausan al volver a cero con loop nativo.
    media.addEventListener('ended',()=>{
        if(!active)return;
        const remaining=Math.max(0,Math.ceil((end-Date.now())/1000));
        if(!remaining){stop('El tiempo de escucha terminó.');return;}
        // load() reinicia el decodificador sin crear otro elemento ni cambiar la pista.
        left=remaining;media.load();
        resume();
    });
    media.addEventListener('pause',()=>{
        // Refleja también una pausa ordenada por el sistema operativo o los auriculares.
        if(active&&!media.ended){left=Math.max(0,Math.ceil((end-Date.now())/1000));message='Audio en pausa.';notify();}
    });
    media.addEventListener('playing',()=>{if(active)notify();});
    window.MoodsittoAudio={play,toggle,stop,configure,snapshot,tracks,subscribe(fn){listeners.add(fn);fn(snapshot());return()=>listeners.delete(fn);}};
    try {
        if('mediaSession' in navigator){
            navigator.mediaSession.setActionHandler('play',()=>media.paused?toggle():undefined);
            navigator.mediaSession.setActionHandler('pause',()=>!media.paused?toggle():undefined);
            navigator.mediaSession.setActionHandler('stop',()=>stop());
        }
    } catch {}
    addEventListener('pagehide',()=>stop());
})();
