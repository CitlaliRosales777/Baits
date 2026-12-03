# Laboratorio distribuido real

Esta ampliación no migra las bases operativas. Usa tres contenedores nuevos etiquetados `moodsitto.distribuido=v1`, MariaDB 11.8.6 y exclusivamente datos sintéticos.

## Arquitectura

```text
Laptop DESKTOP-0DDRLDI                         VPS Lvltechmx
InnoDB: fragmento horizontal A                 Coordinador Spider + FederatedX
InnoDB: identidad vertical                     InnoDB: fragmento horizontal B
127.0.0.1:13371 ===== túnel SSH cifrado ======> 127.0.0.1:13371
                                              InnoDB: contacto vertical
                                              127.0.0.1:13372
                                              Coordinador: 127.0.0.1:13373
```

El túnel inverso se abre solo durante cada recorrido. El coordinador usa la red host de Linux, pero su puerto escucha exclusivamente en loopback. Ningún puerto nuevo se publica hacia Internet ni hacia toda la LAN. Los puertos 3306/4006 operativos no se modifican. El coordinador tiene un límite de 512 MiB y cada nodo de datos de 256 MiB, con 0.5 CPU por contenedor. HP queda fuera de la ejecución del laboratorio para preservar sus runners y memoria; se consulta en el inventario operativo de solo lectura.

## Ejecutar desde PowerShell

Requisitos: Docker Desktop en ejecución, Python 3.10 o posterior y SSH root previamente autorizado al VPS por Tailscale. No se modifican llaves ni autenticación SSH.

```powershell
./laboratorio/distribuido/ejecutar.ps1 -Action Preparar
./laboratorio/distribuido/ejecutar.ps1 -Action Inventario
./laboratorio/distribuido/ejecutar.ps1 -Action Todo
```

La preparación instala Spider únicamente en una imagen derivada. FederatedX se carga únicamente en el coordinador aislado. La contraseña sintética se genera aleatoriamente y se guarda cifrada con DPAPI en `.privado/laboratorio.credential.xml`, excluido de Git. No imprimir ese archivo ni copiarlo a otro usuario o equipo: DPAPI lo vincula al usuario de Windows. No se registran `CREATE SERVER` ni variables con contraseñas en las evidencias.

Categorías disponibles: `Spider`, `FederatedX`, `Connect`, `Heterogeneo`, `Fragmentacion`, `Particionamiento`, `Consultas`, `Comparacion`, `Transacciones`, `Recuperacion`, `Adicionales`. Cada ejecución produce JSON con equipos, fecha UTC, resultado por comprobación, duración y errores reales. El panel Windows integra las mismas acciones y exporta sus detalles. Un inventario aprobado solo acredita el inventario, no el CRUD de un motor.

## Qué demuestra cada recorrido

- **Spider:** tabla con particiones RANGE y almacenamiento físico InnoDB repartido entre laptop y VPS. INSERT, SELECT, UPDATE y DELETE se ejecutan contra Spider; se comprueba directamente el nodo donde vive cada fila.
- **FederatedX:** proxies remotos `ENGINE=FEDERATED`, con el plugin `ha_federatedx.so`. No son réplicas. El CRUD se verifica directamente en el servidor remoto.
- **CONNECT:** plugin de la misma versión exacta de MariaDB. CRUD por una tabla MYSQL remota y una tabla CSV local, con lectura del archivo físico. Solo se instala en el contenedor aislado.
- **Heterogéneo:** lectura autenticada de las cartas del MongoDB real y reconstrucción por aplicación de referencias sintéticas en MariaDB. La credencial MongoDB cifrada del panel se transmite a mongosh solo por entorno; Python recibe los datos de catálogo, nunca la clave. No lee diarios, no escribe MongoDB y no declara atomicidad entre motores.
- **Fragmentación:** cuatro casos separados. Horizontal local con UNION ALL; vertical local con JOIN; horizontal entre dos hosts con UNION ALL; vertical con identidad en laptop y contacto en VPS, reconstruidos mediante JOIN. Se comprueban cantidades e identificadores únicos.
- **Particionamiento:** RANGE y HASH de InnoDB en una sola instancia. Se identifica expresamente como local.
- **Caída:** se detiene únicamente `moodsitto-lab-shard-vps`. Se observa el error en las consultas remotas y el retorno de las cuatro filas al recuperarse. Un watchdog remoto programa su arranque a los 45 segundos y el bloque finally lo inicia antes si la prueba termina. No equivale a probar desconexión de Tailscale ni a interrumpir el host completo.
- **XA:** dos participantes InnoDB en hosts distintos, PREPARE, RECOVER, COMMIT y ROLLBACK. Un tercer caso reinicia el participante VPS con una transacción preparada, comprueba que sigue en XA RECOVER y decide ROLLBACK. Es coordinación académica explícita, no un coordinador 2PC de producción con journal durable. No afirma transacciones atómicas entre MariaDB y MongoDB.
- **Recuperación:** dump de la tabla sintética laptop y restauración en `moodsitto_dist_restore` del VPS, con comparación exacta de las filas y hash del respaldo. Es migración/restauración entre servidores, no replicación continua.

## Restricciones

No ejecutar dos recorridos simultáneamente: comparten el esquema sintético y un puerto SSH reservado. El panel bloquea acciones superpuestas; una segunda sesión SSH no puede apropiarse del mismo puerto. La suite puede restablecer sus tablas sintéticas para repetir pruebas. No uses estos esquemas para información real.

La arquitectura elegida queda limitada a MariaDB y MongoDB. SQL Server fue descartado expresamente y Durus queda fuera de esa restricción; no se instalarán ni se tratarán como pendientes. CONNECT es un plugin de MariaDB y sí tiene demostración ejecutada. La reconstrucción MariaDB/MongoDB es un JOIN de aplicación; no se anuncia como una transacción distribuida ni como SQL federado hacia MongoDB.

| Mecanismo | Dónde residen las filas | Función de la instancia consultada | Efecto de perder un nodo |
|---|---|---|---|
| Spider | Fragmentos diferentes en los nodos de datos | Enruta la tabla particionada | Puede fallar la consulta que necesita el fragmento; no genera una réplica por sí mismo |
| FederatedX | Tabla en un servidor remoto | Proxy de esa tabla | La tabla deja de poder consultarse; no hay copia local de respaldo |
| GTID | Copias mantenidas por replicación | Ejecuta o replica transacciones identificadas | La disponibilidad depende de promoción y topología; la réplica asíncrona puede estar atrasada |

## Referencias oficiales consultadas

- [Instalación y nodos Spider](https://mariadb.com/docs/server/server-usage/storage-engines/spider/spider-installation).
- [FederatedX e instalación del plugin](https://mariadb.com/docs/server/server-usage/storage-engines/federatedx-storage-engine/about-federatedx).
- [CREATE SERVER y conexiones remotas](https://mariadb.com/docs/server/reference/sql-statements/data-definition/create/create-server).
- [Particionamiento](https://mariadb.com/docs/server/server-usage/partitioning-tables/partitioning-overview).
- [CONNECT MYSQL](https://mariadb.com/docs/server/server-usage/storage-engines/connect/connect-table-types/connect-mysql-table-type-accessing-mysqlmariadb-tables).
- [CONNECT CSV](https://mariadb.com/docs/server/server-usage/storage-engines/connect/connect-table-types/connect-csv-and-fmt-table-types).

No se declara APROBADO un componente por tener código preparado. Consultar la matriz de aceptación y el JSON del recorrido correspondiente.
