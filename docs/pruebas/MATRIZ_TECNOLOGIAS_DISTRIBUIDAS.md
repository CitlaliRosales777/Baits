# Matriz integral de tecnologías distribuidas

Fecha de revisión: 30 de noviembre de 2026, America/Tijuana. Las marcas históricas se identifican expresamente; no equivalen a una nueva ejecución. APROBADO exige evidencia de ejecución del alcance escrito en la fila. PARCIAL indica cobertura incompleta; PENDIENTE, falta de ejecución o definición académica; BLOQUEADO, impedimento observado.

| Tecnología / alcance | Disponibilidad y compatibilidad | Implementación / equipos | Pruebas y evidencias | Limitaciones | Estado |
|---|---|---|---|---|---|
| MariaDB operativo | 11.8.6 observado, Windows fijo / HP / VPS | Instancias originales preservadas | `inventario-motores-2026-11-30.json`: identidad, versión, SHOW ENGINES/PLUGINS en los tres hosts | No confundir inventario con una nueva prueba de failover | APROBADO |
| Spider en motores operativos | ha_spider.dll disponible en Windows 11.8.6, NOT INSTALLED; no cargado en el inventario inicial de los tres | No se instala en producción | Inventario y compatibilidad de bibliotecas | Biblioteca presente no equivale a prueba funcional; no se declara incompatible con Windows | PENDIENTE |
| Spider en laboratorio | Plugin ACTIVE, Linux 11.8.6 | Coordinador VPS; fragmentos laptop / VPS | E1/E2: CRUD real y ubicación física verificada | Demostración académica aislada | APROBADO |
| FederatedX en laboratorio | ha_federatedx.so ACTIVE, ENGINE FEDERATED | Coordinador VPS y tabla remota InnoDB | E1: INSERT/SELECT/UPDATE/DELETE comprobados en destino | Tabla remota no equivale a réplica | APROBADO |
| Fragmentación horizontal local | InnoDB | Coordinador aislado | E1: UNION ALL, 2 filas / 2 identificadores únicos | Un solo equipo físico | APROBADO |
| Fragmentación horizontal distribuida | InnoDB + proxies remotos / Spider | Laptop y VPS | E1/E2: 2 filas en laptop + 2 en VPS, 4 únicas reconstruidas | El túnel debe estar activo | APROBADO |
| Fragmentación vertical local | InnoDB | Coordinador aislado | E1: JOIN, 2 filas / 2 identificadores únicos | Un solo equipo físico | APROBADO |
| Fragmentación vertical distribuida | Identidad/contacto en hosts distintos | Laptop y VPS | E1: JOIN de 2 entidades; lectura directa de los fragmentos | No es particionamiento nativo por columnas | APROBADO |
| Particionamiento RANGE | InnoDB 11.8.6 | Coordinador aislado | E1: 2 filas por partición, consulta PARTITION explícita | Distribución local | APROBADO |
| Particionamiento HASH | InnoDB 11.8.6 | Coordinador aislado | E1: 2 particiones, 4 filas únicas y metadatos | Distribución local | APROBADO |
| JOIN / UNION entre servidores | FederatedX / Spider | Laptop y VPS | E1: reconstrucción horizontal y vertical comprobada | No garantiza snapshot atómico entre fragmentos | APROBADO |
| Pérdida de fragmento y recuperación | Solo contenedor sintético | VPS | E2: FederatedX falla en 2297 ms, Spider en 5515 ms; vuelve a leer 4 filas | No apaga host, Tailscale ni base operativa | APROBADO |
| Transacciones XA entre nodos | InnoDB | Laptop y VPS | E3: PREPARE/RECOVER/COMMIT/ROLLBACK; reinicio con XA preparada y recuperación real | Sin gestor 2PC durable; no afirmar atomicidad SQL/MongoDB | APROBADO |
| Migración y restauración entre servidores | mariadb-dump e InnoDB | Laptop → VPS, base de restauración separada | E1: dump, hash y comparación exacta de 2 filas | Tabla sintética; no prueba migración integral de producción | APROBADO |
| Replicación MariaDB GTID | Implementación histórica | Windows fijo / HP / VPS, MaxScale | Evidencias y reportes anteriores del panel | No se repite una caída operativa en esta ampliación | PARCIAL |
| Espejado / failover SQL | MaxScale y réplica asíncrona histórica | Windows fijo, HP y VPS | Reportes de recuperación ya existentes | No es espejado síncrono; cobertura de esta revisión limitada | PARCIAL |
| MongoDB replica set y mayoría | Implementación histórica, 3 miembros | VPS / Windows fijo / laptop | Scripts y pruebas de panel existentes | No se vuelve a ejecutar una caída operativa en esta ampliación | PARCIAL |
| Alta disponibilidad del laboratorio Spider/FederatedX | Un coordinador y dos fragmentos | Laptop y VPS | E2 mide indisponibilidad y retorno | No hay réplica de fragmentos ni coordinador redundante; un nodo sigue siendo punto de fallo | PENDIENTE |
| HP y runners al cierre | Reconectado; MariaDB y ambos runners activos | HP Ubuntu | `hp-reconectado.json`: SSH correcto, réplica IO/SQL Yes, retraso 0 segundos | Lectura puntual; no acredita failover ni continuidad futura | APROBADO |
| Respaldos y DR operativos | Scripts/timers históricos | HP y VPS | Evidencias previas; nueva restauración solo laboratorio | Copia cifrada externa y simulacro integral requieren validación adicional | PARCIAL |
| Bases heterogéneas MariaDB/MongoDB | Ambos motores reales autenticados | MariaDB aislado y catálogo MongoDB del replica set | E6: lectura del catálogo y reconstrucción de 2 referencias SQL por aplicación | No es un JOIN SQL remoto ni una transacción atómica entre motores; MongoDB solo lectura | APROBADO |
| CONNECT Engine | ACTIVE en MariaDB Linux 11.8.6 de laboratorio | Coordinador aislado VPS y tabla InnoDB remota | E5: CRUD MYSQL remoto y verificación del archivo CSV físico de 2 filas | La biblioteca de Windows sigue NOT INSTALLED; no se toca producción | APROBADO |
| Centro Integral PowerShell | 33 pruebas registradas, 13 categorías nuevas | Laptop | E4: SelfTest PS 5.1, UiSmokeTest, despacho real a Python y exportación Markdown; ampliado con CONNECT e integración heterogénea | Las categorías nuevas con CRUD requieren confirmación explícita | APROBADO |

