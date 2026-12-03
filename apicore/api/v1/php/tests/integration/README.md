# Ensayo de recuperación de contraseña

Estas pruebas usan exclusivamente una MariaDB desechable en `127.0.0.1:13368`, base `apicore`. **No usan Settings ni endpoints de producción.** El entorno de integración debe crear las tablas de `04-esquema-apicore.sql` y `06-recuperacion-contrasena.sql` desde la rama `codex/motores-distribuidos`, antes de ejecutarlas.

`password-reset.php` recibe JSON por stdin con `password` del contenedor y `fixture`, una ruta privada fuera del repositorio. Crea usuarios sintéticos y verifica expiración, consumo único, límites, revocación y rollback mediante un trigger que genera un fallo controlado. También verifica que un cambio de correo o de contraseña invalide el enlace emitido. La fixture guarda únicamente secretos de esta instancia desechable para el ensayo Python posterior; no debe publicarse.

`consume-reset.php` recibe `password` y `token` por stdin. Dos procesos simultáneos permiten comprobar que solo uno consume el token. El segundo devuelve `rejected`. No se imprimen claves ni trazas con argumentos PDO.

El ensayo del trabajador está en `correo/test_worker.py` de la rama de infraestructura. Usa la fixture privada en `%LOCALAPPDATA%\Moodsitto\produccion`, un usuario SQL restringido y un transporte SMTP simulado. Una simulación no acredita entrega pública.

La suite habitual no necesita DB ni SMTP: `C:\xampp\php\php.exe tests/run.php`.
