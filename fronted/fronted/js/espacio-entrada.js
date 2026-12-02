/* Mantiene una única sesión de reproducción mientras se recorren las páginas privadas. */
(() => {
    'use strict';
    if (window.top !== window.self || !sessionStorage.getItem('moodsitto_apicore_token')) return;
    const destino = location.pathname + location.search + location.hash;
    document.documentElement.hidden = true;
    location.replace('espacio.html?vista=' + encodeURIComponent(destino));
})();
