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

Groq permanece desactivado por falta de clave, según lo solicitado. Su comportamiento
con proveedor real y la evaluación del apoyo emocional quedan pendientes de esa
configuración. La integración no envía automáticamente el diario y requiere
consentimiento específico. El chat no ofrece diagnóstico ni atención de emergencia.

La verificación local no acredita HTTPS, envío de correo ni disponibilidad del
alojamiento público. La infraestructura tiene evidencia separada en db-manager.
