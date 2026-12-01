# Verificación de interfaz — 1 de diciembre de 2026

Versión comprobada en el servidor real `http://localhost:5500`, raíz pública
`C:/Users/kdl_m/Desktop/Baits-frontend/fronted/fronted`. El código de esta rama se
sincronizó con copia previa de cada archivo cambiado y sin reiniciar el servidor.

| Recorrido | Resultado observado |
|---|---|
| Inicio personal | 1440 y 360 px; navegación, agenda y registro prioritario sin desbordamiento. |
| Acceso | Mostrar/Ocultar cambia el tipo del campo; conserva nombre accesible. |
| Documentos | Privacidad, términos y contacto responden 200 y enlazan entre sí. |
| Público en ambos tamaños | Privacidad, términos, contacto, Cuidarme y registro: sin desbordamiento, tres enlaces legales. |
| Recordatorios | Apertura del diálogo, foco inicial y Escape con retorno al botón. CRUD confirmado por API con cuenta sintética. |
| Emociones | Catálogo real, selección Alegría/Entusiasmo y nota sintética. Un 503 conserva el borrador; el reintento guarda y aparece en historial incluso tras recargar. |
| Perfil | PATCH/GET e aislamiento por cuenta comprobados por API. |
| Cuidarme | Pausa voluntaria con inicio/reinicio; reflexión y recursos públicos. |
| Chat | 401 anónimo, 200 autenticado para disponibilidad, 400 sin consentimiento o con rol system, 503 sin clave. |
| API PHP | 83 pruebas y 779 aserciones; sintaxis JavaScript válida. |

La revisión visual independiente terminó con `disposition: ship` para las capturas
de inicio 1440/360, Cuidarme 360, detalle emocional 360, acceso 360 y privacidad/contacto
1440/360. Se conservó logo y cartas. Los avisos mecánicos de espaciado se contrastaron
con el CSS (`padding-block`) y las capturas; no implicaban un borde pegado al texto.

## Condiciones pendientes para lanzamiento público

El contacto `privacidad@moodsitto.example` y Equipo Moodsitto son ejemplos expresamente
identificados. Deben sustituirse por responsable y canal verificables, completar las
condiciones de conservación y habilitar un procedimiento real de recuperación de
contraseña. No se presenta un correo ficticio como operativo.

Groq quedó habilitado en la instancia local mediante un archivo privado ignorado
por Git. Se confirmó una respuesta real desde backend y desde la burbuja con mensajes
sintéticos; la evaluación clínica del apoyo emocional no forma parte de esta prueba.
El contexto personal requiere aceptación explícita y permite desactivarlo; requiere
consentimiento específico. El chat no ofrece diagnóstico ni atención de emergencia.

La verificación local no acredita HTTPS, envío de correo ni disponibilidad del
alojamiento público. La infraestructura tiene evidencia separada en db-manager.

## Agenda, burbuja y audio — actualización del mismo día

Mi inicio conserva saludo, resumen de pendientes de hoy y emociones recientes.
Mi agenda tiene ruta propia (`agenda.html`), calendario y CRUD. Los enlaces antiguos
`dashboard.html#agenda` redirigen a la agenda. La ruta es privada y admite retorno
tras iniciar sesión.

La burbuja está disponible en inicio, agenda, emociones, perfil y Cuidarme. Permite
minimizar y Escape devuelve el foco al botón. Su encabezado permanece visible al
desplazarse por una conversación larga. Se comprobó a 360/1440 px. La conversación
continúa solo dentro de esa página, no persiste al navegar. El consentimiento sigue
siendo obligatorio. `/.env` devuelve 404 y la clave no aparece en el HTML.

Cuidarme ofrece música ambiental original y lluvia sintetizadas con WebAudio.
No descarga pistas ni transmite datos de escucha. Se comprobaron ausencia de
reproducción automática, inicio de ambos sonidos, parada, cierre del contexto y
cambio de temporizador. Volumen inicial 20 %, máximo del control 60 %; duración
5/10/20 minutos. Salir de la página detiene el audio. La envolvente de ganancia
programada silencia al terminar aunque se retrasen los timers de una pestaña oculta.
No se promete un efecto terapéutico.

El fondo geométrico original usa SVG tenue; no sustituye el logo ni las cartas.

## Revisión de chat y agenda solicitada por el usuario

La burbuja muestra cabecera, mensajes y compositor; contexto y privacidad quedan
en un desplegable. La aceptación inicial explica el envío a Groq de mensajes,
emociones recientes y agenda. Después se oculta para dejar espacio al chat.
El servidor usa exclusivamente el sujeto autenticado y no admite seleccionar otra
cuenta desde el cliente. Límites explícitos: 20 registros emocionales y 50
recordatorios vigentes. No se afirma acceso a todo el historial. La conversación
mantiene todos sus turnos hasta 101 mensajes/60.000 caracteres y se borra al navegar.

Se verificó con datos sintéticos que Groq reconoce una actividad y el proyecto
mencionado en la nota emocional, también en un segundo turno de conversación.
La aceptación antigua v1 se rechaza; las fuentes no disponibles se distinguen
expresamente. La API pasó 88 pruebas con 821 aserciones.

La agenda incorpora semana con contadores por día, vista diaria con filtros
(todo/pendiente/completado), próximas actividades de siete días y acceso a Cuidarme.
Se comprobó crear desde el modal, filtrar, recuperar foco y adaptar a 360/1440 px.
Los próximos pendientes son ocurrencias reales según repetición y fechas.

Durante el recorrido hubo una pérdida temporal de SQL y un nuevo arranque observado
del HP a las 09:55 del 1 de diciembre (America/Tijuana). MariaDB conmutó automáticamente
al HP y la API volvió a HTTP200. No se ejecutaron reinicios de hosts ni runners.

## Mis emociones perfil y decoración dibujada

El registro organiza cartas y guía en dos columnas de contenido desde 75 rem; el mazo
usa tres cartas por fila desde 90 rem. El detalle mantiene matices, intensidad y notas.
El historial separa herramientas y resultados; en móvil Buscar y filtrar está plegado
al entrar. Las entradas distinguen emoción, intensidad, matices y nota, con etiquetas.
El perfil separa lectura de datos, edición, preferencias, privacidad y sesión. Incluye
lectura del teléfono de emergencia cuando existe. La validación del teléfono es
compatible con las expresiones Unicode del navegador.

Comprobaciones con cuenta sintética: catálogo real, guardado de emoción e historial,
búsqueda, PATCH de perfil confirmado por GET y recarga, 503 simulado que conserva el
borrador, foco al cancelar y preferencia de movimiento reducido. Se revisó a 360/1440px
sin desbordamiento. La revisión independiente terminó con disposition ship.

El fondo dibujado se generó expresamente para el proyecto, conserva transparencia y
contiene el prompt de origen incrustado. decoracion.js distribuye ocho motivos en
ambos ejes y CSS añade pequeños motivos a paneles de apoyo; no hay columnas de
ornamentos. La capa es inerte, no capta clics y se excluye del árbol accesible.

La documentación técnica se entrega enPDF A4 horizontal, con diagramas vectoriales,
modelo de datos, contratos, capturas sintéticas, recuperación y límites de operación.
