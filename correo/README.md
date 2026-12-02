# Recuperación de contraseña mediante VPS y SMTP2GO

El flujo está implementado y probado en MariaDB desechable. **El envío real sigue deshabilitado:** falta aplicar la migración con acceso administrativo al escritor, verificar un remitente real en SMTP2GO y publicar las páginas bajo HTTPS. No se ha probado entrega en una bandeja real ni se han enviado correos a destinatarios inventados.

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

1. Recuperar acceso administrativo al escritor MariaDB. En la revisión del 1 de diciembre el HP era el escritor; el acceso SSH `fredy` no tiene sudo para migraciones. El Windows fijo no respondía por SSH. La cuenta `apicore_app` permite DML, no DDL.
   Durante la revisión el HP había reiniciado y arrancado en solo lectura. Se restauró `read_only=0` únicamente tras comprobar que HP y VPS tenían el mismo GTID, que el VPS seguía al HP y que no había otro escritor accesible. No se modificó la configuración de arranque: su corrección permanente también necesita revisión administrativa. A las 16:20 se observó un nuevo reinicio externo del HP y se repitió esa comprobación antes de restaurar la escritura. Los runners regresaron activos a las 16:21:46 (PID 4694/4695). Este trabajo no ejecutó reinicios del equipo ni detuvo runners.
2. Ejecutar el DDL privado preparado en ese escritor y comprobar su replicación. Las cuentas del trabajador solo leen las columnas necesarias de `users`, leen/actualizan la cola y limpian límites/tokens vencidos. No pueden cambiar contraseñas.
3. Crear la cuenta gratuita de [SMTP2GO](https://www.smtp2go.com/pricing/). En **Sending → Verified Senders**, verificar un dominio o un correo real controlado por el responsable. Crear credenciales SMTP en el proveedor. No usar el contacto `.example` de demostración.
4. Publicar ambas páginas y la API bajo HTTPS. La URL configurada debe terminar en `/restablecer.html`, sin query, fragmento ni credenciales. El sitio público debe dirigir sus peticiones `/api` a esta API PHP; no basta con publicar archivos estáticos.
5. Desde la laptop, ejecutar `correo/configurar-smtp.ps1 -Sender CORREO_REAL -ResetUrl URL_HTTPS_COMPLETA -SmtpUser USUARIO_SMTP`. La contraseña se solicita oculta. No pasarla en argumentos ni por chat. El script valida HTTPS y MariaDB, autentica con STARTTLS y envía una prueba únicamente al propio remitente. Activa la API al final, si el proveedor acepta el correo.
6. Verificar la llegada del mensaje y recuperar una cuenta propia de prueba. Confirmar rechazo de contraseña antigua y sesiones anteriores. Revisar también spam y reputación del remitente.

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
- MariaDB 11.8.6 desechable: cuenta inexistente, hash persistido, expiración, uso único, límites, revocación de sesiones, cambio de correo/contraseña y rollback con fallo SQL inyectado.
- Dos procesos PHP concurrentes: exactamente uno consume el enlace; el otro recibe rechazo de enlace inválido. Se corrigió el error 1020 causado por un snapshot anterior al bloqueo.
- Trabajador con cuenta SQL restringida: descifrado interoperable PHP/Python, fallo SMTP simulado, reintento, borrado de payload, privacidad de logs y orden STARTTLS → login → envío. No es una prueba de entrega pública.
- Navegador real, 360/1440: enlace desde login, solicitud, cambio, mostrar/ocultar, token retirado, formulario completado, enlace ausente y fallo 503 sin perder el correo escrito. Contraseña anterior y sesión anterior rechazadas en HTTP.

Los scripts `tests/integration/password-reset.php`, `consume-reset.php` y `correo/test_worker.py` dependen de una instancia desechable enlazada exclusivamente a `127.0.0.1:13368`; nunca deben apuntarse a producción.
