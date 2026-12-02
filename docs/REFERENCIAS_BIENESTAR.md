# Referencias para evolucionar Moodsitto

Consulta de páginas oficiales el 2 de diciembre de 2026. Las propuestas son adaptaciones para Moodsitto; no implican copiar sus textos, diseños, código o grabaciones.

| Referencia y función observada | Aplicación propuesta | Prioridad y alcance |
| --- | --- | --- |
| [Noisli](https://www.noisli.com/features): combinación de sonidos, volumen por pista, favoritos y temporizador de sesiones. | Mezclar lluvia y bosque con controles independientes; guardar combinaciones como «Estudiar» y «Descansar». | Implementado: hasta tres de ocho pistas, niveles independientes, favoritos en la cuenta y temporizador. |
| [Calm](https://support.calm.com/hc/en-us/articles/360000069973-Calm-Breathing-Exercises-How-to-Adjust-Speed-Timers-Haptics-Vibrations): respiración visual con ritmo, duración y audio ajustables. | Selector de ritmo y señal visual o sonora opcional dentro de Respirar. | Implementado: inhalación/exhalación de 2 a 8 segundos, duración ajustable y señal opcional, sin retenciones. |
| [Moodfit](https://www.getmoodfit.com/mood-journal): búsqueda del diario, tendencias por día y hora, comparación con sueño y exportación. | Resumen semanal, con posibilidad futura de etiquetas de actividad y sueño. | Implementado el resumen completo por días y emociones; sueño y nuevas etiquetas quedan propuestos. |
| [Headspace](https://www.headspace.com/app): biblioteca por necesidades, recursos de sueño y programas guiados. | Recorridos breves para concentrarse o descansar, con textos originales en español. | Implementados dos recorridos con tres pasos, pausa y avance voluntario. |

## Orden recomendado

1. Favoritos de sonido y mezclas sencillas, aprovechando el reproductor ya persistente.
2. Cierre del día con reflexión breve y resumen emocional semanal.
3. Ritmo de respiración configurable y recorridos de dos a cinco minutos.
4. Etiquetas de actividad y sueño opcionales para explorar el propio historial.

La mejora central sería conectar las funciones existentes: registrar cómo llego, elegir una herramienta y volver a registrar cómo me siento después. Ese recorrido es una propuesta de producto; no se presenta como intervención terapéutica validada.

## Sonidos incorporados

Siete ambientes de [SpritePilot](https://spritepilot.com/free-game-assets/sound-effects/ambient) publicados bajo CC0: lluvia, mar, bosque, río, fogata, noche y viento. Una pista musical original renderizada para el proyecto. Los MP3 se sirven desde el mismo sitio, sin llamadas del reproductor a terceros. Procedencia, licencia y hashes: `fronted/fronted/audio/creditos.json`.

La reproducción usa HTMLAudioElement y una llamada a play() dentro del gesto del usuario. La interfaz solo muestra reproducción cuando el navegador la confirma; permite reintentar si se bloquea. Referencias técnicas: [MDN play()](https://developer.mozilla.org/en-US/docs/Web/API/HTMLMediaElement/play) y [Apple: audio y gesto del usuario](https://developer.apple.com/documentation/webkit/wkaudiovisualmediatypes/audio).

En iOS el volumen puede depender de los botones del dispositivo. La emulación móvil y WebKit permiten comprobar carga, decodificación, interacción y navegación; no verifican el altavoz ni la configuración de un teléfono físico.
