/* Cuidarme controla el motor compartido; salir de esta vista no detiene la música. */
(() => {
    'use strict';
    const audio=window.MoodsittoAudio;
    const button=document.getElementById('audio-reproducir');
    if(!audio||!button)return;
    const track=document.getElementById('audio-ambiente');
    const volume=document.getElementById('audio-volumen');
    const duration=document.getElementById('audio-duracion');
    track.replaceChildren(...audio.tracks.map(item=>new Option(item.name,item.id)));
    const unsubscribe=audio.subscribe(state=>{
        track.value=state.track;volume.value=state.volume;duration.value=state.duration;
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
})();
