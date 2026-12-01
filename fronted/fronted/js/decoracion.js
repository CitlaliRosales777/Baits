/* Dibujos originales distribuidos de forma irregular; capa inerte sin controles ni contenido. */
(() => {
    if(document.querySelector('.decoracion-sitio')) return;
    const capa=document.createElement('div');capa.className='decoracion-sitio';
    capa.setAttribute('aria-hidden','true');capa.inert=true;
    for(const nombre of ['flor','nube','estrella','corazon','libro','ramita','estrella-pequena','corazon-pequeno']){
        const dibujo=document.createElement('span');dibujo.className='dibujo-fondo dibujo-'+nombre;capa.append(dibujo);
    }
    document.body.prepend(capa);
})();
