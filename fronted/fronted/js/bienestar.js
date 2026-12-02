/* Respiración voluntaria, sin retenciones; el tiempo real evita que se acumulen intervalos. */
(() => {
    'use strict';
    const duration=document.getElementById('duracion-pausa'),mode=document.getElementById('respiracion-modo');
    const inhale=document.getElementById('respiracion-inhalar'),exhale=document.getElementById('respiracion-exhalar'),sound=document.getElementById('respiracion-sonido');
    const button=document.getElementById('iniciar-pausa'),status=document.getElementById('estado-pausa'),output=document.getElementById('tiempo-pausa'),progress=document.getElementById('avance-pausa');
    const phase=document.getElementById('respiracion-fase'),orbit=document.getElementById('respiracion-orbita');
    let left=Number(duration.value),end,timer,elapsed=0,start,previousPhase;
    const fields=[duration,mode,inhale,exhale,sound];
    function draw(){
        output.textContent=Math.floor(left/60)+':'+String(left%60).padStart(2,'0');progress.max=Number(duration.value);progress.value=progress.max-left;
        document.getElementById('respiracion-ajustes').hidden=mode.value!=='guiada';document.getElementById('respiracion-guia').hidden=mode.value!=='guiada';
        if(mode.value!=='guiada')return;
        const seconds=timer?(elapsed+performance.now()-start)/1000:elapsed/1000;
        const a=Number(inhale.value),b=Number(exhale.value),position=seconds%(a+b),inhaling=position<a;
        const name=inhaling?'Inhala suavemente':'Exhala sin forzar';
        const count=Math.max(1,Math.ceil(inhaling?a-position:a+b-position));
        if(phase.textContent!==name+' · '+count+' s')phase.textContent=name+' · '+count+' s';
        orbit.style.setProperty('--escala',inhaling?1+.35*position/a:1.35-.35*(position-a)/b);
        if(timer&&previousPhase!==inhaling&&sound.checked)window.MoodsittoAudio.cue();previousPhase=inhaling;
    }
    function pause(){if(!timer)return;left=Math.max(0,Math.ceil((end-performance.now())/1000));elapsed+=performance.now()-start;clearInterval(timer);timer=undefined;fields.forEach(f=>f.disabled=false);button.textContent='Continuar pausa';status.textContent='Pausa detenida. Continúa solo si quieres.';draw();}
    function reset(){clearInterval(timer);timer=undefined;left=Number(duration.value);elapsed=0;previousPhase=undefined;fields.forEach(f=>f.disabled=false);button.textContent='Comenzar pausa';status.textContent='Puedes detenerte en cualquier momento.';draw();}
    button.addEventListener('click',()=>{
        if(timer){pause();return;}
        if(!fields.every(f=>f.checkValidity())){fields.find(f=>!f.checkValidity())?.reportValidity();return;}
        if(!left){left=Number(duration.value);elapsed=0;}
        fields.forEach(f=>f.disabled=true);end=performance.now()+left*1000;start=performance.now();previousPhase=undefined;button.textContent='Pausar';status.textContent='Sigue solo un ritmo que te resulte cómodo.';
        // La primera señal desbloquea la salida dentro del gesto del usuario.
        if(mode.value==='guiada'&&sound.checked){window.MoodsittoAudio.cue();previousPhase=true;}
        timer=setInterval(()=>{left=Math.max(0,Math.ceil((end-performance.now())/1000));draw();if(!left){clearInterval(timer);timer=undefined;elapsed=0;fields.forEach(f=>f.disabled=false);button.textContent='Hacer otra pausa';status.textContent='La pausa terminó. Observa cómo te sientes, sin esperar un resultado concreto.';phase.textContent='Pausa terminada';}},200);draw();
    });
    // Los números se aplican al escribir: cambiar el diseño al perder foco puede consumir un toque en Safari.
    [duration,mode].forEach(f=>f.addEventListener('change',()=>{if(!timer)reset();}));
    [inhale,exhale].forEach(f=>f.addEventListener('input',()=>{if(!timer&&inhale.checkValidity()&&exhale.checkValidity())reset();}));
    document.getElementById('reiniciar-pausa').addEventListener('click',reset);
    document.addEventListener('visibilitychange',()=>{if(document.hidden)pause();});document.addEventListener('moodsitto:cuidarme-cambio',event=>{if(event.detail!=='pausa')pause();});addEventListener('pagehide',()=>clearInterval(timer));draw();
})();
