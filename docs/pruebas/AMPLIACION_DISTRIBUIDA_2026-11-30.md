# Evidencia de ampliación distribuida

Fecha local: 30 de noviembre de 2026, America/Tijuana.

El cierre posterior se registra en la [auditoría de infraestructura](AUDITORIA_INFRAESTRUCTURA_2026-11-30.md): panel de 35 pruebas, suite distribuida de nueve comprobaciones, copia externa cifrada y custodia recuperable de clave. Este documento conserva las ejecuciones intermedias con su alcance original.

## Implementaciones comprobadas

Spider y FederatedX quedaron cargados en un coordinador Linux aislado MariaDB 11.8.6. Los nodos de datos son dos equipos físicos: laptop DESKTOP-0DDRLDI y VPS Lvltechmx. Las instancias operativas no recibieron plugins ni cambios de esquema. Los motores de laboratorio no están en GTID y no sustituyen a MaxScale ni al replica set MongoDB.

El recorrido completo aprobó siete comprobaciones: CRUD Spider (29.0 s), CRUD FederatedX (11.7 s), reconstrucción de los cuatro tipos de fragmentación (15.3 s), RANGE/HASH (11.8 s), XA (23.6 s), restauración entre equipos (7.9 s) y caída/recuperación del fragmento VPS (22.0 s). Los tiempos incluyen comunicación SSH y no son un benchmark de rendimiento de los motores.

Después se reforzó y repitió Spider/caída: CRUD pasó en 28.0 s; la consulta FederatedX falló realmente con ERROR 2027 en 2297 ms y Spider con ERROR 1429 en 5515 ms. Tras iniciar el contenedor volvieron las cuatro filas. Se añadió cancelación del watchdog una vez confirmada la recuperación.

La última prueba XA pasó en 52.1 s: COMMIT dejó ambos participantes en valor 3; ROLLBACK conservó el valor 3. Una transacción preparada sobrevivió al reinicio del contenedor de datos VPS, se observó mediante XA RECOVER y se revirtió en los dos participantes. Esto no acredita un coordinador transaccional de producción con journal persistente.

## PowerShell y exportación

- `powershell.exe -NoProfile -ExecutionPolicy Bypass -File presentacion/interfaz-pruebas.ps1 -SelfTest`: 31 pruebas registradas, IDs únicos, despacho correcto de las 11 acciones distribuidas y ocultación de credenciales.
- `-UiSmokeTest`: cuatro secciones abiertas, controles existentes conservados, categoría Adicionales ejecutada a través del proceso PowerShell/Python y resultado PENDIENTE mostrado correctamente.
- El mismo smoke test ejecutó Export-Report en modo sin diálogo y produjo `reporte-pruebas-20261130-223845.md` en evidencias-locales. Esa carpeta es privada e ignorada por Git; los JSON saneados del laboratorio sí se incluyen como evidencia revisable.
- `python -m unittest discover -s tests -p test_distribuido.py -v`: cinco pruebas aprobadas de pertenencia de contenedores, credencial fuera de argv, ocultación de secretos, rechazo de entradas y recuperación en finally.
- `tests/validar-repositorio.ps1`: archivos obligatorios, 23 tablas base y ausencia de secretos versionados aprobados.

La autoprueba gráfica usa mocks únicamente en los controles antiguos de recuperación para no afectar motores operativos. Las evidencias Spider, FederatedX y XA provienen de ejecuciones separadas reales y no de esos mocks.

## Recursos y protección

Los nuevos contenedores VPS consumieron aproximadamente 112.4 MiB para el coordinador y 90.0 MiB para el fragmento. El VPS mantuvo unos 2.5 GiB disponibles. Los puertos 13372/13373 se observaron únicamente en 127.0.0.1. Los contenedores operativos `moodsitto-mariadb-vps`, `moodsitto-maxscale`, `hbbs` y `hbbr` conservaron su actividad.

El HP presentó una desconexión temporal y después volvió a responder por Tailscale y SSH. La [lectura final](hp-reconectado.json) confirmó MariaDB y ambos runners activos, réplica IO/SQL Yes y retraso de 0 segundos. El [inventario renovado](inventario-motores-hp-recuperado.json) terminó correctamente en Windows fijo, HP y VPS. No se emitieron órdenes de instalación, detención ni reinicio al HP.

## Pendientes explícitos

CONNECT no se encuentra activo en el inventario operativo; no se instaló sobre las bases compartidas. `SHOW PLUGINS SONAME` sí observó las bibliotecas ha_spider.dll, ha_federatedx.dll y ha_connect.dll como NOT INSTALLED en Windows 11.8.6. Esto no permite declarar que Spider es incompatible con Windows. En VPS se observaron ha_federated.so y ha_federatedx.so; HP no respondió a esta segunda lectura. SQL Server fue descartado y la restricción final de motores MariaDB/MongoDB también excluye Durus. Los JSON históricos conservan el texto anterior para no alterar evidencias, pero no representa pendientes vigentes.

## Ampliación final aplicada a MariaDB y MongoDB

Se corrigió el transporte de stdin Windows → SSH para conservar UTF-8/LF en binario. Los dos intentos fallidos iniciales de CONNECT se conservan como evidencia del error de formato, no de incompatibilidad del motor. Se ajustó la variante CRLF de la credencial generada únicamente en nuestros contenedores; desde entonces todas las consultas administrativas del laboratorio usan TCP y autenticación explícita. No se cambiaron usuarios operativos.

La imagen del coordinador instala Spider y CONNECT fijados a la versión exacta del servidor. La [preparación final](../../laboratorio/distribuido/evidencias/20261201T070022Z-Preparar.json) volvió a confirmar el inventario. La [suite final](../../laboratorio/distribuido/evidencias/20261201T070459Z-Todo.json) aprobó ocho comprobaciones, incluida CONNECT en 36.5 s: INSERT/SELECT/UPDATE/DELETE mediante MYSQL remoto y lectura física de un CSV de dos filas. Spider, FederatedX, fragmentación, RANGE/HASH, XA, restauración y recuperación volvieron a pasar.

La [integración heterogénea](../../laboratorio/distribuido/evidencias/20261201T070719Z-Heterogeneo.json) leyó el catálogo real autenticado del replica set rsMoodsitto, cuyo primario reportó 100.94.145.63:27017. Se crearon dos referencias sintéticas en MariaDB y se reconstruyeron sus nombres por aplicación. MongoDB fue exclusivamente de lectura: no se consultaron diarios ni se modificaron documentos. No se declara una transacción atómica entre motores.

El panel se amplió a 33 pruebas y 13 categorías nuevas, con CONNECT y MariaDB/MongoDB como acciones separadas. La desconexión y recuperación del HP se detallan en [el diagnóstico por Tailscale y LAN](RED_HP_2026-11-30.md). La prueba histórica de replicación/failover y los respaldos operativos no se reemplazan por los resultados de este laboratorio.

La validación final pasó siete pruebas Python, el SelfTest PS 5.1 de 33 pruebas y el UiSmokeTest. Esta última ejecución confirmó el estado ACTIVE de los tres plugins reales mediante PowerShell → Python → SSH/SQL y exportó `reporte-pruebas-20261130-231118.md`. [Resultado de plugins de la arquitectura elegida](../../laboratorio/distribuido/evidencias/20261201T071117Z-Adicionales.json).
