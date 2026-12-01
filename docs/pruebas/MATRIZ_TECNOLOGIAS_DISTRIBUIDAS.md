# Matriz integral de tecnologías distribuidas

Fecha de revisión: 1 de diciembre de 2026, America/Tijuana. Las marcas históricas se identifican expresamente; no equivalen a una nueva ejecución. APROBADO exige evidencia de ejecución del alcance escrito en la fila. PARCIAL indica cobertura incompleta; PENDIENTE, falta de ejecución o definición académica; BLOQUEADO, impedimento observado.

| Tecnología / alcance | Disponibilidad y compatibilidad | Implementación / equipos | Pruebas y evidencias | Limitaciones | Estado |
|---|---|---|---|---|---|
| MariaDB operativo | 11.8.6 observado, Windows fijo / HP / VPS | Instancias originales preservadas | `inventario-motores-2026-11-30.json`: identidad, versión, SHOW ENGINES/PLUGINS en los tres hosts | No confundir inventario con una nueva prueba de failover | APROBADO |
| Protección de motores operativos frente a plugins de laboratorio | ha_spider.dll disponible en Windows 11.8.6, NOT INSTALLED; no cargado en el inventario inicial de los tres | Plugins nuevos solo en contenedor aislado | Inventario y compatibilidad de bibliotecas | No se solicita ni se acredita Spider operativo; su demostración funcional está en la fila siguiente | APROBADO |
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
| Replicación MariaDB GTID | 11.8.6, tres nodos | Windows fijo / HP / VPS, MaxScale | `auditoria-operativa.json`: inserción sintética observada en HP; `replica-sql-vps.json`: IO/SQL Yes, errores 0, GTID y retraso 0 | Réplica asíncrona; no garantiza RPO cero | APROBADO |
| Conmutación SQL y reintegración | Dos MaxScale cooperativos con auto_failover/auto_rejoin | Windows fijo, HP y VPS | `perdida-servicios-vps.json`: promoción real de Windows fijo; `reintegracion-escritor-nuevo.json`: INSERT y DELETE confirmados llegan a los tres nodos con GTID nuevo | Caída de servicios Moodsitto, no apagado físico ni partición de red; replicación asíncrona | APROBADO |
| MongoDB replica set y mayoría | Tres miembros accesibles | VPS / Windows fijo / laptop | `perdida-servicios-vps.json`: elección real de Windows fijo, escritura/lectura por mayoría y eliminación sintética mientras mongod VPS seguía detenido; tres miembros saludables al volver | Requiere mayoría y conectividad; no ensaya pérdida de energía o router compartidos | APROBADO |
| Proxies SQL redundantes | Dos MaxScale con monitores cooperativos por mayoría | VPS / HP | `estado-ha-produccion.json`, `ha-proxies-reales.json`: caída alternada, escritura/lectura/rollback por el alterno y APIcore HTTP 200 | Requiere conectividad y mayoría; replicación SQL asíncrona, sin fencing físico | APROBADO |
| Clientes SQL HA | PHP y Python, dos endpoints | Aplicaciones locales y rama `codex/ha-sql-client` | `cliente-python-ha.json`, `ha-proxies-reales.json`: conexión con primer endpoint inaccesible | No reproduce transacciones inciertas; procesos Python previos requieren reinicio de aplicación | APROBADO |
| Coordinador académico alterno | Spider y FederatedX | VPS / laptop | `coordinador-ha.json`: caída del coordinador VPS, reconstrucción exacta de cuatro filas y CRUD alterno | Fragmentos compartidos sin réplica; túneles activos durante el ensayo | APROBADO EN LABORATORIO |
| HP y runners al cierre | Reconectado; MariaDB y ambos runners activos | HP Ubuntu | `hp-reconectado.json`: SSH correcto, réplica IO/SQL Yes, retraso 0 segundos | Lectura puntual; no acredita failover ni continuidad futura | APROBADO |
| Respaldos programados y restauración lógica | Timers activos y tarea externa | HP / VPS / laptop | `restauraciones-operativas.json`, `continuidad-panel.json`, `continuidad-copia-existente.json`, `tarea-continuidad.json`: restauraciones temporales y copias AES-256-GCM fuera del VPS | Objetos/conteos coincidentes; no acredita snapshot entre motores ni recuperación puntual | APROBADO |
| Custodia y recuperación de clave | DPAPI Windows + archivo privado en HP | Laptop / HP | `custodia-clave.json`: recuperación por SSH, coincidencia y nueva protección DPAPI comprobadas | Requiere conservar el acceso al HP o al perfil Windows; no es una custodia inmutable externa | APROBADO |
| Recuperación integral de servicios desde archivo | Paquete AES-256-GCM, originales bloqueados | Contenedores nuevos en red interna | `recuperacion-completa.json` y `recuperacion-completa-panel.json`: tres SQL, tres MongoDB, dos proxies, cuentas, contenido, elecciones, escrituras y reintegración | Capturas independientes por motor; no acredita recuperación de toda la red ni snapshot atómico SQL/MongoDB | APROBADO |
| Bases heterogéneas MariaDB/MongoDB | Ambos motores reales autenticados | MariaDB aislado y catálogo MongoDB del replica set | E6: lectura del catálogo y reconstrucción de 2 referencias SQL por aplicación | No es un JOIN SQL remoto ni una transacción atómica entre motores; MongoDB solo lectura | APROBADO |
| CONNECT Engine | ACTIVE en MariaDB Linux 11.8.6 de laboratorio | Coordinador aislado VPS y tabla InnoDB remota | E5: CRUD MYSQL remoto y verificación del archivo CSV físico de 2 filas | La biblioteca de Windows sigue NOT INSTALLED; no se toca producción | APROBADO |
| Comparación funcional distribuida | Spider/FederatedX y reconstrucción en los mismos hosts | Laptop / VPS | `20261201T074705Z-Comparacion.json`: cuatro resultados aprobados con duraciones | Duraciones de recorridos funcionales; no benchmark de rendimiento ni prueba GTID | APROBADO |
| Centro Integral PowerShell | 40 pruebas registradas | Laptop | SelfTest PS 5.1, UiSmokeTest, despacho real a Python, JSON sin ventana y exportación Markdown; nuevas filas de réplica VPS y copia externa | Las categorías con restauración y CRUD requieren confirmación explícita | APROBADO |

