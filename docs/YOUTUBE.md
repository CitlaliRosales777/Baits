# Música de YouTube y conversación en Moodsitto

Las canciones se eligen desde tarjetas dentro del chat. No hay formulario ni panel de YouTube vacío. Al pulsar una canción se abre un recuadro con el video oficial visible, controles nativos, Repetir y enlace al original. La búsqueda solo consulta YoutubeCatalog: seis videos de piano e instrumental aprobados por ID, con metadatos verificados mediante YouTube Data API v3. No existe búsqueda libre en el sitio. Los títulos y canales se muestran como texto, nunca HTML. No hay descargas ni separación de audio/video.

## Conversación y mood

Groq devuelve JSON validado con `reply` y `music:null|{mood}`. Solo admite calma, alegría, descanso, concentración y compañía. El cliente transforma ese valor en una consulta genérica de un catálogo cerrado: no envía notas, identidad, agenda, texto emocional ni consultas libres propuestas por el modelo a Google. La respuesta es natural y las canciones aparecen directamente; no hay tutoriales de comandos ni otra pregunta para confirmar lo ya pedido.

El consentimiento `moodsitto-groq-musica-v4` explica el uso de Groq y las búsquedas genéricas de YouTube. Después de aceptarlo, una sugerencia pertinente muestra hasta tres canciones reales. Un clic en una canción intenta reproducirla. Si el navegador exige otro gesto, el control nativo del video permite iniciarla; no se afirma que suena sin el evento PLAYING. Abrir el chat vacío no conecta con YouTube.

En IA → Música y privacidad puede activarse Reproducir sugerencias musicales automáticamente, desactivado inicialmente y solo para esta pestaña. Entonces la IA puede seleccionar un ambiente adecuado y se busca, selecciona e intenta reproducir una canción real sin otro diálogo. Rechazar música cancela búsquedas pendientes y desactiva esa opción. No sustituye atención emocional o de emergencia por canciones; el prompt prioriza seguridad ante crisis.

Las órdenes explícitas también funcionan: «pon la canción River Flows in You» muestra tarjetas con resultados reales, un enlace oficial abre ese video, «pausa», «repítela», «detente al terminar» y «detén la música» controlan el video seleccionado. No se envían a Groq las órdenes locales. Nueva conversación cancela sugerencias pendientes. La conversación y selección no se guardan en bases de datos.

## Reproductor visible

Mínimo 200 × 200 px, con controles y marca oficiales. La página establece meta Referrer-Policy strict-origin-when-cross-origin para identificar el origen. Cerrar el recuadro, ocultar la pestaña o desplazar el video fuera de la zona visible pausa la reproducción. El video se coloca encima del chat cuando ambos están abiertos. El chat utiliza el espacio restante y el video conserva al menos 200 × 200 px; abrir, minimizar o escribir no pausa la música ni vuelve a crear el iframe. La distribución responde a cambios de ventana y visualViewport. En ventanas bajas se simplifica la cabecera del video y Cerrar música pasa al encabezado del chat. Cerrar el video o dejar de verlo sí pausa; nunca se reproduce tapado. El botón Tu canción permite reabrir una selección previa; no aparece antes de elegir música.

El marco conserva el reproductor al cambiar de sección. Sonidos ambientales y YouTube se pausan entre sí. Al terminar se detiene por defecto; con Repetir activado vuelve al inicio. Cerrar sesión destruye el reproductor. Los videos eliminados, restringidos o sin permiso de inserción muestran un error y un enlace al original.

## Configuración privada y contrato

Habilitar YouTube Data API v3 en Google Cloud. Guardar `YOUTUBE_API_KEY` solo en `/etc/moodsitto-demo/api.env` del VPS, permisos 0600; reiniciar únicamente `moodsitto-demo` después de cambiarla. Desarrollo: `.env` privado de APIcore en la copia servida. La clave configurada se comprobó con búsquedas reales; nunca se añade al frontend, Git, documentación ni registros. Restringirla en Google Cloud a esa API y a las IP de salida autorizadas del backend. La búsqueda de usuarios ya no usa la clave ni sale a Google; se conserva solo para mantenimiento editorial de metadatos.

Rutas autenticadas: GET `/youtube/status`, POST `/youtube/search` con `{query:string}`. Límite: 240 bytes UTF-8, hasta cinco coincidencias del catálogo aprobado y seis consultas/minuto/cuenta. Artistas ajenos, consultas sin coincidencias y enlaces con IDs no aprobados se rechazan; el frontend vuelve a comprobar el ID si el reproductor cambia de video. La cuota diaria de Google puede agotarse. Los errores nunca incluyen cuerpo del proveedor ni clave. El destino de red es fijo. Los contadores guardan marcas de tiempo e ID de cuenta con hash, sin búsquedas. Sin clave, los enlaces siguen funcionando y las tarjetas muestran indisponibilidad de búsqueda.

Referencias: https://developers.google.com/youtube/iframe_api_reference · https://developers.google.com/youtube/terms/developer-policies/ · https://console.groq.com/docs/structured-outputs

Catálogo inicial: River Flows in You (YirumaVEVO), dos versiones de Nuvole Bianche (LudovicoEinaudiVEVO), Distant Worlds y Distant Worlds III (Purrple Cat), Peaceful piano (Lofi Girl). Cada incorporación exige revisión editorial, verificación de canal/ID, permiso de inserción y prueba. Es una selección para el producto, no una garantía clínica.
