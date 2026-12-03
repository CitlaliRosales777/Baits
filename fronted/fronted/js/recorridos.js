/* Recorridos originales de autocuidado; avanzar es voluntario y no escribe emociones. */
(() => {
    'use strict';
    const routes={
        concentrar:{name:'Concentrarme',layers:[{pista:'lluvia',volumen:65},{pista:'bosque',volumen:35}],steps:[
            {title:'Preparar mi espacio',text:'Deja a mano lo necesario y aparta una distracción que puedas posponer.',seconds:60},
            {title:'Elegir una sola cosa',text:'Piensa en un paso pequeño y concreto. Puedes escribirlo fuera de aquí: ¿qué haré primero?',seconds:60},
            {title:'Empezar sin exigir perfección',text:'Dedica estos minutos a ese primer paso. Si te distraes, vuelve con calma a lo que elegiste.',seconds:180}]},
        descansar:{name:'Descansar',layers:[{pista:'mar',volumen:65},{pista:'musica',volumen:35}],steps:[
            {title:'Soltar un momento',text:'Adopta una postura cómoda. Puedes dejar la pantalla y aflojar hombros y manos.',seconds:60},
            {title:'Volver a lo que me rodea',text:'Observa tres cosas a tu alrededor, escucha los sonidos y nota el apoyo de tus pies. Puedes respirar normalmente.',seconds:120},
            {title:'Elegir cómo continuar',text:'Pregúntate qué necesitas después: agua, compañía, más descanso o retomar una tarea. No hace falta resolverlo todo.',seconds:60}]}
    };
    const host=window.parent!==window?window.parent:window;
    let state=host.MoodsittoJourneyState||{route:'concentrar',index:0,left:60,started:false,done:false};
    let timer,end,ownedAudio=state.ownedAudio;
    const start=document.getElementById('recorrido-iniciar'),next=document.getElementById('recorrido-siguiente'),finish=document.getElementById('recorrido-terminar'),sound=document.getElementById('recorrido-sonido');
    const buttons={concentrar:document.getElementById('recorrido-concentrar'),descansar:document.getElementById('recorrido-descansar')};
    const status=document.getElementById('recorrido-estado'),audio=window.MoodsittoAudio;
    function draw(){
        const route=routes[state.route],step=route.steps[state.index];
        Object.entries(buttons).forEach(([key,b])=>{b.setAttribute('aria-pressed',String(key===state.route));b.disabled=state.started&&!state.done;});
        const list=document.getElementById('recorrido-pasos');list.replaceChildren();route.steps.forEach((s,i)=>{const li=document.createElement('li');li.textContent=s.title;if(i===state.index&&!state.done)li.setAttribute('aria-current','step');list.append(li);});
        document.getElementById('recorrido-titulo').textContent=state.done?'Has terminado tu recorrido':step.title;
        document.getElementById('recorrido-instruccion').textContent=state.done?'Date un momento para notar cómo estás. Puedes registrar una emoción o seguir con tu día.':step.text;
        document.getElementById('recorrido-tiempo').textContent=state.done?'':Math.floor(state.left/60)+':'+String(state.left%60).padStart(2,'0');
        const total=route.steps.reduce((n,s)=>n+s.seconds,0),past=route.steps.slice(0,state.index).reduce((n,s)=>n+s.seconds,0);
        document.getElementById('recorrido-progreso').value=state.done?100:(past+step.seconds-state.left)/total*100;
        next.disabled=finish.disabled=!state.started||state.done;sound.disabled=state.started&&!state.done;
        start.textContent=state.done?'Volver a empezar':timer?'Pausar':state.started?'Continuar':'Comenzar';document.getElementById('recorrido-registrar').hidden=!state.done;
        host.MoodsittoJourneyState={...state,ownedAudio};
    }
    function stopOwned(){if(ownedAudio!==undefined&&audio.snapshot().sessionId===ownedAudio)audio.stop();ownedAudio=undefined;}
    function pause(){if(!timer)return;state.left=Math.max(0,Math.ceil((end-Date.now())/1000));clearInterval(timer);timer=undefined;if(ownedAudio===audio.snapshot().sessionId)audio.pause();status.textContent='Recorrido en pausa. Puedes volver cuando quieras.';draw();}
    function advance(){clearInterval(timer);timer=undefined;if(state.index===routes[state.route].steps.length-1){state.done=true;state.left=0;stopOwned();status.textContent='Recorrido completado.';draw();}else{state.index++;state.left=routes[state.route].steps[state.index].seconds;run();}document.getElementById('recorrido-titulo').focus({preventScroll:true});}
    function run(){state.started=true;end=Date.now()+state.left*1000;timer=setInterval(()=>{state.left=Math.max(0,Math.ceil((end-Date.now())/1000));draw();if(!state.left)advance();},250);status.textContent='Puedes avanzar o terminar en cualquier momento.';draw();}
    start.addEventListener('click',()=>{
        if(timer){pause();return;}
        if(state.done)state={route:state.route,index:0,left:routes[state.route].steps[0].seconds,started:false,done:false};
        if(sound.checked&&!state.started){audio.play({layers:routes[state.route].layers,duration:5});ownedAudio=audio.snapshot().sessionId;}
        else if(ownedAudio===audio.snapshot().sessionId&&!audio.snapshot().playing)audio.toggle();
        run();
    });
    next.addEventListener('click',advance);finish.addEventListener('click',()=>{pause();stopOwned();state={route:state.route,index:0,left:routes[state.route].steps[0].seconds,started:false,done:false};status.textContent='Puedes elegir otro momento para continuar.';draw();});
    Object.entries(buttons).forEach(([key,b])=>b.addEventListener('click',()=>{state={route:key,index:0,left:routes[key].steps[0].seconds,started:false,done:false};status.textContent='';draw();}));
    document.addEventListener('moodsitto:cuidarme-cambio',event=>{if(event.detail!=='recorridos')pause();});document.addEventListener('visibilitychange',()=>{if(document.hidden)pause();});
    addEventListener('pagehide',()=>{pause();host.MoodsittoJourneyState={...state,ownedAudio};});draw();
})();
