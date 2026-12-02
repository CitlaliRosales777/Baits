/* Pausa voluntaria: no diagnostica, no impone ritmos ni registra información clínica. */
(() => {
    'use strict';
    const duracion = document.getElementById('duracion-pausa');
    const comenzar = document.getElementById('iniciar-pausa');
    const estado = document.getElementById('estado-pausa');
    const salida = document.getElementById('tiempo-pausa');
    const progreso = document.getElementById('avance-pausa');
    let restante = Number(duracion.value);
    let fin;
    let intervalo;
    function dibujar() {
        salida.textContent = `${Math.floor(restante / 60)}:${String(restante % 60).padStart(2, '0')}`;
        progreso.max = Number(duracion.value);
        progreso.value = progreso.max - restante;
    }
    function pausar() {
        if (!intervalo) return;
        restante = Math.max(0, Math.ceil((fin - performance.now()) / 1000));
        clearInterval(intervalo);
        intervalo = undefined;
        comenzar.textContent = 'Continuar pausa';
        duracion.disabled = false;
        estado.textContent = 'Pausa detenida. Continúa solo si quieres.';
        dibujar();
    }
    function reiniciar() {
        clearInterval(intervalo);
        intervalo = undefined;
        restante = Number(duracion.value);
        duracion.disabled = false;
        comenzar.textContent = 'Comenzar pausa';
        estado.textContent = 'Puedes detenerte en cualquier momento.';
        dibujar();
    }
    comenzar.addEventListener('click', () => {
        if (intervalo) { pausar(); return; }
        if (restante === 0) restante = Number(duracion.value);
        duracion.disabled = true;
        fin = performance.now() + restante * 1000;
        comenzar.textContent = 'Pausar';
        estado.textContent = 'Este momento es para ti. Respira como te resulte cómodo.';
        intervalo = setInterval(() => {
            restante = Math.max(0, Math.ceil((fin - performance.now()) / 1000));
            dibujar();
            if (restante === 0) {
                clearInterval(intervalo);
                intervalo = undefined;
                duracion.disabled = false;
                comenzar.textContent = 'Hacer otra pausa';
                estado.textContent = 'El tiempo terminó. Puedes observar cómo te sientes, sin esperar una respuesta concreta.';
            }
        }, 250);
    });
    duracion.addEventListener('change', reiniciar);
    document.getElementById('reiniciar-pausa').addEventListener('click', reiniciar);
    // Evita que una pestaña oculta complete el ejercicio sin presencia del usuario.
    document.addEventListener('visibilitychange', () => { if (document.hidden) pausar(); });
    document.addEventListener('moodsitto:cuidarme-cambio', evento => { if (evento.detail !== 'pausa') pausar(); });
    addEventListener('pagehide', () => clearInterval(intervalo));
    dibujar();
})();