El estado general permanece PARCIAL mientras existan tecnologías sin demostración o criterios operativos sin nueva evidencia. Los documentos legales y la mejora del frontend no son criterios de este laboratorio.

## Decisión de alcance confirmada

El equipo confirmó el 30 de noviembre de 2026 que los motores elegidos son MariaDB y MongoDB y descartó expresamente SQL Server. Durus también queda fuera de esa restricción de motores. Ninguno se instalará ni contará como pendiente o bloqueo. Spider, FederatedX y CONNECT sí permanecen porque son motores de almacenamiento de MariaDB, no bases independientes. Se conserva esta nota como trazabilidad del requisito anterior.

## Evidencias de esta ampliación

- E1: [recorrido completo real](../../laboratorio/distribuido/evidencias/20261201T063242Z-Todo.json).
- E2: [Spider y caída, versión final del watchdog](../../laboratorio/distribuido/evidencias/20261201T064019Z-Spider.json).
- E3: [XA, incluida recuperación tras reinicio](../../laboratorio/distribuido/evidencias/20261201T064136Z-Transacciones.json).
- E4: [verificación y límites de la interfaz PowerShell](AMPLIACION_DISTRIBUIDA_2026-11-30.md).
- E5: [suite actual con CONNECT y transporte LF/TCP corregido](../../laboratorio/distribuido/evidencias/20261201T070459Z-Todo.json): las ocho comprobaciones pasaron.
- E6: [integración autenticada MariaDB/MongoDB](../../laboratorio/distribuido/evidencias/20261201T070719Z-Heterogeneo.json).
- [Preparación y plugins activos](../../laboratorio/distribuido/evidencias/20261201T062944Z-Preparar.json).
- [Inventario operativo de solo lectura](inventario-motores-2026-11-30.json).
- [Bibliotecas disponibles, incluido Spider/CONNECT en Windows](compatibilidad-motores-2026-11-30.json). HP no respondió en esta segunda lectura.
- [Diagnóstico del HP por Tailscale y LAN](RED_HP_2026-11-30.md).
- [Cierre tras reconectar el HP](hp-reconectado.json) e [inventario renovado de los tres nodos](inventario-motores-hp-recuperado.json).

La evidencia usa UTC en JSON. Por ejemplo, `2026-12-01T06:41Z` corresponde al 30 de noviembre a las 22:41 en Tijuana.
