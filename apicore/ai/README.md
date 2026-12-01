# Chat opcional con Groq

El usuario todavía no cuenta con una API key. La integración queda desactivada y
el frontend muestra su indisponibilidad sin inventar respuestas.

Configurar únicamente en `apicore/api/v1/php/.env` privado o en variables del
servidor: `GROQ_ENABLED=true`, `GROQ_API_KEY` y `GROQ_MODEL`. Nunca subir la clave
a Git ni incluirla en HTML/JavaScript. El modelo predeterminado es
`openai/gpt-oss-20b`; comprobar permisos, límites y costes de la cuenta antes de
activar. `GET /chat/status` y `POST /chat` requieren autenticación.

El cliente acepta consentimiento `moodsitto-groq-v1`, conserva los mensajes solo
en memoria y elimina su vista al salir. El backend admite mensajes alternados,
rechaza roles system/tool enviados por el cliente y acota tamaño, frecuencia y
tiempo. No consulta datos del diario. Los logs de acceso no guardan cuerpos.
El prompt de apoyo no sustituye evaluación clínica ni garantiza respuestas seguras
de un modelo remoto: el recorrido real con proveedor queda pendiente de la clave.

Referencias verificadas el 1 de diciembre de 2026:
[modelos](https://console.groq.com/docs/models),
[datos del proveedor](https://console.groq.com/docs/your-data).
