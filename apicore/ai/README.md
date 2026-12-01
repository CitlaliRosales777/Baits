# Chat opcional con Groq

La integración se activa únicamente cuando el operador configura una API key
privada. Sin ella, el frontend muestra su indisponibilidad sin inventar respuestas.
La instancia local se verificó con una respuesta real de Groq el 1 de diciembre
de 2026; la clave no forma parte de esta rama.

Configurar únicamente en `apicore/api/v1/php/.env` privado o en variables del
servidor: `GROQ_ENABLED=true`, `GROQ_API_KEY` y `GROQ_MODEL`. Nunca subir la clave
a Git ni incluirla en HTML/JavaScript. El modelo predeterminado es
`openai/gpt-oss-20b`; comprobar permisos, límites y costes de la cuenta antes de
activar. `GET /chat/status` y `POST /chat` requieren autenticación.

El cliente acepta consentimiento `moodsitto-groq-contexto-v2`, conserva los mensajes solo
en memoria y elimina su vista al salir. El backend admite mensajes alternados,
rechaza roles system/tool enviados por el cliente y acota tamaño, frecuencia y
tiempo. Con `context=true`, ContextoChat consulta emociones y agenda exclusivamente
para el usuario autenticado. Comparte hasta 20 registros emocionales con notas
acotadas y 50 recordatorios vigentes; omite credenciales, identificadores internos,
contactos y perfil. El cliente muestra una aceptación inicial explícita y permite
desactivar contexto personal. Los logs de acceso no guardan cuerpos.
El prompt de apoyo no sustituye evaluación clínica ni garantiza respuestas seguras
de un modelo remoto: la prueba técnica no constituye una evaluación clínica del proveedor.

Referencias verificadas el 1 de diciembre de 2026:
[modelos](https://console.groq.com/docs/models),
[datos del proveedor](https://console.groq.com/docs/your-data).

Para rotar una clave, revocarla en la consola de Groq y reemplazar `GROQ_API_KEY`
en el `.env` privado del servidor. Settings lee el archivo en cada solicitud PHP;
las variables reales del proceso tienen prioridad. No enviar claves por el chat.

La conversación admite hasta 101 mensajes alternados y 60.000 caracteres en total;
no descarta turnos silenciosamente. Los datos personales viajan como datos citados
en rol user, no como instrucciones de sistema. Si una fuente no está disponible,
el contexto lo marca expresamente en vez de simular un diario vacío. El modelo
puede interpretar mal fechas o contenido: no constituye una agenda de emergencia.

Validación: 88 pruebas y 821 aserciones, más respuesta real del proveedor con
agenda y emociones sintéticas, y segundo turno conservando la conversación.
La clave nunca se versiona. La conversación no se persiste entre páginas.
