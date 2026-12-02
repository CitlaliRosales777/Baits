/* Motor compartido: audio original local, sin muestras externas ni reproducción automática. */
(() => {
    'use strict';
    if (window.parent !== window && window.parent.MoodsittoAudio) {
        window.MoodsittoAudio = window.parent.MoodsittoAudio;
        return;
    }
    if (window.MoodsittoAudio) return;
    const listeners = new Set();
    const instanceId = crypto.randomUUID();
    const chords = [[146.83,220,261.63],[130.81,196,293.66],[174.61,220,261.63],[130.81,196,261.63]];
    let context, gain, timer, end, nextNote, step=0, playing=false, left=300;
    let track='musica', volume=20, duration=5, message='El audio está detenido.';
    function snapshot() {
        const remaining = playing ? Math.max(0,Math.ceil((end-performance.now())/1000)) : left;
        return {active:Boolean(context),playing,track,volume,duration,remaining,message,instanceId,
            contextState:context?.state || 'closed',audioTime:context?.currentTime || 0};
    }
    function notify() {
        const value=snapshot();
        // Una vista que acaba de cerrarse no debe interrumpir el motor compartido.
        listeners.forEach(fn=>{try{fn(value);}catch{listeners.delete(fn);}});
        try { if ('mediaSession' in navigator) navigator.mediaSession.playbackState=context ? (playing ? 'playing':'paused'):'none'; } catch {}
    }
    function stop(text='El audio está detenido.') {
        clearInterval(timer);timer=undefined;playing=false;left=duration*60;message=text;
        const old=context;context=undefined;
        if(old){old.close().catch(()=>{});}
        notify();
    }
    function music() {
        while(nextNote<context.currentTime+10){
            for(const frequency of chords[step%chords.length]){
                const tone=context.createOscillator(),envelope=context.createGain();
                tone.type='sine';tone.frequency.value=frequency;
                envelope.gain.setValueAtTime(0,nextNote);
                envelope.gain.linearRampToValueAtTime(.12,nextNote+2);
                envelope.gain.linearRampToValueAtTime(0,nextNote+9);
                tone.connect(envelope).connect(gain);tone.start(nextNote);tone.stop(nextNote+9.1);
                tone.onended=()=>{tone.disconnect();envelope.disconnect();};
            }
            nextNote+=8;step++;
        }
    }
    function rain() {
        const buffer=context.createBuffer(1,context.sampleRate*4,context.sampleRate),samples=buffer.getChannelData(0);
        let previous=0;
        for(let i=0;i<samples.length;i++){
            previous=(previous+.04*(Math.random()*2-1))/1.04;
            samples[i]=previous*3*Math.min(1,i/500,(samples.length-i)/500);
        }
        const source=context.createBufferSource(),filter=context.createBiquadFilter();
        source.buffer=buffer;source.loop=true;filter.type='lowpass';filter.frequency.value=2400;
        source.connect(filter).connect(gain);source.start();
    }
    function tick() {
        if(!context||!playing)return;
        if(performance.now()>=end){stop('El tiempo de escucha terminó.');return;}
        if(track==='musica')music();
        notify();
    }
    function configure(options={}) {
        if(options.track!==undefined)track=options.track==='lluvia'?'lluvia':'musica';
        if(options.duration!==undefined)duration=[5,10,20].includes(Number(options.duration))?Number(options.duration):5;
        if(options.volume!==undefined){
            volume=Math.max(0,Math.min(60,Number(options.volume)||0));
            if(context)gain.gain.setTargetAtTime(volume/100,context.currentTime,.1);
        }
        if(!context)left=duration*60;
        notify();
    }
    async function play(options={}) {
        configure(options);
        stop();
        const Audio=window.AudioContext||window.webkitAudioContext;
        if(!Audio){message='Este navegador no admite el reproductor.';notify();return;}
        const current=new Audio();context=current;
        gain=context.createGain();gain.gain.value=volume/100;gain.connect(context.destination);
        try {
            await current.resume();
            // Una orden nueva o cerrar sesión invalida cualquier inicio que siga pendiente.
            if(context!==current)return;
            nextNote=current.currentTime+.1;step=0;left=duration*60;end=performance.now()+left*1000;
            gain.gain.setTargetAtTime(0,current.currentTime+left-.3,.05);
            if(track==='lluvia')rain();else music();
            playing=true;message='El sonido continúa al cambiar de página.';
            timer=setInterval(tick,1000);notify();
        } catch { if(context===current)stop('No pudimos iniciar el sonido. Vuelve a pulsar Reproducir.'); }
    }
    async function toggle() {
        if(!context){await play();return;}
        const current=context;
        if(playing){
            left=snapshot().remaining;playing=false;clearInterval(timer);timer=undefined;
            await current.suspend().catch(()=>{});message='Audio en pausa.';
        } else {
            await current.resume().catch(()=>{});
            if(context!==current)return;
            end=performance.now()+left*1000;playing=true;message='El sonido continúa al cambiar de página.';timer=setInterval(tick,1000);
        }
        notify();
    }
    window.MoodsittoAudio={play,toggle,stop,configure,snapshot,subscribe(fn){listeners.add(fn);fn(snapshot());return()=>listeners.delete(fn);}};
    try {
        if('mediaSession' in navigator){
            navigator.mediaSession.metadata=new MediaMetadata({title:'Un momento para ti',artist:'Moodsitto'});
            navigator.mediaSession.setActionHandler('play',()=>playing?undefined:toggle());
            navigator.mediaSession.setActionHandler('pause',()=>playing?toggle():undefined);
            navigator.mediaSession.setActionHandler('stop',()=>stop());
        }
    } catch {}
    addEventListener('pagehide',()=>stop());
})();
