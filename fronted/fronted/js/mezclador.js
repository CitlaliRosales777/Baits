/* Mezclas locales; únicamente los favoritos confirmados por la API se guardan en la cuenta. */
(() => {
    'use strict';
    const audio=window.MoodsittoAudio,root=document.getElementById('mezcla-pistas');if(!audio||!root)return;
    const status=document.getElementById('mezcla-estado'),rows=new Map();
    audio.tracks.forEach(track=>{
        const row=document.createElement('div');row.className='mezcla-pista';
        const label=document.createElement('label'),check=document.createElement('input');check.type='checkbox';check.value=track.id;
        label.append(check,document.createTextNode(track.name));
        const level=document.createElement('input');level.type='range';level.min=0;level.max=100;level.value=50;level.setAttribute('aria-label','Volumen de '+track.name);
        const value=document.createElement('output');value.textContent='50 %';
        row.append(label,level,value);root.append(row);rows.set(track.id,{check,level,value});
        check.addEventListener('change',()=>{
            const current=audio.snapshot().layers;const selected=check.checked?[...current,{pista:track.id,volumen:Number(level.value)}]:current.filter(l=>l.pista!==track.id);
            if(!selected.length||selected.length>3){check.checked=!check.checked;status.textContent='Selecciona entre uno y tres sonidos.';return;}
            audio.setLayers(selected);status.textContent='Mezcla actualizada.';
        });
        level.addEventListener('input',()=>audio.setLayerVolume(track.id,level.value));
    });
    const unsubscribe=audio.subscribe(state=>{
        rows.forEach((row,id)=>{const layer=state.layers.find(l=>l.pista===id);row.check.checked=Boolean(layer);row.level.disabled=!layer;if(layer){row.level.value=layer.volumen;row.value.textContent=layer.volumen+' %';}});
    });
    const form=document.getElementById('favorito-form'),name=document.getElementById('favorito-nombre'),save=document.getElementById('favorito-guardar');
    const list=document.getElementById('favoritos-lista'),message=document.getElementById('favoritos-estado'),retry=document.getElementById('favoritos-reintentar');
    let favorites=[],loaded=false;
    function render(){
        list.replaceChildren();
        favorites.forEach(favorite=>{
            const item=document.createElement('li'),title=document.createElement('strong'),description=document.createElement('p'),actions=document.createElement('div');actions.className='inicio-acciones';
            title.textContent=favorite.nombre;
            description.textContent=favorite.capas.map(l=>(audio.tracks.find(t=>t.id===l.pista)?.name||l.pista)+' '+l.volumen+' %').join(' + ');
            const play=document.createElement('button');play.type='button';play.className='boton boton-secundario';play.textContent='Escuchar';play.setAttribute('aria-label','Escuchar '+favorite.nombre);
            play.addEventListener('click',()=>audio.play({layers:favorite.capas,volume:favorite.volumen,duration:favorite.duracion}));
            const remove=document.createElement('button');remove.type='button';remove.className='boton boton-secundario';remove.textContent='Eliminar';remove.setAttribute('aria-label','Eliminar '+favorite.nombre);
            remove.addEventListener('click',async()=>{
                if(!await confirmarProducto('Eliminar favorito','Se eliminará «'+favorite.nombre+'» de tu cuenta.'))return;
                remove.disabled=true;
                try{await api('DELETE','/tablero/bienestar/favoritos/'+encodeURIComponent(favorite.id));favorites=favorites.filter(f=>f.id!==favorite.id);render();message.textContent='Favorito eliminado.';}
                catch(error){message.textContent=error.message;remove.disabled=false;}
            });
            actions.append(play,remove);item.append(title,description,actions);list.append(item);
        });
        if(!favorites.length)message.textContent='Aún no tienes favoritos. Crea una mezcla y guárdala con un nombre.';
    }
    async function load(){
        message.textContent='Cargando tus favoritos…';retry.hidden=true;save.disabled=true;
        try{const {data}=await api('GET','/tablero/bienestar/favoritos');favorites=data;loaded=true;render();if(favorites.length)message.textContent='Guardados en tu cuenta, disponibles en otros dispositivos.';}
        catch(error){message.textContent=error.message;retry.hidden=false;}
        finally{save.disabled=!loaded;}
    }
    form.addEventListener('submit',async event=>{
        event.preventDefault();if(save.disabled)return;
        if(favorites.length>=50){message.textContent='Elimina un favorito antes de guardar otro (máximo 50).';return;}
        const state=audio.snapshot(),payload={nombre:name.value.trim(),capas:state.layers,volumen:state.volume,duracion:state.duration};
        if(!payload.nombre||!state.layers.some(l=>l.volumen>0)){message.textContent='Escribe un nombre y da volumen al menos a una pista.';return;}
        save.disabled=true;message.textContent='Guardando favorito…';const id=crypto.randomUUID();
        try{await api('PUT','/tablero/bienestar/favoritos/'+id,payload);favorites.push({...payload,id});render();name.value='';message.textContent='Favorito guardado en tu cuenta.';}
        catch(error){message.textContent=error.message;}
        finally{save.disabled=false;}
    });
    retry.addEventListener('click',load);load();addEventListener('pagehide',unsubscribe);
})();
