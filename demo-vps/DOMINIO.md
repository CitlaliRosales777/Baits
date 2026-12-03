# Dominio HTTPS de Moodsitto

Dirección canónica: **https://moodsito.lvltechmx.com**. Registro A `moodsito → 82.39.109.204`, TTL 3600, creado en Microsoft 365 el 2 de diciembre de 2026. Los registros raíz, correo y otros subdominios permanecen iguales.

## HTTPS y aplicación

Let’s Encrypt emitió un certificado propio válido hasta el 2 de marzo de 2027. Certbot usa webroot en `/var/lib/moodsitto-acme`; su temporizador de renovación está activo y el hook propio recarga Nginx tras renovar ese certificado. `dominio-https.conf` redirige HTTP a HTTPS y reenvía solo este host al origen aislado `127.0.0.1:18082`. Los logs propios omiten argumentos de URL para evitar registrar tokens de recuperación.

`/etc/moodsitto-demo/public-domain.json` selecciona el modo de dominio fijo. El sincronizador conserva esta dirección aunque se ejecute el temporizador anterior y actualiza CORS, los nuevos enlaces de recuperación y `publicacion.json`, sin sustituir secretos. El túnel temporal quedó detenido y deshabilitado; el dominio sigue respondiendo 200. Los despliegues futuros respetan este modo y no reabren Cloudflare.

## Panel de pruebas

En Publicación, el panel muestra el dominio y los botones **Activar publicación** y **Pausar publicación**. Pausar crea únicamente `/opt/moodsitto-demo/publicacion-pausada`, que hace responder 503 al virtual host propio, y cierra un túnel alternativo si existiera. Activar retira la marca y arranca solamente API/web propios. No reinicia el Nginx compartido ni las bases ni los runners. Se conserva el modo de túnel para instalaciones que aún no tengan dominio.

## Pruebas y alcance

- DNS confirmado en Microsoft 365 y resolver público; TLS validado, SAN correcto, HTTP 301 y `/api/health` 200.
- Inicio de sesión real, escritura y lectura propia en MariaDB y MongoDB, historial, apertura del chat y recuperación accesible en navegador a 360/1440 px. Datos sintéticos eliminados al terminar.
- Nueve pruebas del controlador, una del sincronizador y una del despliegue; prueba gráfica del panel con pausa/activación simuladas y lectura real final. La pausa del dominio no se ensayó contra usuarios conectados.
- API y cloud existentes respondieron 200 y 302; Nginx mantuvo su PID principal. HP conservó runners 4694/4695 con cero reinicios.

Las contraseñas y las claves siguen en los archivos privados existentes. Para acceder desde esta dirección hay que iniciar sesión en el nuevo origen. Los enlaces de recuperación anteriores que usaban el hostname temporal requieren solicitar uno nuevo.
