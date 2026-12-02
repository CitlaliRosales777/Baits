# Catálogo de la rueda de emociones

La referencia proporcionada para Moodsitto contiene seis emociones centrales, seis matices y seis palabras exteriores por emoción. El flujo presenta un nivel cada vez: emoción → uno o varios matices → una palabra exterior → intensidad y nota opcional.

El tercer paso muestra las mismas seis palabras exteriores de la emoción central, independientemente de los matices elegidos, conforme a la aclaración del usuario. `detalles` mantiene la correspondencia visual de la imagen; la interfaz reúne las seis entradas sin generar palabras nuevas.

Los códigos `miedo`, `enojo`, `tristeza`, `alegria`, `poder` y `paz` permanecen estables. Los nombres visibles son Miedo, Enfadado, Tristeza, Felicidad, Fuerza y Calma. Los registros anteriores conservan sus nombres, matices y palabras originales.

## Aplicar una actualización existente

Ejecutar `python mongodb/colecciones/06-aplicar-rueda-referencia.py` desde este repositorio en el equipo autorizado. Utiliza la conexión privada del respaldo externo, valida el catálogo, guarda primero una copia en `%LOCALAPPDATA%/Moodsitto/produccion/` y actualiza únicamente `nombre`, `matices` y `updated_at` de las seis cartas existentes con confirmación mayoritaria.

No inserta cartas, no cambia códigos, estado activo, iconos, colores ni orden y no modifica documentos del historial. `cartas-iniciales.json` incluye la misma definición para instalaciones nuevas. Las credenciales y copias privadas quedan fuera de Git.
