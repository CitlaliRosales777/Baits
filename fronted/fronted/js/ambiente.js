/* Cuidarme controla el motor compartido; salir de esta vista no detiene la música. */
(() => {
    'use strict';
    const audio=window.MoodsittoAudio;
    const button=document.getElementById('audio-reproducir');
    if(!audio||!button)return;
    const track=document.getElementById('audio-ambiente');
    const volume=document.getElementById('audio-volumen');
    const duration=document.getElementById('audio-duracion');
    const shell=window.parent.MoodsittoShell;
    const visibilidad=document.getElementById('audio-visibilidad');
    function dibujarVisibilidad(){
        const oculto=shell?.playerHidden()||false;
        visibilidad.textContent=oculto?'Mostrar minirreproductor':'Ocultar minirreproductor';
        visibilidad.setAttribute('aria-pressed',String(!oculto));
    }
    visibilidad.addEventListener('click',()=>{shell?.setPlayerHidden(!shell.playerHidden());dibujarVisibilidad();});
    addEventListener('moodsitto:mini-visibilidad',dibujarVisibilidad);dibujarVisibilidad();
    track.replaceChildren(...audio.tracks.map(item=>new Option(item.name,item.id)));
    const mixture=new Option('Mi mezcla','mezcla');mixture.disabled=true;track.add(mixture);
    const unsubscribe=audio.subscribe(state=>{
        track.value=state.layers.length>1?'mezcla':state.track;volume.value=state.volume;duration.value=state.duration;
        document.getElementById('audio-volumen-valor').textContent=state.volume+' %';
        button.textContent=state.busy?'Cargando…':state.playing?'Pausar sonido':state.active?'Reanudar sonido':'Reproducir';
        button.disabled=state.busy;
        button.setAttribute('aria-pressed',String(state.playing));
        const status=document.getElementById('audio-estado');
        if(status.textContent!==state.message)status.textContent=state.message;
    });
    button.addEventListener('click',()=>audio.snapshot().active?audio.toggle():audio.play({track:track.value,volume:Number(volume.value),duration:Number(duration.value)}));
    document.getElementById('audio-detener')?.addEventListener('click',()=>audio.stop());
    volume.addEventListener('input',()=>audio.configure({volume:Number(volume.value)}));
    track.addEventListener('change',()=>audio.snapshot().playing?audio.play({track:track.value}):audio.configure({track:track.value}));
    duration.addEventListener('change',()=>{
        audio.configure({duration:Number(duration.value)});
        if(audio.snapshot().active)audio.stop('Duración actualizada. Pulsa Reproducir cuando quieras.');
    });
    // Se libera la suscripción de esta vista, conservando el contexto de audio del marco.
    addEventListener('pagehide',unsubscribe);
    const direct=document.getElementById('audio-directo');
    document.getElementById('audio-prueba').addEventListener('click',()=>{
        audio.stop();direct.hidden=false;direct.volume=1;
        direct.play().then(()=>document.getElementById('audio-prueba-estado').textContent='Prueba en reproducción. Usa los controles del dispositivo.').catch(()=>document.getElementById('audio-prueba-estado').textContent='Pulsa el botón de reproducción de los controles.');
    });
    // La prueba directa es temporal; nunca compite con la mezcla o con otra vista.
    button.addEventListener('click',()=>direct.pause());
    addEventListener('pagehide',()=>direct.pause());
})();
