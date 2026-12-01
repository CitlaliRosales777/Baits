# Conexión SQL con dos proxies

PHP y Python prueban los endpoints de `Core/database-endpoints.json` y
`core/database-endpoints.json`, respectivamente, al adquirir una conexión. En
Python `DB_ENDPOINTS` permite reemplazar la lista con valores `host:puerto`
separados por comas. Las credenciales siguen en la configuración privada existente.

La infraestructura dispone de MaxScale en VPS y HP, con monitores cooperativos
por mayoría de los tres nodos MariaDB. Los clientes rechazan una conexión que
anuncie `read_only=1`. El timeout de conexión es de dos segundos por endpoint;
Python mantiene pools de ocho conexiones por endpoint y hasta dieciséis préstamos
simultáneos. Una autenticación rechazada produce un error y no continúa intentando
contra otros servidores.

La conmutación se limita a conexiones nuevas. Nunca se reproduce una consulta o
transacción tras perder su conexión: el consumidor recibe 503 y debe decidir cómo
reintentar una solicitud nueva según su idempotencia. Esto evita duplicar escrituras
cuyo resultado quedó incierto. MariaDB replica de forma asíncrona; esta conexión no
promete pérdida cero de datos ante una caída del escritor.

Se verificó escritura, lectura y rollback sintéticos por PHP durante la detención
alternada de cada proxy real, y por Python con el primer endpoint inaccesible. Las
pruebas y reportes operativos residen en la rama `codex/motores-distribuidos` de
infraestructura. Se incluyen regresiones de autenticación, rechazo de réplicas y
pérdida de conexión durante una solicitud. No requieren credenciales en Git.
