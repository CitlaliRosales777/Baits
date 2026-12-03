# Operación y recuperación

Equipos autorizados: Windows fijo, laptop, HP Ubuntu y VPS. Solo MariaDB y MongoDB.
El laboratorio distribuido tiene datos sintéticos y no forma parte de las consultas
operativas de Moodsitto.

Los dos proxies activos ya usan MaxScale 23.08.13 bajo GPL v2 o posterior,
fijado por digest. Se comprobó la caída alterna de ambos y se repitió la recuperación
integral desde Ubuntu nuevo con esa misma imagen. [Cierre y evidencias](../docs/pruebas/CIERRE_RESILIENCIA_2026-12-01.md)
detalla mantenimiento pendiente y límites de red/energía compartida. No se adquirió
una licencia comercial.

La migración repetible está en `migrar-proxies-gpl.ps1`: conserva el contenedor
anterior detenido, valida primero sin red y habilita reversión automática de dos
minutos hasta confirmar escritura y lectura. Los contenedores anteriores son
respaldo de transición; no deben iniciarse junto al proxy actual en el mismo puerto.

## Estado y conmutación

```powershell
.\produccion\estado-ha.ps1 -ReportPath .\docs\pruebas\estado-ha-produccion.json
.\produccion\probar-proxies.ps1 -ReportPath .\docs\pruebas\ha-proxies-reales.json
.\produccion\probar-python.ps1 -ReportPath .\docs\pruebas\cliente-python-ha.json
.\produccion\probar-perdida-vps.ps1 -ReportPath .\docs\pruebas\perdida-servicios-vps.json
```

MariaDB tiene tres nodos con GTID. Los roles se consultan en cada operación: no se
supone que Windows sea siempre el escritor. MaxScale está en VPS y HP; ambos usan
`cooperative_monitoring_locks=majority_of_all`, `auto_failover` y `auto_rejoin`.
El segundo proxy del HP tiene 192 MiB, CPU 0.25, sistema raíz de solo lectura y
configuración privada. `ha-proxy.py` comprueba los dos runners y el margen de RAM
antes de preparar recursos. Repetir preparación conserva el monitor cooperativo.

Los clientes PHP/Python prueban ambos proxies al conectar, rechazan réplicas de
solo lectura y no repiten consultas ni transacciones que hayan perdido conexión.
Un fallo de autenticación se devuelve inmediatamente. `instalar-cliente.ps1`
conserva los archivos anteriores en el perfil privado del operador. Una aplicación
Python ya iniciada necesita reiniciarse en su propia ventana para cargar cambios.

La prueba de proxies detiene **solo un MaxScale a la vez**. Exige comprobar que el
proxy sigue detenido durante una escritura sintética con rollback y que APIcore
responde 200. Cada detención tiene watchdog y `finally` para volver a arrancarlo.
No detiene motores originales ni runners.

La prueba conjunta del VPS tiene otro alcance: detiene únicamente MariaDB,
MongoDB y MaxScale de Moodsitto en ese equipo. Exige que ambos primarios estén en
VPS, los tres SQL compartan GTID, los tres miembros MongoDB estén saludables y el
paquete integral tenga menos de treinta minutos. Rechaza bases de otras
aplicaciones. Un watchdog independiente reinicia esos servicios a los noventa
segundos; `finally` los reinicia al terminar el recorrido. Se exige observar los
servicios todavía detenidos durante las escrituras por otros equipos y comprobar
su reintegración. No equivale a apagar el VPS o interrumpir su red.

## Paquete cifrado y recuperación completa

```powershell
.\continuidad\respaldo-externo.ps1
.\produccion\recuperacion-completa.ps1 -Action Recover -ReportPath .\docs\pruebas\recuperacion-completa.json
```

La tarea diaria existente captura las copias individuales y el paquete integral.
El paquete AES-256-GCM se guarda en `%LOCALAPPDATA%\Moodsitto\continuidad` y la
clave se protege con DPAPI. La custodia adicional en HP se documenta en
`continuidad/`; nunca se incluye en Git. `-VerifyExisting` utiliza archivos
guardados y no vuelve a capturar datos de los originales.