La ampliación académica tiene evidencia funcional en todos sus motores seleccionados y recorridos solicitados. La recuperación de servicios y redundancia de proxies tienen evidencia nueva. La disponibilidad ante la pérdida del router o energía compartidos sigue fuera de cobertura: los cuatro equipos no equivalen a cuatro ubicaciones independientes. No se afirma disponibilidad ilimitada ni RPO cero. Ver [auditoría de cierre y requisitos contrastados](AUDITORIA_INFRAESTRUCTURA_2026-11-30.md). Los documentos legales y la mejora del frontend no son criterios de este laboratorio.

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

## Evidencias operativas del 1 de diciembre

- [Topología y runners con PID/reinicios](estado-ha-produccion.json).
- [Caídas alternadas reales de MaxScale](ha-proxies-reales.json).
- [Driver Python y endpoint inaccesible](cliente-python-ha.json).
- [Recuperación integral aislada](recuperacion-completa.json) y [ejecución desde el panel](recuperacion-completa-panel.json).
- [Copias cifradas y restauración](continuidad-produccion.json).
- [Coordinador alterno académico](coordinador-ha.json).
- [Procedimientos y límites actuales](../../produccion/README.md).

- [Pérdida conjunta real de servicios del VPS](perdida-servicios-vps.json): 18,125 segundos observados para confirmar escritura SQL/MongoDB desde otros equipos; sin apagar el VPS.
- [Transacciones GTID del escritor promovido](reintegracion-escritor-nuevo.json): inserción y limpieza comprometidas verificadas en los tres nodos.
- [Segunda custodia del paquete cifrado](paquete-segunda-custodia.json) y su ejecución diaria en `continuidad-produccion.json`.

| Ensayo adicional | Alcance y resultado |
|---|---|
| SO nuevo en Windows fijo | `recuperacion-so-nuevo.json`: Ubuntu/Hyper-V, tres SQL y tres MongoDB restaurados, cuentas/índices/validadores, dos proxies, caída/reintegración y limpieza de VM/switch/disco aprobadas. Artefactos en caché; no acredita pérdida simultánea de los cuatro hosts. |

[Cierre operativo actualizado](CIERRE_RESILIENCIA_2026-12-01.md).

| Criterio de producción | Estado | Condición |
|---|---|---|
| Licencia de MaxScale 24.02 con tres servidores | PENDIENTE | Confirmar suscripción o completar sustitución libre; ver cierre de resiliencia. Las comprobaciones funcionales aprobadas no acreditan derecho de uso productivo. |
