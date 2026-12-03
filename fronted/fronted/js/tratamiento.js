/* Preferencia explícita de la cuenta: confirma el servidor antes de mostrar que se guardó. */
(() => {
    'use strict';
    const form=document.getElementById('tratamiento-form');if(!form)return;
    const select=document.getElementById('tratamiento-ia'),button=document.getElementById('tratamiento-guardar'),status=document.getElementById('tratamiento-estado');
    async function load(){
        button.disabled=select.disabled=true;status.textContent='Consultando tu preferencia…';
        try{const {data}=await api('GET','/tablero/bienestar/tratamiento');select.value=data.tratamiento;status.textContent='Puedes cambiarla cuando quieras.';}
        catch(error){status.textContent=error.message;}
        finally{button.disabled=select.disabled=false;}
    }
    form.addEventListener('submit',async event=>{
        event.preventDefault();if(button.disabled)return;button.disabled=select.disabled=true;status.textContent='Guardando…';
        try{await api('PUT','/tablero/bienestar/tratamiento',{tratamiento:select.value});status.textContent='Preferencia guardada. La IA la usará en las próximas respuestas con contexto personal activo.';}
        catch(error){status.textContent=error.message;}
        finally{button.disabled=select.disabled=false;}
    });
    load();
})();
