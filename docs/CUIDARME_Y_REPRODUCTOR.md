# Cuidarme privado y reproductor compartido

Cuidarme se ofrece dentro de la sesión, sin enlaces funcionales en portada, contacto ni navegación legal pública. Una visita directa sin sesión devuelve al acceso y conserva el destino de retorno. Las herramientas se organizan en cinco pestañas con teclado y enlaces por hash: Respirar, Reflexionar, Sonidos, Recorridos y Conectar. Solo un panel permanece visible.

## Reproducción y navegación

```mermaid
flowchart LR
  P[espacio.html: marco persistente] --> A[Audio nativo MP3 compartido]
  P --> H[Chat, borrador y petición en memoria]
  P --> V[Vista interna del mismo origen]
  V --> I[Inicio]
  V --> E[Emociones]
  V --> G[Agenda]
  V --> F[Perfil]
  V --> C[Cuidarme]
  C --> A
```

Las páginas privadas cargan espacio-entrada.js. El marco conserva el motor de audio y cambia únicamente la vista interna, aislando los scripts de cada página. La dirección visible, los enlaces directos y Atrás siguen funcionando. Solo se aceptan páginas del mismo origen incluidas en una lista cerrada. La sesión se valida en auth.js y la API mantiene la autenticación y propiedad de los datos.

El audio se inicia únicamente por una acción del usuario. El minirreproductor permanece visible incluso detenido y ofrece ocho MP3, pausa/reanudación, volumen, detener y temporizador de 5 a 60 minutos. Siete ambientes CC0 de SpritePilot y una pista musical original se sirven desde Moodsitto. Los routers entregan audio/mpeg y rangos de bytes con respuestas 206/416 para reproducción móvil. Solo se publica el JSON de créditos expresamente permitido, no cualquier JSON del servidor. Los ajustes de Cuidarme y la barra comparten estado y se liberan suscripciones al cerrar una vista. El temporizador de respiración se pausa al abandonar su pestaña.

Cambiar entre secciones conserva los elementos de audio y la mezcla seleccionada. Se pueden combinar hasta tres pistas con ganancias individuales y volumen maestro; los favoritos se guardan en la cuenta. El minirreproductor flota contraído sin reservar una franja inferior y se amplía para acceder a todos los controles. Recargar, cerrar la pestaña o cerrar sesión detiene la escucha. Cada pestaña del navegador tiene su reproductor; no se crea una sesión de reproducción remota ni se guarda información clínica.

El chat también pertenece al marco. Las vistas delegan su botón Hablemos al único widget, por lo que conserva apertura, mensajes, borrador, consentimiento, elección de contexto y respuesta pendiente al navegar. No se escribe la conversación en localStorage, sessionStorage ni bases de datos. Se borra al recargar, cerrar la pestaña, cerrar sesión, vencer la sesión o comenzar una nueva conversación. Una respuesta 401 del marco limpia el chat y el audio y lleva al acceso. El aviso de privacidad refleja este ciclo de vida.

## Verificación

Recorrido real con cuenta sintética en localhost y HTTPS: exclusión de Cuidarme en portada, retorno al login, cuatro pestañas y teclado, preguntas de reflexión, mismo contexto de audio y tiempo creciente al recorrer cinco páginas, Atrás, pausa conservada al navegar, volumen, cambio de pista, sincronización, detener y salida de sesión. Vista revisada a 360 y 1440 px sin desbordamiento. Recursos y chat de Conectar comprobados sin enviar conversación.

Evidencia: cuidarme-reproductor-validacion.json. Credenciales y scripts con datos de la cuenta de prueba quedan fuera del repositorio y se eliminan al finalizar.

La revisión actual está documentada en CUATRO_MEJORAS_BIENESTAR.md y cuatro-mejoras-validacion.json: mezclas y favoritos, respiración ajustable, semana completa, recorridos e indicador de carga durante el acceso.
