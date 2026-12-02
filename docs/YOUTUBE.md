# Música de YouTube y conversación en Moodsitto

Las canciones se eligen desde tarjetas dentro del chat. No hay formulario ni panel de YouTube vacío. Al pulsar una canción se abre un recuadro con el video oficial visible, controles nativos, Repetir y enlace al original. La búsqueda usa YouTube Data API v3. Los títulos y canales se muestran como texto, nunca HTML. No hay descargas ni separación de audio/video.

## Conversación y mood

Groq devuelve JSON validado con `reply` y `music:null|{mood}`. Solo admite calma, alegría, descanso, concentración y compañía. El cliente transforma ese valor en una consulta genérica de un catálogo cerrado: no envía notas, identidad, agenda, texto emocional ni consultas libres propuestas por el modelo a Google. La respuesta es natural y las canciones aparecen directamente; no hay tutoriales de comandos ni otra pregunta para confirmar lo ya pedido.

El consentimiento `moodsitto-groq-musica-v4` explica el uso de Groq y las búsquedas genéricas de YouTube. Después de aceptarlo, una sugerencia pertinente muestra hasta tres canciones reales. Un clic en una canción intenta reproducirla. Si el navegador exige otro gesto, el control nativo del video permite iniciarla; no se afirma que suena sin el evento PLAYING. Abrir el chat vacío no conecta con YouTube.

En IA → Música y privacidad puede activarse Reproducir sugerencias musicales automáticamente, desactivado inicialmente y solo para esta pestaña. Entonces la IA puede seleccionar un ambiente adecuado y se busca, selecciona e intenta reproducir una canción real sin otro diálogo. Rechazar música cancela búsquedas pendientes y desactiva esa opción. No sustituye atención emocional o de emergencia por canciones; el prompt prioriza seguridad ante crisis.

Las órdenes explícitas también funcionan: «pon la canción River Flows in You» muestra tarjetas con resultados reales, un enlace oficial abre ese video, «pausa», «repítela», «detente al terminar» y «detén la música» controlan el video seleccionado. No se envían a Groq las órdenes locales. Nueva conversación cancela sugerencias pendientes. La conversación y selección no se guardan en bases de datos.

## Reproductor visible

Mínimo 200 × 200 px, con controles y marca oficiales. La página establece meta Referrer-Policy strict-origin-when-cross-origin para identificar el origen. Cerrar el recuadro, ocultar la pestaña o desplazar el video fuera de la zona visible pausa la reproducción. El recuadro está en la misma esquina derecha que el chat. Abrir el chat lo superpone al video, pausa la reproducción y vuelve inertes sus controles. Al minimizar el chat reaparece la selección en pausa, sin perder la canción ni reiniciar automáticamente. El botón Tu canción permite reabrir una selección previa; no aparece antes de elegir música.

El marco conserva el reproductor al cambiar de sección. Sonidos ambientales y YouTube se pausan entre sí. Al terminar se detiene por defecto; con Repetir activado vuelve al inicio. Cerrar sesión destruye el reproductor. Los videos eliminados, restringidos o sin permiso de inserción muestran un error y un enlace al original.

## Configuración privada y contrato

Habilitar YouTube Data API v3 en Google Cloud. Guardar `YOUTUBE_API_KEY` solo en `/etc/moodsitto-demo/api.env` del VPS, permisos 0600; reiniciar únicamente `moodsitto-demo` después de cambiarla. Desarrollo: `.env` privado de APIcore en la copia servida. La clave configurada se comprobó con búsquedas reales; nunca se añade al frontend, Git, documentación ni registros. Restringirla en Google Cloud a esa API y a las IP de salida autorizadas del backend.

Rutas autenticadas: GET `/youtube/status`, POST `/youtube/search` con `{query:string}`. Límite: 240 bytes UTF-8, cinco resultados insertables, SafeSearch estricto, seis búsquedas/minuto/cuenta. La cuota diaria de Google puede agotarse. Los errores nunca incluyen cuerpo del proveedor ni clave. El destino de red es fijo. Los contadores guardan marcas de tiempo e ID de cuenta con hash, sin búsquedas. Sin clave, los enlaces siguen funcionando y las tarjetas muestran indisponibilidad de búsqueda.

Referencias: https://developers.google.com/youtube/iframe_api_reference · https://developers.google.com/youtube/terms/developer-policies/ · https://console.groq.com/docs/structured-outputs
