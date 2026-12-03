/* Carga de marca compartida: frases aleatorias y continuidad entre acceso y espacio privado. */
(() => {
    'use strict';
    const frases=[
        'Lo que sientes merece un espacio.',
        'Aquí puedes ir a tu ritmo.',
        'Un momento para ti también cuenta.',
        'No hace falta tener todas las respuestas.',
        'Date un momento para escucharte.',
        'Cada emoción tiene un lugar aquí.',
        'Puedes empezar con un pequeño paso.',
        'Haz espacio para ti, sin prisa.'
    ];
    const pendiente='moodsitto_frase_carga',ultima='moodsitto_ultima_frase_carga',activos=new Map();
    function leer(clave){const valor=sessionStorage.getItem(clave);if(valor===null)return -1;const indice=Number(valor);return Number.isInteger(indice)&&indice>=0&&indice<frases.length?indice:-1;}
    function elegir(){
        // Excluir la última evita repetir la misma frase en cargas consecutivas.
        const anterior=leer(ultima),opciones=frases.map((_,i)=>i).filter(i=>i!==anterior);
        const indice=opciones[Math.floor(Math.random()*opciones.length)];sessionStorage.setItem(ultima,String(indice));return indice;
    }
    function dibujarFrase(elemento,indice){elemento.querySelector('.carga-frase').textContent=frases[indice];sessionStorage.setItem(pendiente,String(indice));}
    function detener(elemento){if(activos.has(elemento)){clearInterval(activos.get(elemento));activos.delete(elemento);}}
    function mostrar(elemento,{continuar=false}={}){
        detener(elemento);
        // Solo marcado fijo y textos propios: nunca se inserta contenido de cuenta en esta pantalla.
        elemento.innerHTML='<div class="carga-marca"><img class="carga-logo" src="img/moodsitto-logo.svg" alt="" width="190" height="190"><img class="carga-nombre" src="img/moodsitto-nombre.webp" alt="Moodsitto" width="320" height="74"></div><p class="carga-frase"></p><span class="carga-indicacion">Preparando tu espacio…</span>';
        elemento.setAttribute('role','status');elemento.setAttribute('aria-label','Cargando tu espacio');
        elemento.classList.toggle('carga-sin-movimiento',localStorage.getItem('moodsitto_movimiento')==='reducido');
        const guardada=continuar?leer(pendiente):-1;dibujarFrase(elemento,guardada>=0?guardada:elegir());elemento.hidden=false;
        // En esperas largas también cambia la frase, sin retrasar artificialmente la navegación.
        activos.set(elemento,setInterval(()=>{if(elemento.hidden||!elemento.isConnected){detener(elemento);return;}dibujarFrase(elemento,elegir());},4500));
    }
    function ocultar(elemento){detener(elemento);elemento.hidden=true;sessionStorage.removeItem(pendiente);}
    window.MoodsittoCarga={mostrar,ocultar};
    // Se conserva únicamente el índice de la frase para el cambio de documento, sin datos personales.
    addEventListener('pagehide',()=>{activos.forEach(clearInterval);activos.clear();});
})();
