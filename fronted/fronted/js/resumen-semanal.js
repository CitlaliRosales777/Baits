/* Resumen de registros reales: no asigna puntuaciones de salud ni interpreta días vacíos. */
(() => {
    'use strict';
    const root=document.getElementById('resumen-semanal');if(!root)return;
    const status=document.getElementById('semana-estado'),content=document.getElementById('semana-contenido');
    const prev=document.getElementById('semana-anterior'),next=document.getElementById('semana-siguiente'),retry=document.getElementById('semana-reintentar');
    let current,requested,busy=false,first;
    const format=new Intl.DateTimeFormat('es-MX',{day:'numeric',month:'short',timeZone:'UTC'});
    const date=text=>new Date(text+'T12:00:00Z');
    function shift(text,days){const value=date(text);value.setUTCDate(value.getUTCDate()+days);return value.toISOString().slice(0,10);}
    async function load(week){
        if(busy)return;busy=true;requested=week;prev.disabled=next.disabled=true;content.hidden=true;retry.hidden=true;status.textContent='Consultando tu semana…';
        try{
            const {data}=await api('GET','/tablero/resumen-semanal'+(week?'?semana='+encodeURIComponent(week):''));
            current=data.inicio;if(!first)first=current;
            document.getElementById('semana-rango').textContent=format.format(date(data.inicio))+' — '+format.format(date(data.fin));
            document.getElementById('semana-texto').textContent=data.registros?`${data.registros} registros en ${data.diasActivos} de 7 días. La semana anterior anotaste ${data.semanaAnterior}.`:'No hay registros en esta semana. Un día sin anotaciones no indica cómo te sentiste.';
            const days=document.getElementById('semana-dias');days.replaceChildren();const max=Math.max(1,...data.dias.map(d=>d.registros));
            data.dias.forEach(day=>{
                const item=document.createElement('li'),bar=document.createElement('span'),label=document.createElement('span'),number=document.createElement('strong');
                bar.className='semana-barra';bar.style.setProperty('--porcentaje',day.registros/max*100+'%');bar.setAttribute('aria-hidden','true');
                label.textContent=new Intl.DateTimeFormat('es-MX',{weekday:'short',timeZone:'UTC'}).format(date(day.fecha));number.textContent=day.registros;
                item.setAttribute('aria-label',format.format(date(day.fecha))+': '+day.registros+' registros');item.append(number,bar,label);days.append(item);
            });
            const emotions=document.getElementById('semana-emociones');emotions.replaceChildren();
            data.emociones.forEach(emotion=>{const item=document.createElement('li');item.textContent=emotion.nombre+' · '+emotion.cantidad;emotions.append(item);});
            status.textContent='';content.hidden=false;
        }catch(error){status.textContent=error.message;retry.hidden=false;}
        finally{busy=false;prev.disabled=!current||current<=shift(first,-7*103);next.disabled=!current||current>=first;}
    }
    prev.addEventListener('click',()=>load(shift(current,-7)));next.addEventListener('click',()=>load(shift(current,7)));retry.addEventListener('click',()=>load(requested));load();
})();
