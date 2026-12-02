# Bienestar, mezclas y resumen semanal

Implementación del 2 de diciembre de 2026. Todo pertenece al espacio autenticado de Moodsitto.

## Recorridos de uso

- **Inicio → Tu semana emocional:** siete días de lunes a domingo, registros y emociones anotadas. Anterior/Siguiente permite revisar semanas. Los días sin registros no representan una emoción ni una puntuación de salud.
- **Cuidarme → Sonidos → Mezclar sonidos:** hasta tres pistas simultáneas y volumen independiente. Guardar favorito conserva nombre, mezcla, volumen general y duración en la cuenta. Mis favoritos permite escuchar o eliminar.
- **Cuidarme → Respirar:** modo libre o guía visual; inhalación y exhalación de dos a ocho segundos, sin retención, con duración de uno, tres, cinco o diez minutos. Señal sonora opcional. Cambiar de herramienta o esconder la pestaña pausa el ejercicio.
- **Cuidarme → Recorridos:** Concentrarme (cinco minutos) y Descansar (cuatro), con tres pasos originales, pausa, avance voluntario y salida. Completar ofrece registrar una emoción; nunca escribe en el diario automáticamente.

## Audio y navegación

El control flotante está contraído al abrir y puede ampliarse. La vista ocupa todo el alto del navegador: no se reserva una franja inferior. La navegación y el chat conservan su estado. El contenido deja margen de desplazamiento para acceder al footer y a los controles que queden detrás del reproductor.

En móvil, Ampliar → Ajustes → Ocultar en móvil retira únicamente el control visual y conserva la escucha. Cuidarme → Sonidos → Mostrar minirreproductor lo recupera. La preferencia dura en esta pestaña, incluso tras recargar, y no oculta los controles de escritorio.

Cada pista usa un HTMLAudioElement. Cuando existe Web Audio, sus fuentes pasan por ganancias individuales y una ganancia maestra; se normaliza la suma de niveles para que añadir pistas no multiplique bruscamente el volumen. La llamada a resume y los play se ejecutan dentro del gesto de reproducción. Se conserva el respaldo nativo en navegadores sin AudioContext. Los MP3 se normalizaron con objetivo -18 LUFS y pico verdadero máximo -2 dBTP; los hashes de originales y derivados están en audio/creditos.json. Los archivos conservan la licencia de origen.

Los controles de prueba directa de Sonidos permiten usar la reproducción nativa del dispositivo. La prueba se detiene al salir y al iniciar otra escucha. En iPhone también intervienen el volumen físico, la salida seleccionada y las políticas del navegador; las pruebas automatizadas no certifican el altavoz del teléfono.

Las ocho pistas tienen ahora diez minutos. Se extienden con cruces entre cola y cabecera de 1,5 segundos, se normalizan y se aplica un fundido de salida después de normalizar para que el ajuste automático no lo deshaga. Se verificó la reducción de energía en el final decodificado de cada MP3. El temporizador también programa una caída gradual de tres segundos en la ganancia maestra; el respaldo nativo reduce el volumen antes de detenerse. El Nginx aislado entrega estas pistas con rangos de bytes sin ocupar procesos PHP.

## Forma de trato de la IA

El registro y Mi perfil permiten elegir femenino, masculino, neutro o sin especificar. Se guarda exclusivamente ese enum en bienestar_preferencias, por cuenta autenticada. No se deduce ni se registra sexo biológico. La elección se comparte con Groq solo con contexto personal activo y consentimiento moodsitto-groq-contexto-v3. La instrucción de sistema adapta la gramática, permite correcciones de la propia persona y prohíbe deducir capacidades, necesidades o consejos mediante estereotipos. Sin preferencia o sin contexto utiliza formas sin marcas de género.

En el registro, una elección explícita se confirma en el servidor antes de abrir el dashboard. La preferencia pendiente guarda temporalmente en sessionStorage solo ID de la cuenta nueva y enum, nunca contraseña. Si falla el acceso o la escritura, se reintenta desde el login sin repetir POST /users. El ID del token debe coincidir con el pendiente para evitar aplicar la elección de otra cuenta. Tras confirmar se borra ese dato temporal. Sin especificar no exige escritura adicional.

GET/PUT /tablero/bienestar/tratamiento lee o guarda esa elección. La migración 09-preferencia-tratamiento.js crea validador y permisos mínimos, incorporada en 08-aplicar-bienestar.py. El perfil y el aviso de privacidad explican su uso; no se envían los demás datos del perfil.

El indicador de carga aparece durante la autenticación real y hasta abrir la vista interior. Un error de acceso retira el indicador y devuelve el mensaje al formulario.

La carga utiliza el logo y nombre originales en tamaño grande, con un ciclo suave de zoom de 2,8 segundos. Ocho frases propias se eligen al azar sin repetir la anterior y cambian cada 4,5 segundos si la espera continúa. La frase se conserva al pasar del acceso al marco privado, sin añadir esperas artificiales. La animación se desactiva con movimiento reducido del sistema o del perfil. Solo se conservan índices de frase en la pestaña, sin información personal.

## Contratos y persistencia

| Contrato autenticado | Comportamiento |
| --- | --- |
| GET /tablero/bienestar/favoritos | Devuelve hasta 50 favoritos de la cuenta del token. |
| PUT /tablero/bienestar/favoritos/{uuid} | Valida nombre (1–40), de una a tres pistas distintas de la lista cerrada, niveles 0–100, volumen general y duración permitida. Reintentar el mismo UUID actualiza ese favorito. |
| DELETE /tablero/bienestar/favoritos/{uuid} | Borra únicamente la clave compuesta cuenta:UUID. |
| GET /tablero/resumen-semanal?semana=YYYY-MM-DD | Semana cuyo inicio sea lunes, actual o hasta 104 semanas anteriores. Zona America/Tijuana; intervalo semiabierto de medianoche local a la siguiente. |

MongoDB guarda favoritos en bienestar_favoritos. La migración aditiva 07-bienestar-favoritos.js aplica validador, índice por usuario/nombre y permisos mínimos al rol actual de APIcore, con confirmación de mayoría y sin reiniciar nodos. MariaDB continúa atendiendo cuentas y agenda.

El resumen consulta las dos semanas completas directamente en el historial de MongoDB; no depende de las 100 entradas del listado del diario. Proyecta fecha y nombres de emociones, excluye notas y no envía datos al proveedor de IA. Respiración y recorridos conservan solo estado temporal de la pestaña; al recargar se reinician. El recorrido se pausa al abandonar su vista y permite retomarlo al volver dentro del marco. Los favoritos sobreviven al cierre de sesión porque pertenecen a la cuenta.

## Validación

Pruebas unitarias de esquema, duplicados, URLs externas, volúmenes y semana con cambio de horario (169 horas UTC). Integración real con dos cuentas sintéticas: CRUD, aislamiento de lectura/borrado, rechazo de datos inválidos, 105 registros semanales y límites de medianoche local. La cuenta vacía devuelve siete días con cero registros.

Navegador: carga real del login, mezcla de tres MP3, señal posterior a ganancia y silencio al poner volumen cero en Chromium, respaldo nativo en WebKit de Windows, persistencia tras recargar, navegación, guía de respiración y dos recorridos. Los avances largos de los temporizadores se comprueban con reloj controlado; red, datos y audio utilizan servicios reales. Revisión a 360 y 1440 px. Evidencia final en cuatro-mejoras-validacion.json.
