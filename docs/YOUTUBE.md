# YouTube en Moodsitto

El panel se abre desde el minirreproductor o Cuidarme → Sonidos. El reproductor oficial conserva video, controles y marca de YouTube. Mínimo 200 × 200 px; 360 y 1440 px comprobados. Abrir el panel vacío no carga servicios externos. Abrir un enlace o buscar es una acción explícita; se enlazan privacidad de Google y condiciones de YouTube. La página establece Referrer-Policy mediante meta para identificar el origen ante el reproductor.

## Chat y reproducción

- «Reproduce https://youtu.be/ID»: abre un video con ID válido de un dominio oficial. El usuario pulsa Reproducir; respeta las restricciones de iPhone.
- «Busca música de piano» o «pon piano en YouTube»: consulta resultados oficiales y permite elegir; no inventa IDs ni asegura que suena antes de recibir el evento del reproductor.
- «Pausa», «repítela», «detente al terminar» y «detén la música»: órdenes explícitas locales sobre el video seleccionado. No se envía la conversación a Groq para estas acciones.
- Al terminar, se detiene de manera predeterminada. Con Repetir activo vuelve al principio del mismo video.
- Cerrar el panel, ocultar la pestaña o desplazar el video fuera de la zona visible pausa YouTube. En móvil, abrir el chat cierra y pausa el panel para no cubrir el video.
- El marco conserva el reproductor entre páginas. Los sonidos ambientales y YouTube se pausan entre sí. Cerrar sesión destruye el reproductor y limpia sus datos temporales.
- Un video restringido, eliminado, sin permiso de inserción o con error de red muestra un mensaje y un enlace para abrir el original.

## Configuración privada

YouTube Data API v3 debe estar habilitada en Google Cloud. Configurar `YOUTUBE_API_KEY` únicamente en `/etc/moodsitto-demo/api.env` del VPS (permisos 0600), después reiniciar solo `moodsitto-demo`. Desarrollo local: `.env` privado de APIcore en la copia servida. Nunca añadir la clave al frontend, repositorio, documentación, URLs públicas ni registros.

Restringir la clave a YouTube Data API v3 y a las IP de salida autorizadas del backend. El navegador no utiliza esa clave. Sin ella, reproducir enlaces sigue funcionando y la búsqueda explica que falta activarla. Se ha configurado una clave privada y se ha comprobado la búsqueda real; la configuración de restricciones se administra en Google Cloud.

Rutas autenticadas: GET `/youtube/status`, POST `/youtube/search` con `{query: string}`. Consulta de hasta 240 bytes UTF-8; máximo cinco resultados insertables, SafeSearch estricto. Límite de seis búsquedas por minuto y cuenta. La cuota diaria de Google puede agotarse; el error se devuelve sin el cuerpo del proveedor ni la clave. No se guardan búsquedas ni historial musical; los contadores solo conservan marcas de tiempo e ID de cuenta con hash. El destino de red es fijo y no admite URLs arbitrarias. Los resultados se pintan como texto, nunca HTML.

Referencias: https://developers.google.com/youtube/iframe_api_reference y https://developers.google.com/youtube/terms/developer-policies/
