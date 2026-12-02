/* Mezclador persistente: hasta tres MP3, ganancias independientes y un reloj compartido. */
(() => {
    'use strict';
    if(window.parent!==window&&window.parent.MoodsittoAudio){window.MoodsittoAudio=window.parent.MoodsittoAudio;return;}
    if(window.MoodsittoAudio)return;
    const tracks=[{id:'musica',name:'Música suave'},{id:'lluvia',name:'Lluvia'},{id:'mar',name:'Olas del mar'},{id:'bosque',name:'Bosque y aves'},{id:'rio',name:'Río'},{id:'fogata',name:'Fogata'},{id:'noche',name:'Noche y grillos'},{id:'viento',name:'Viento'}];
    const pool=new Map(),listeners=new Set(),instanceId=crypto.randomUUID();
    let layers=[{pista:'lluvia',volumen:85}],volume=60,duration=10,left=600,end=0;
    let active=false,playing=false,busy=false,version=0,sessionId=0,timer,context,master;
    let message='Elige sonidos y pulsa Reproducir.';
    const valid=id=>tracks.some(t=>t.id===id);
    function normalizar(items){
        if(!Array.isArray(items)||!items.length||items.length>3)throw new Error('Elige entre uno y tres sonidos.');
        const result=items.map(item=>({pista:item.pista,volumen:Math.max(0,Math.min(100,Math.round(Number(item.volumen)||0)))}));
        if(result.some(item=>!valid(item.pista))||new Set(result.map(item=>item.pista)).size!==result.length)throw new Error('Mezcla inválida.');
        return result;
    }
    function snapshot(){return {active,playing,busy,track:layers[0].pista,layers:layers.map(x=>({...x})),volume,duration,
        remaining:playing?Math.max(0,Math.ceil((end-Date.now())/1000)):left,message,instanceId,sessionId,
        mixer:context?'web-audio':'native',contextState:context?.state||'closed',
        media:layers.map(x=>({track:x.pista,time:pool.get(x.pista)?.media.currentTime||0,paused:pool.get(x.pista)?.media.paused??true}))};}
    function notify(){const state=snapshot();listeners.forEach(fn=>{try{fn(state);}catch{listeners.delete(fn);}});try{if('mediaSession'in navigator)navigator.mediaSession.playbackState=active?(playing?'playing':'paused'):'none';}catch{}}
    function graph(){
        if(context)return;
        const Audio=window.AudioContext||window.webkitAudioContext;
        if(!Audio)return;
        context=new Audio();master=context.createGain();master.connect(context.destination);
        try{if(navigator.audioSession)navigator.audioSession.type='playback';}catch{}
    }
    function mediaFor(id){
        if(pool.has(id))return pool.get(id);
        const media=document.createElement('audio');media.preload='none';media.dataset.pista=id;media.setAttribute('playsinline','');media.setAttribute('aria-hidden','true');document.body.append(media);
        const item={media};
        if(context){item.source=context.createMediaElementSource(media);item.gain=context.createGain();item.source.connect(item.gain).connect(master);}
        pool.set(id,item);
        media.addEventListener('error',()=>{if(active&&layers.some(l=>l.pista===id))stop('No se pudo cargar una pista. Elige otros sonidos y vuelve a intentar.');});
        media.addEventListener('pause',()=>{if(active&&playing&&!media.ended&&layers.some(l=>l.pista===id))pause();});
        media.addEventListener('ended',()=>{
            if(!active||!playing||!layers.some(l=>l.pista===id))return;
            if(Date.now()>=end){stop('El tiempo de escucha terminó.');return;}
            // Reiniciar el decodificador evita la pausa de algunos WebKit con loop nativo.
            media.load();const turn=version;
            Promise.resolve(media.play()).catch(()=>{if(version===turn)stop('Pulsa Reproducir para continuar la mezcla.');});
        });
        return item;
    }
    function gains(){
        // Normalizar la suma evita que añadir otra pista multiplique bruscamente el volumen.
        const sum=Math.max(100,layers.reduce((n,l)=>n+l.volumen,0));
        const remaining=Math.max(0,(end-Date.now())/1000),fade=playing?Math.min(1,remaining/3):1;
        if(context){
            // Programa una salida gradual en el reloj de audio, incluso si se ralentizan los temporizadores.
            const now=context.currentTime;master.gain.cancelScheduledValues(now);
            master.gain.setTargetAtTime(volume/100*fade,now,.03);
            if(playing&&remaining>0){master.gain.setValueAtTime(volume/100*fade,now+Math.max(0,remaining-3));master.gain.linearRampToValueAtTime(0,now+remaining);}
        }
        layers.forEach(layer=>{
            const item=pool.get(layer.pista);if(!item)return;
            if(item.gain){item.media.volume=1;item.gain.gain.setTargetAtTime(layer.volumen/sum,context.currentTime,.03);}
            else{try{item.media.volume=volume/100*layer.volumen/sum*fade;}catch{}}
        });
    }
    function stop(text='El audio está detenido.'){
        version++;clearInterval(timer);active=false;playing=false;busy=false;left=duration*60;
        pool.forEach(({media})=>{media.pause();media.removeAttribute('src');media.load();});
        context?.suspend().catch(()=>{});message=text;notify();
    }
    function pause(){
        if(!active||!playing)return;
        left=snapshot().remaining;version++;playing=false;busy=false;clearInterval(timer);
        pool.forEach(({media})=>media.pause());context?.suspend().catch(()=>{});message='Audio en pausa.';notify();
    }
    function tick(){if(playing&&Date.now()>=end){stop('El tiempo de escucha terminó.');return;}if(playing&&!context&&end-Date.now()<=3000)gains();notify();}
    function start(){
        const turn=++version;active=true;busy=true;playing=false;message='Cargando mezcla…';end=Date.now()+left*1000;
        // AudioContext.resume y todos los play se ejecutan dentro del mismo gesto, sin esperar la red.
        graph();const pending=[];if(context)pending.push(context.resume());
        layers.forEach(layer=>{const {media}=mediaFor(layer.pista);if(!media.hasAttribute('src'))media.src=new URL('audio/'+layer.pista+'.mp3?v=20261202-largo-2',document.baseURI).href;pending.push(media.play());});
        gains();notify();
        return Promise.all(pending).then(()=>{
            if(turn!==version)return;
            if(layers.some(l=>pool.get(l.pista).media.paused)){stop('No se inició toda la mezcla. Vuelve a pulsar Reproducir.');return;}
            busy=false;playing=true;message='La mezcla continúa al cambiar de sección.';gains();clearInterval(timer);timer=setInterval(tick,500);notify();
        }).catch(error=>{if(turn===version)stop(error.name==='NotAllowedError'?'Pulsa Reproducir aquí para permitir el audio.':'No se pudo iniciar la mezcla. Revisa tu conexión y vuelve a intentar.');});
    }
    function configure(options={}){
        if(options.track&&valid(options.track)){
            if(active)stop();layers=[{pista:options.track,volumen:70}];
        }
        if(options.layers){if(active)stop();layers=normalizar(options.layers);}
        if(options.volume!==undefined)volume=Math.max(0,Math.min(100,Math.round(Number(options.volume)||0)));
        if([5,10,20,30,60].includes(Number(options.duration)))duration=Number(options.duration);
        if(!active)left=duration*60;gains();notify();
    }
    function play(options={}){stop();configure(options);sessionId++;return start();}
    function toggle(){if(busy)return;if(!active)return play();if(playing)pause();else return start();}
    function setLayerVolume(id,value){const layer=layers.find(l=>l.pista===id);if(layer){layer.volumen=Math.max(0,Math.min(100,Math.round(Number(value)||0)));gains();notify();}}
    function setLayers(items){const wasPlaying=playing;const parsed=normalizar(items);stop();layers=parsed;notify();if(wasPlaying){sessionId++;return start();}}
    function cue(){
        // Señal opcional breve: solo se prepara desde Comenzar y respeta el volumen general.
        graph();if(!context)return;context.resume().catch(()=>{});
        const tone=context.createOscillator(),gain=context.createGain();tone.frequency.value=660;
        gain.gain.setValueAtTime(.035*volume/100,context.currentTime);gain.gain.exponentialRampToValueAtTime(.0001,context.currentTime+.12);
        tone.connect(gain).connect(context.destination);tone.start();tone.stop(context.currentTime+.13);
        tone.onended=()=>{tone.disconnect();gain.disconnect();};
    }
    window.MoodsittoAudio={tracks,play,toggle,pause,stop,configure,setLayers,setLayerVolume,cue,snapshot,subscribe(fn){listeners.add(fn);fn(snapshot());return()=>listeners.delete(fn);}};
    try{if('mediaSession'in navigator){navigator.mediaSession.setActionHandler('play',()=>playing?undefined:toggle());navigator.mediaSession.setActionHandler('pause',pause);navigator.mediaSession.setActionHandler('stop',()=>stop());}}catch{}
    addEventListener('pagehide',()=>{stop();context?.close().catch(()=>{});});
})();
