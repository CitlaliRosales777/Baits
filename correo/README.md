# Recuperación de contraseña mediante VPS y SMTP2GO

El flujo está implementado y probado tanto en MariaDB desechable como en la infraestructura real con una cuenta sintética. La migración está aplicada en el HP escritor y replicada en el VPS; el trabajador conecta con permisos restringidos. **El envío real sigue deshabilitado:** falta verificar un remitente real en SMTP2GO, configurar sus credenciales privadas y publicar las páginas bajo HTTPS. No se ha probado entrega en una bandeja real ni se han enviado correos a destinatarios inventados.

```mermaid
sequenceDiagram
    participant U as Persona
    participant W as Web Moodsitto
    participant A as API PHP
    participant D as MariaDB escritor
    participant V as Trabajador VPS
    participant S as SMTP2GO con TLS
    U->>W: Solicitar enlace con su correo
    W->>A: POST /auth/forgot-password
    A->>D: Transacción: límites + hash del token + cola cifrada
    A-->>W: Respuesta genérica sin confirmar si existe la cuenta
    V->>D: Reclamar mensaje con lease y SKIP LOCKED
    V->>S: STARTTLS + autenticación + correo
    V->>D: Confirmar envío y borrar payload
    U->>W: Abrir enlace con token en fragmento
    W->>W: Retirar fragmento de la barra de direcciones
    W->>A: POST /auth/reset-password
    A->>D: Bloquear usuario y token; cambiar contraseña, consumir enlaces y revocar sesiones
    A-->>W: Pedir inicio de sesión nuevo
```

## Archivos y configuración

- Migración pública: `mariadb/estructura/06-recuperacion-contrasena.sql`. Aplicar con binlog habilitado **solo en el escritor observado**. No modificar una réplica para eludir permisos.
- DDL privado preparado en `%LOCALAPPDATA%\Moodsitto\produccion\habilitar-correo.sql`: incluye la migración y las cuentas SMTP de permisos limitados. Nunca copiar este archivo al repositorio ni a una raíz web.
- VPS: `/opt/moodsitto-mailer/worker.py`, entorno Python aislado, servicio `moodsitto-mailer.service`. Sin listener HTTP ni servidor SMTP abierto.
- Configuración privada VPS: `/etc/moodsitto-mailer/config.json`, directorio 0700, archivo 0600 del usuario `moodsitto-mailer`. La plantilla pública contiene valores vacíos.
- API: `PASSWORD_RESET_ENABLED=false`, `PASSWORD_RESET_URL` y `PASSWORD_RESET_KEY` en su `.env` privado. La clave AES Base64 de 32 bytes coincide con `queue_key` del VPS y es independiente de JWT.
- Páginas: `recuperar.html` y `restablecer.html`. API: `POST /auth/forgot-password` con `Email`; `POST /auth/reset-password` con `Token` y `Password`.

## Activación pendiente

SMTP2GO exige para el registro una dirección de dominio privado/laboral y rechaza dominios públicos como Gmail, Outlook o Yahoo. Verificar un remitente individual no elimina ese requisito de registro. La aceptación de una dirección institucional depende de la validación del proveedor; no se inventa una empresa ni se requiere modificar el DNS institucional para verificar una sola dirección.

La migración se aplicó administrativamente en el escritor observado (HP, `server_id=2`) con binlog habilitado. Se comprobó su réplica en VPS, GTID final `0-2-307`. La prueba funcional creó y eliminó únicamente su cuenta sintética; antes y después permanecieron 22 usuarios y una sesión previa.

Ambos monitores MaxScale conservan `enforce_writable_master=true`. Se restaura la escritura del primario observado, sin fijar el HP como escritor permanente si mañana pasa a ser réplica. La configuración se validó antes de reiniciar los proxies de uno en uno; MariaDB y los runners no se reiniciaron. Se indujo `read_only=1` en el primario y se observó su recuperación automática. No se realizó un reinicio físico del HP. Evidencia: `docs/pruebas/mariadb-recuperacion-final.json`.

