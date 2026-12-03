# Instalar Moodsitto para evaluación

Dos opciones independientes del HP, VPS y Tailscale. Ejecutar los comandos desde la raíz del repositorio. Se necesita Python 3.10 o posterior para los lanzadores. En Windows, si `python` no existe, sustituirlo por `py -3`.

Se instala la aplicación actual, APIcore, MariaDB y MongoDB, con catálogo de seis emociones y una cuenta sintética. El servidor queda accesible únicamente desde el propio equipo. Esta instalación de evaluación no reproduce la alta disponibilidad de varios equipos: sus procedimientos están en `produccion/README.md` y los laboratorios en `laboratorio/`.

## Opción 1: Docker (recomendada)

Requisitos: Docker Desktop funcionando en Windows/macOS, o Docker Engine con el complemento Compose en Linux. En Windows seleccionar contenedores Linux. Se necesita Internet durante la construcción inicial y espacio para imágenes y volúmenes.

```console
git clone https://github.com/CitlaliRosales777/Baits.git
cd Baits
python instalacion/configurar.py docker
python instalacion/iniciar.py docker
```

Abrir **http://localhost:8088**. La primera construcción compila la extensión MongoDB y puede tardar varios minutos. Las credenciales de acceso se generan en `.local/docente/acceso-docker.txt`. Cada instalación tiene claves distintas; no se entregan las claves del equipo ni datos de personas reales.

Para detener conservando los datos:

```console
python instalacion/iniciar.py docker --detener
```

Para volver a iniciar, ejecutar de nuevo `python instalacion/iniciar.py docker`. No borrar `.local/docente/docker.env`: contiene las claves y el identificador de los volúmenes. No usar `down -v` si se quieren conservar los datos. Las bases no publican puertos al equipo anfitrión.

Si 8088 está ocupado, cambiar `WEB_PORT` en `.local/docente/docker.env` antes de iniciar y abrir ese puerto. El nombre Compose es `moodsitto-docente`; usar un solo checkout activo por equipo. El lanzador no administra ningún otro proyecto Docker.

## Opción 2: instalación nativa, sin Docker

Requisitos: **PHP 8.3 o posterior**, MariaDB 11.4 y MongoDB Community 8.0. PHP debe tener `pdo_mysql`, `mongodb`, `mbstring`, `openssl` y `curl` habilitadas. Comprobar con `php -v`, `php --ini` y `php -m`. No basta con instalar XAMPP si su PHP es antiguo o falta la extensión MongoDB.

En Windows instalar PHP, MariaDB y MongoDB mediante sus instaladores oficiales; activar las extensiones en el `php.ini` que muestra el PHP de consola. La DLL MongoDB debe coincidir con versión PHP, arquitectura x64 y modalidad TS/NTS de ese PHP. En Linux instalar los servicios y PHP CLI con sus paquetes de la distribución; para MongoDB PHP puede usarse PECL. No ejecutar los scripts HA del HP/VPS para esta instalación.

1. En la instancia local MariaDB, crear una base **nueva y vacía** llamada `moodsitto_docente`, con codificación `utf8mb4`. Crear una cuenta exclusiva `moodsitto` con contraseña privada y permisos sobre esa base para crear tablas y leer/escribir. Se puede hacer con el administrador de bases de datos que use el maestro. No asignar privilegios globales a esa cuenta.
2. En MongoDB, habilitar autenticación y crear una cuenta exclusiva con rol `readWrite` en una base nueva `moodsitto_docente`. Anotar su URI privada, incluyendo el `authSource` de la base donde se creó la cuenta. Crear usuarios y bases es tarea del administrador local; el instalador no utiliza la contraseña del administrador ni concede permisos globales.
3. Configurar y arrancar:

```console
python instalacion/configurar.py nativo
python instalacion/iniciar.py nativo
```

El configurador pregunta host, puerto, nombre y usuario SQL, contraseña SQL, URI MongoDB y nombre de base MongoDB. Las entradas de contraseña y URI no se muestran. La configuración se guarda en `.local/docente/nativo.json` y el acceso demo en `.local/docente/acceso-nativo.txt`. No compartir estos archivos ni subirlos a Git.

Si PHP no está en PATH, indicar su ruta:

```powershell
python instalacion/iniciar.py nativo --php "C:\ruta\php\php.exe"
```

```sh
python3 instalacion/iniciar.py nativo --php /usr/bin/php
```

Abrir **http://localhost:8088**. Para detener pulsar Ctrl+C. Si ese puerto está ocupado, cambiar `DOCENTE_PORT` y `CORS_ALLOW_ORIGIN` en el JSON privado antes de iniciar. Los servicios MariaDB/MongoDB se administran por separado y continúan funcionando al detener la web.

El instalador comprueba ambas bases antes de escribir: si encuentra datos sin su identificador de instalación, aborta. Después crea tablas, colecciones e índices de la aplicación. Reiniciar conserva cuentas, emociones, agenda y favoritos; no cambia la contraseña demo. Si se pierde el archivo privado, usar bases nuevas en lugar de intentar apropiarse de las anteriores.

## Qué puede evaluar el maestro

Registro e inicio/cierre de sesión, perfil y forma de trato, selección de emociones y matices, historial, agenda, respiración ajustable, recorridos, mezcla de sonidos y favoritos, resumen semanal y páginas legales. Los sonidos incluidos funcionan sin servicios externos; el navegador puede exigir una pulsación para reproducirlos.

El chat se entrega deshabilitado hasta configurar una clave **propia** de Groq. Para activarlo, editar `GROQ_ENABLED` a `true` y `GROQ_API_KEY` en el archivo privado de la modalidad elegida y reiniciar. No poner claves en JavaScript. YouTube necesita Internet y puede imponer restricciones de inserción; solo se usa el catálogo permitido. La persistencia del chat entre páginas es de la sesión del navegador.

La recuperación de contraseña por correo queda deshabilitada en esta instalación HTTP local. Para evaluar el envío real se necesita una URL HTTPS propia, una clave independiente de cifrado y un servicio SMTP autorizado con el trabajador de `correo/README.md`. No se incluyen credenciales SMTP ni claves Groq de los integrantes. Las pruebas automatizadas del correo usan transporte simulado y no envían mensajes reales.

## Comprobar la instalación

Con la web iniciada:

```console
python instalacion/verificar.py docker
```

Para la instalación nativa sustituir `docker` por `nativo`; si se cambió el puerto añadir `--url http://localhost:PUERTO`. La prueba autentica la cuenta sintética, escribe/lee agenda, emociones y favoritos, comprueba el catálogo y el cierre de sesión, prueba audio parcial y rechaza rutas privadas. Deja un registro emocional sintético identificado como prueba; elimina los recordatorios y favoritos que crea. No usa los datos de producción ni llama a Groq o SMTP.

Diagnóstico Docker: `docker compose --project-name moodsitto-docente --env-file .local/docente/docker.env -f instalacion/compose.yaml ps` y el mismo comando terminado en `logs --tail 60 web`. No compartir la salida de `docker compose config` ni `docker inspect`, pues puede contener secretos.

Documentación oficial de requisitos: [Docker Compose](https://docs.docker.com/compose/install/), [PHP](https://www.php.net/downloads.php), [extensión MongoDB para PHP](https://www.php.net/manual/en/mongodb.installation.php), [MariaDB](https://mariadb.com/docs/server/server-management/install-and-upgrade-mariadb), [MongoDB Community](https://www.mongodb.com/docs/manual/administration/install-community/).