La ejecución diaria duplica el paquete integral en el directorio privado
`C:\ProgramData\MoodsittoDR\disaster-kit` de Windows fijo. Verifica SHA-256 antes
de sustituir la copia actual y conserva la versión anterior. La clave no se
transfiere a ese directorio. `duplicar-paquete.py` permite repetir esa custodia
sin volver a capturar ni consultar bases originales.

El paquete integral contiene SQL de Moodsitto y APIcore, cuentas/permisos, archivo
completo MongoDB con oplog, huellas BSON, índices/validadores y configuración del
proxy. Son capturas por motor: **no existe un snapshot atómico SQL/MongoDB**.

`Recover` bloquea llamadas a los servidores originales y usa una red Docker
interna. Crea tres MariaDB, tres MongoDB y dos proxies nuevos, compara el contenido
SQL y BSON, verifica autenticación, GTID y mayoría. Luego detiene un nodo de cada
motor y un proxy, exige nueva elección y escrituras autenticadas, y comprueba la
reintegración. Solo elimina contenedores con su etiqueta y prefijo propios.

## Ensayo de sistema operativo nuevo

```powershell
python -m venv "$env:LOCALAPPDATA\Moodsitto\produccion\python-tests"
& "$env:LOCALAPPDATA\Moodsitto\produccion\python-tests\Scripts\python.exe" -m pip install -r .\produccion\requirements.txt
.\produccion\vm-dr.ps1 -ReportPath .\docs\pruebas\recuperacion-so-nuevo.json
```

Requiere Hyper-V y SSH administrativo ya configurados en Windows fijo, siete GiB
libres antes de crear la VM y seis antes de iniciarla. El controlador delimita sus
recursos por nombre, GUID y RunId. No reutiliza ni borra una VM ajena. La VM usa
Ubuntu 24.04 firmado, Secure Boot, tres GiB, dos CPU con máximo 50%, disco de 24 GiB
y una red interna sin puerta de enlace. Los artefactos se verifican por SHA-256;
el medio NoCloud se genera localmente. La primera preparación descarga una caché
del VPS; los siguientes arranques usan esa caché. La clave del respaldo viaja por
stdin SSH y no aparece en argumentos, logs o archivos públicos.

Windows conserva además una imagen base limpia en el kit privado, verificada
antes del primer arranque. Los reintentos clonan esa base localmente. Las MAC
de Hyper-V se convierten a minúsculas para el identificador físico de cloud-init.
El diagnóstico de consola se captura antes de enviar datos o credenciales.

Para preparar por primera vez los artefactos públicos en VPS, el operador instala
`qemu-utils`, `cloud-image-utils`, `genisoimage` y `ubuntu-cloudimage-keyring`, y
ejecuta `vm-source.sh` allí como root. El script verifica la firma GPG oficial de
Ubuntu y los hashes de Docker. La versión auditada de los artefactos está fijada
por SHA-256 en `vm-dr.py`; un cambio de imagen requiere revisar esos valores antes
de aceptar otra base. No se ejecuta este paso en HP.

Este ensayo adicional tiene su propio reporte: no se acredita como aprobado por
el resultado del ensayo de contenedores. El arranque y la recuperación deben
terminar antes de publicar `Status=APROBADO`.

## Límites del servicio

La redundancia cubre componentes y la pérdida de un equipo cuando quedan
conectados los miembros necesarios. No convierte equipos domésticos que comparten
energía o router en ubicaciones independientes. Perder la red doméstica puede
dejar al VPS sin mayoría MongoDB y sin mayoría de monitores SQL: preservar
consistencia implica detener escrituras, no promover a ciegas. MariaDB asíncrono
no garantiza RPO cero ni constituye fencing físico de un escritor aislado.

El coordinador alterno Spider/FederatedX reconstruye los mismos fragmentos durante
el recorrido con túneles activos. Los fragmentos del laboratorio no tienen
réplicas; no se ofrece como servicio productivo de alta disponibilidad.

Las duraciones son mediciones de estos ensayos, no un SLA. La tarea del perfil
Windows depende de sus condiciones de inicio; los timers de respaldo HP/VPS son
independientes. Debe comprobarse fecha, integridad y restauración de una copia
antes de utilizarla en una emergencia.
