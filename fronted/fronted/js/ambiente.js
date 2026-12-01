/* Audio original sintetizado localmente. Solo comienza mediante una acción del usuario. */
(() => {
    'use strict';
    const boton = document.getElementById('audio-reproducir');
    if (!boton) return;
    const ambiente = document.getElementById('audio-ambiente');
    const volumen = document.getElementById('audio-volumen');
    const duracion = document.getElementById('audio-duracion');
    const estado = document.getElementById('audio-estado');
    let contexto, salida, intervalo, fin, proximaNota, paso = 0, ocupado = false;
    const acordes = [[146.83, 220, 261.63], [130.81, 196, 293.66], [174.61, 220, 261.63], [130.81, 196, 261.63]];

    function detener(mensaje = 'El audio está detenido.') {
        clearInterval(intervalo);
        intervalo = undefined;
        if (contexto) {
            const anterior = contexto;
            // El cierre del contexto también libera todas sus fuentes y buffers.
            salida.gain.cancelScheduledValues(anterior.currentTime);
            salida.gain.setTargetAtTime(0, anterior.currentTime, .08);
            setTimeout(() => { anterior.close().catch(() => {}); }, 350);
            contexto = undefined;
        }
        boton.textContent = 'Reproducir';
        boton.setAttribute('aria-pressed', 'false');
        estado.textContent = mensaje;
    }

    function programarMusica() {
        // Acordes espaciados y envolventes suaves, sin muestras ni pistas externas.
        while (proximaNota < contexto.currentTime + 10) {
            for (const frecuencia of acordes[paso % acordes.length]) {
                const tono = contexto.createOscillator();
                const envolvente = contexto.createGain();
                tono.type = 'sine'; tono.frequency.value = frecuencia;
                envolvente.gain.setValueAtTime(0, proximaNota);
                envolvente.gain.linearRampToValueAtTime(.12, proximaNota + 2);
                envolvente.gain.linearRampToValueAtTime(0, proximaNota + 9);
                tono.connect(envolvente).connect(salida);
                tono.start(proximaNota); tono.stop(proximaNota + 9.1);
                tono.onended = () => { tono.disconnect(); envolvente.disconnect(); };
            }
            proximaNota += 8; paso++;
        }
    }

    function lluvia() {
        const buffer = contexto.createBuffer(1, contexto.sampleRate * 4, contexto.sampleRate);
        const muestras = buffer.getChannelData(0);
        let anterior = 0;
        // Ruido filtrado de baja amplitud; el buffer comienza y termina cerca de cero.
        for (let i = 0; i < muestras.length; i++) {
            anterior = (anterior + .04 * (Math.random() * 2 - 1)) / 1.04;
            muestras[i] = anterior * 3 * Math.min(1, i / 500, (muestras.length - i) / 500);
        }
        const fuente = contexto.createBufferSource();
        const filtro = contexto.createBiquadFilter();
        fuente.buffer = buffer; fuente.loop = true;
        filtro.type = 'lowpass'; filtro.frequency.value = 2400;
        fuente.connect(filtro).connect(salida); fuente.start();
    }

    async function iniciar() {
        const Audio = window.AudioContext || window.webkitAudioContext;
        if (!Audio) { estado.textContent = 'Este navegador no admite el reproductor. Puedes usar las demás herramientas.'; return; }
        const nuevoContexto = new Audio();
        contexto = nuevoContexto;
        salida = contexto.createGain();
        salida.gain.value = Number(volumen.value) / 100;
        salida.connect(contexto.destination);
        await contexto.resume();
        // Una navegación durante resume no debe reactivar el sonido de una página abandonada.
        if (contexto !== nuevoContexto) return;
        proximaNota = contexto.currentTime + .1; paso = 0;
        fin = performance.now() + Number(duracion.value) * 60000;
        // La envolvente de audio corta el sonido incluso si la pestaña retrasa sus timers.
        salida.gain.setTargetAtTime(0, contexto.currentTime + Number(duracion.value) * 60 - .3, .05);
        if (ambiente.value === 'lluvia') lluvia(); else programarMusica();
        boton.textContent = 'Detener audio'; boton.setAttribute('aria-pressed', 'true');
        estado.textContent = `${ambiente.selectedOptions[0].textContent}. Se detendrá en ${duracion.value} minutos.`;
        intervalo = setInterval(() => {
            if (performance.now() >= fin) { detener('El tiempo de escucha terminó.'); return; }
            if (contexto && ambiente.value === 'musica') programarMusica();
        }, 1000);
    }

    boton.addEventListener('click', async () => {
        if (ocupado) return;
        if (contexto) { detener(); return; }
        ocupado = true;
        try { await iniciar(); }
        catch { detener('No pudimos iniciar el audio. Vuelve a pulsar Reproducir.'); }
        finally { ocupado = false; }
    });
    volumen.addEventListener('input', () => {
        document.getElementById('audio-volumen-valor').textContent = `${volumen.value} %`;
        if (contexto) salida.gain.setTargetAtTime(Number(volumen.value) / 100, contexto.currentTime, .1);
    });
    // Cambiar los ajustes detiene el audio; el usuario decide cuándo volver a escuchar.
    [ambiente, duracion].forEach(control => control.addEventListener('change', () => detener('Ajuste actualizado. Pulsa Reproducir cuando quieras.')));
    addEventListener('pagehide', () => detener());
})();
