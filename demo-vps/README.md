# Publicación HTTPS de Moodsitto

La web y la API se ejecutan en el VPS. La dirección activa es https://moodsito.lvltechmx.com, con DNS en Microsoft 365 y certificado propio de Let’s Encrypt. El túnel temporal anterior está deshabilitado. Esta entrega conserva alcance de presentación académica y no ofrece garantía de disponibilidad. [Configuración del dominio y pruebas](DOMINIO.md).

La dirección actual se consulta en `/opt/moodsitto-demo/publicacion.json` del VPS. Al reiniciar el túnel, Cloudflare asigna otra dirección. El temporizador `moodsitto-demo-url-sync.timer` sincroniza los enlaces nuevos de recuperación y CORS con esa URL, conservando claves y estado de activación. Los enlaces emitidos con una dirección anterior requieren solicitar uno nuevo desde la publicación actual.

## Servicios separados

| Servicio | Función | Escucha |
|---|---|---|
| `moodsitto-demo` | PHP-FPM y API; usuario sin privilegios | `127.0.0.1:18081` |
| `moodsitto-demo-web` | Nginx exclusivo de la exposición | `127.0.0.1:18082` |
| `moodsitto-demo-tunnel` | Conexión saliente a Cloudflare y HTTPS público | Sin puerto entrante nuevo |
| `moodsitto-demo-url-sync.timer` | Actualiza la URL si cambia el túnel | Sin listener |
| `moodsitto-mailer` | Cola cifrada y SMTP autenticado de Google | Sin listener |

El Nginx general, sus sitios existentes y los runners del HP no se reinician ni se reconfiguran. Los archivos públicos están en `/opt/moodsitto-demo/current/web`; PHP y el prompt de Groq están fuera de esa raíz. Las credenciales se cargan desde `/etc/moodsitto-demo/api.env`, archivo 0600 de root. La contraseña SMTP existe únicamente en el archivo privado del trabajador, con acceso 0600 de su usuario.

El API conserva MariaDB/MongoDB y sus usuarios de permisos limitados. Los datos personales siguen protegidos por autenticación y propiedad en el servidor. Cuidarme usa el mismo acceso de sesión y retorno al login que agenda, emociones y perfil; la burbuja del chat no se construye para visitantes sin sesión. Las páginas legales y el acceso permanecen disponibles sin autenticación.

## Preparación y despliegue

1. Instalar en VPS los paquetes oficiales de Ubuntu: `php8.3-fpm`, `php8.3-cli`, `php8.3-mysql`, `php8.3-mongodb`, `php8.3-mbstring`, `php8.3-curl` y `nginx`. Los servicios propios no usan el pool FPM general ni la configuración del Nginx general.
2. Ejecutar `preparar-paquete.py` desde la laptop. Primero verifica la codificación UTF-8; después empaqueta solo fuentes seguidas por Git de las ramas de frontend/API. Excluye `.env`, claves y fixtures. Produce un manifiesto SHA-256 por archivo.
3. Pasar por stdin a `desplegar.py` las credenciales privadas de las cuentas `apicoreMaria` y `apicoreMongo`. El script preserva una configuración privada ya existente y publica un release con cambio de enlace simbólico. No imprimir el JSON de entrada.
4. El binario oficial de Cloudflare queda fijado a `2026.11.2`, con digest SHA-256 verificado antes de instalar. El servicio se ejecuta sin privilegios y sin autoactualización.
5. Verificar la URL pública y activar SMTP/recuperación mediante `correo/configurar-smtp.ps1 -Provider Google`. La URL debe terminar en `/restablecer.html`.

La exposición necesita que el VPS y los nodos requeridos por los motores distribuidos sigan encendidos. La ubicación web no depende de los servidores PHP de la laptop; la topología de datos conserva sus requisitos de réplica y mayoría.

## Validación realizada

- Registro, login, perfil y rechazo de acceso a otra cuenta.
- Agenda: crear, leer, completar y eliminar un recordatorio sintético en MariaDB.
- Catálogo y escritura/lectura de una emoción sintética en MongoDB.
- Respuesta real de Groq con consentimiento y contexto exclusivamente sintético.
- Navegación autenticada por inicio, agenda, emociones, perfil y Cuidarme, sin errores de JavaScript ni desbordamiento horizontal.
- Cuidarme sin sesión: retorno al login y ninguna burbuja de chat. Tras autenticarse vuelve a la sección solicitada.
- Correo real por Google: primer mensaje recibido y confirmado por el operador. Enlace de recuperación de una cuenta desechable aceptado por Google y consumido en el navegador público; contraseña y sesión anteriores rechazadas, al igual que el segundo uso del enlace.
- `recuperar.html` y `restablecer.html` corregidos y servidos como UTF-8 con `ñ` y acentos. Se verificaron 106 archivos de texto, incluyendo API, sin codificación dañada. El empaquetado bloquea futuras regresiones.
- Solicitudes de `.env`, configuración y archivos PHP internos devuelven 404. Los secretos no están en el paquete ni en la raíz pública.
- Se eliminaron la cuenta y el documento Mongo sintéticos después del ensayo.

## Finalizar la exposición

Cuando ya no se necesite, detener únicamente los servicios `moodsitto-demo-tunnel`, `moodsitto-demo-web`, `moodsitto-demo` y el temporizador `moodsitto-demo-url-sync.timer`. Eso retira el acceso público sin tocar los motores ni los runners. Desactivar también la aceptación de nuevas recuperaciones y la cola si no se usará más Moodsitto, y revocar en Google la contraseña de aplicación dedicada.

Fuente del servicio temporal: [Cloudflare Quick Tunnels](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/). Su hostname cambia al crear otro túnel, no tiene SLA y admite hasta 200 solicitudes simultáneas; el chat actual usa JSON, sin SSE.
