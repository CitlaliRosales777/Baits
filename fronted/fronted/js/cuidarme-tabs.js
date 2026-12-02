/* Una herramienta visible por vez, navegación por teclado y enlaces directos conservados. */
(() => {
    'use strict';
    const tabs=[...document.querySelectorAll('.bienestar-tabs [role="tab"]')];
    const ids=tabs.map(tab=>tab.getAttribute('aria-controls'));
    function activate(id,update=true){
        if(!ids.includes(id))id='pausa';
        tabs.forEach(tab=>{
            const selected=tab.getAttribute('aria-controls')===id;
            tab.setAttribute('aria-selected',String(selected));tab.tabIndex=selected?0:-1;
            document.getElementById(tab.getAttribute('aria-controls')).hidden=!selected;
        });
        if(update){history.replaceState(null,'','#'+id);window.parent.MoodsittoShell?.hash('#'+id);}
        document.dispatchEvent(new CustomEvent('moodsitto:cuidarme-cambio',{detail:id}));
    }
    tabs.forEach((tab,index)=>{
        tab.addEventListener('click',()=>activate(tab.getAttribute('aria-controls')));
        tab.addEventListener('keydown',event=>{
            let next;
            if(event.key==='ArrowRight')next=(index+1)%tabs.length;
            if(event.key==='ArrowLeft')next=(index+tabs.length-1)%tabs.length;
            if(event.key==='Home')next=0;
            if(event.key==='End')next=tabs.length-1;
            if(next!==undefined){event.preventDefault();tabs[next].focus();activate(tabs[next].getAttribute('aria-controls'));}
        });
    });
    addEventListener('hashchange',()=>activate(location.hash.slice(1),false));
    activate(location.hash.slice(1),false);
    const questions={
        sentir:[['¿Qué está más presente en mí ahora?','Puede haber más de una emoción. No necesitas justificarla.'],['¿Cómo describiría este momento con mis palabras?','No hay una respuesta correcta. Puedes empezar con algo sencillo.']],
        necesitar:[['¿Qué me haría bien en este momento?','Puede ser descansar, tener espacio, pedir compañía o expresar algo.'],['¿Qué puedo pedir o permitirme hoy?','Reconocer una necesidad no te obliga a resolverla de inmediato.']],
        paso:[['¿Qué pequeño paso está a mi alcance?','Elige algo que tenga sentido para ti, aunque sea descansar.'],['¿Qué puedo dejar para otro momento?','No tienes que ocuparte de todo a la vez.']]
    };
    const topic=document.getElementById('reflexion-tema');let index=0;
    function question(){const q=questions[topic.value][index];document.getElementById('reflexion-pregunta').textContent=q[0];document.getElementById('reflexion-ayuda').textContent=q[1];}
    topic.addEventListener('change',()=>{index=0;question();});
    document.getElementById('reflexion-otra').addEventListener('click',()=>{index=(index+1)%questions[topic.value].length;question();});
})();
