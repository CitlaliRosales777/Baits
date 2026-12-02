# Cuidarme privado y reproductor compartido

Cuidarme se ofrece dentro de la sesión, sin enlaces funcionales en portada, contacto ni navegación legal pública. Una visita directa sin sesión devuelve al acceso y conserva el destino de retorno. Las herramientas se organizan en cuatro pestañas con teclado y enlaces por hash: Respirar, Reflexionar, Sonidos y Conectar. Solo un panel permanece visible.

## Reproducción y navegación

```mermaid
flowchart LR
  P[espacio.html: marco persistente] --> A[AudioContext compartido]
  P --> V[Vista interna del mismo origen]
  V --> I[Inicio]
  V --> E[Emociones]
  V --> G[Agenda]
  V --> F[Perfil]
  V --> C[Cuidarme]
  C --> A
```

Las páginas privadas cargan espacio-entrada.js. El marco conserva el motor de audio y cambia únicamente la vista interna, aislando los scripts de cada página. La dirección visible, los enlaces directos y Atrás siguen funcionando. Solo se aceptan páginas del mismo origen incluidas en una lista cerrada. La sesión se valida en auth.js y la API mantiene la autenticación y propiedad de los datos.

El audio se inicia únicamente por una acción del usuario. Música y lluvia se sintetizan localmente; no se descargan pistas externas. El reproductor inferior ofrece pista, pausa/reanudación, volumen y detener. Los ajustes de Cuidarme y la barra comparten estado y se liberan suscripciones al cerrar una vista. El temporizador de respiración se pausa al abandonar su pestaña.

Cambiar entre secciones conserva el mismo AudioContext. Recargar, cerrar la pestaña o cerrar sesión lo detiene. Cada pestaña del navegador tiene su reproductor; no se crea una sesión de reproducción remota ni se guarda información clínica.

## Verificación

Recorrido real con cuenta sintética en localhost y HTTPS: exclusión de Cuidarme en portada, retorno al login, cuatro pestañas y teclado, preguntas de reflexión, mismo contexto de audio y tiempo creciente al recorrer cinco páginas, Atrás, pausa conservada al navegar, volumen, cambio de pista, sincronización, detener y salida de sesión. Vista revisada a 360 y 1440 px sin desbordamiento. Recursos y chat de Conectar comprobados sin enviar conversación.

Evidencia: cuidarme-reproductor-validacion.json. Credenciales y scripts con datos de la cuenta de prueba quedan fuera del repositorio y se eliminan al finalizar.