1. Crear la cuenta gratuita de [SMTP2GO](https://www.smtp2go.com/pricing/). En **Sending → Verified Senders**, verificar un dominio o un correo real controlado por el responsable. Crear credenciales SMTP en el proveedor. No usar el contacto `.example` de demostración.
2. Publicar ambas páginas y la API bajo HTTPS. La URL configurada debe terminar en `/restablecer.html`, sin query, fragmento ni credenciales. El sitio público debe dirigir sus peticiones `/api` a esta API PHP; no basta con publicar archivos estáticos.
3. Desde la laptop, ejecutar `correo/configurar-smtp.ps1 -Sender CORREO_REAL -ResetUrl URL_HTTPS_COMPLETA -SmtpUser USUARIO_SMTP`. La contraseña se solicita oculta. No pasarla en argumentos ni por chat. El script valida HTTPS y MariaDB, autentica con STARTTLS y envía una prueba únicamente al propio remitente. Activa la API al final, si el proveedor acepta el correo.
4. Verificar la llegada del mensaje y recuperar una cuenta propia de prueba. Confirmar rechazo de contraseña antigua y sesiones anteriores. Revisar también spam y reputación del remitente.

SMTP2GO gratuito permite 1.000 correos/mes, 200/día y 25/hora si no hay dominio verificado. La aplicación limita solicitudes a 20/hora y 28/día globales, 3/hora por correo y 20/hora por IP. Son ventanas fijas UTC: los límites del proveedor siguen prevaleciendo. Un consumo de presupuesto produce la misma respuesta genérica que una cuenta desconocida. No se revelan cuotas de cuentas individuales.

Fuentes oficiales: [plan gratuito](https://support.smtp2go.com/hc/en-gb/articles/223087947-Free-Plan?preview=true), [remitentes verificados](https://support.smtp2go.com/hc/en-gb/articles/9150216032537-Verified-Senders-Sender-Domain-vs-Single-Sender-Emails), [configuración SMTP](https://support.smtp2go.com/hc/en-gb/articles/12747932085145-Quick-Start-Guide), [criterios de recuperación OWASP](https://cheatsheetseries.owasp.org/cheatsheets/Forgot_Password_Cheat_Sheet.html).

## Seguridad y operación

Tokens aleatorios de 256 bits, duración de 15 minutos, hash SHA-256 persistido, un solo uso y vínculo al correo y hash de contraseña vigentes. Solo el enlace más reciente queda activo. No se inicia sesión automáticamente. El cambio, consumo de enlaces y revocación de sesiones forman una transacción sin reintento de commit incierto. Se mantiene el hash de contraseña compatible con la API existente.

El mensaje pendiente se cifra con AES-256-GCM y AAD de versión. El token no llega a logs, respuestas HTTP, query strings, storage del navegador ni trazas SMTP. El fragmento se retira en la página de restablecimiento y esta usa `no-referrer`/`noindex`. El trabajador elimina el payload tras envío, cancelación o fallo definitivo. Limpia tokens vencidos hace más de un día y límites caducados mientras esté activado.

Hay como máximo cinco intentos SMTP con espera creciente, lease de 120 segundos y validación de vigencia previa al envío. Los errores registrados son códigos genéricos. SMTP puede aceptar un mensaje y perderse su confirmación; un reintento podría duplicar el mismo enlace. El ID de mensaje es estable y el token sigue siendo de un solo uso. No se garantiza entrega exactamente una vez ni recepción en bandeja principal.

El servicio consume como máximo 96 MiB y 10 % de una CPU; no modifica ni reinicia runners del HP. Los proxies se alternan solo al conectar, nunca repitiendo una escritura incierta. El VPS es el único trabajador de correo instalado: una caída detiene entregas hasta recuperarlo y puede vencer enlaces pendientes. La cola sigue en MariaDB. No se afirma alta disponibilidad completa del correo.

`systemctl status moodsitto-mailer` y `journalctl -u moodsitto-mailer` muestran estado sin exponer destinatarios ni credenciales. Para detener entregas, poner `enabled=false` en el JSON privado y `PASSWORD_RESET_ENABLED=false` en la API. El trabajador relee configuración cada diez segundos. Antes de rotar la clave de cola, cancelar mensajes pendientes y consumir los enlaces activos; sincronizar después la nueva clave en API y VPS. Custodiar ambos archivos privados mediante el mecanismo de respaldo cifrado de la infraestructura.

## Pruebas realizadas

- Suite PHP: 91 pruebas y 856 aserciones.
- Infraestructura real: cola cifrada, contraseña cambiada, contraseña y sesión anteriores rechazadas, enlace de un solo uso y eliminación de la cuenta sintética. La cuenta del trabajador no puede leer ni modificar contraseñas.
- Ambos proxies admiten escritura/lectura/rollback; el monitor corrige automáticamente `read_only=1` en el primario. Mismos PID y horas de inicio de los runners antes y después.
- MariaDB 11.8.6 desechable: cuenta inexistente, hash persistido, expiración, uso único, límites, revocación de sesiones, cambio de correo/contraseña y rollback con fallo SQL inyectado.
- Dos procesos PHP concurrentes: exactamente uno consume el enlace; el otro recibe rechazo de enlace inválido. Se corrigió el error 1020 causado por un snapshot anterior al bloqueo.
- Trabajador con cuenta SQL restringida: descifrado interoperable PHP/Python, fallo SMTP simulado, reintento, borrado de payload, privacidad de logs y orden STARTTLS → login → envío. No es una prueba de entrega pública.
- Navegador real, 360/1440: enlace desde login, solicitud, cambio, mostrar/ocultar, token retirado, formulario completado, enlace ausente y fallo 503 sin perder el correo escrito. Contraseña anterior y sesión anterior rechazadas en HTTP.

Los scripts `tests/integration/password-reset.php`, `consume-reset.php` y `correo/test_worker.py` dependen de una instancia desechable enlazada exclusivamente a `127.0.0.1:13368`; nunca deben apuntarse a producción.

## Repetir las comprobaciones operativas

`habilitar-escritor.py` recibe por stdin las credenciales privadas de `apicoreMaria` y la lista de endpoints. Valida la configuración, conserva copias privadas de reversión y actualiza los proxies de uno en uno; no reinicia motores. No publica la API administrativa de MaxScale.

`probar-recuperacion-real.py` requiere que SMTP siga deshabilitado. Recibe las credenciales SQL por stdin, crea una cuenta con correo reservado `.invalid`, utiliza `solicitar-prueba.php` para emitir una solicitud cifrada y verifica el cambio mediante la API real. En su `finally` elimina exclusivamente esa cuenta y sus registros. No imprime tokens ni contraseñas. Este ensayo administrativo no prueba entrega de correo y no debe ejecutarse cuando SMTP ya esté activado.
