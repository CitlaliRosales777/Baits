# Auditoría de implementación MariaDB / MongoDB

Revisión del 30 de noviembre de 2026, America/Tijuana. Los JSON emplean UTC y pueden mostrar 1 de diciembre. La ampliación solicitada se contrastó con el archivo de requisitos original, la matriz, el panel y los servicios accesibles por Tailscale.

## Comprobaciones ejecutadas

| Alcance | Resultado | Evidencia |
|---|---|---|
| 19 pruebas seguras del panel: red de cuatro equipos, recursos, SQL principal/HP, replicación SQL sintética, MongoDB y mayoría, modelo híbrido, auditoría, permisos, timers, monitoreo/runners, backend, APIcore, seguridad y laboratorio | 19 APROBADO | [Auditoría operativa](auditoria-operativa.json) |
| Tercer nodo SQL del VPS: server_id 3, read_only 1, IO/SQL Yes, errores 0 y retraso 0 | APROBADO | [Réplica VPS](replica-sql-vps.json) |
| Restauraciones de respaldos programados: SQL Moodsitto, SQL APIcore, MongoDB | 3 APROBADO | [Restauraciones](restauraciones-operativas.json) |
| Spider, FederatedX, CONNECT, MariaDB/MongoDB, fragmentación, particionamiento, XA, migración y caída de fragmento | 9 APROBADO | [Recorrido completo](../../laboratorio/distribuido/evidencias/20261201T074402Z-Todo.json) |
| Comparación funcional con CRUD y reconstrucción en los mismos hosts | 4 APROBADO | [Comparación ejecutada](../../laboratorio/distribuido/evidencias/20261201T074705Z-Comparacion.json); no es un benchmark ni una nueva prueba GTID |
| Copias externas AES-256-GCM, manifiesto autenticado y restauración temporal | 3 APROBADO | [Integración con el panel](continuidad-panel.json) |
| Recuperación de copias cifradas guardadas, sin generar dumps nuevos | 3 APROBADO | [Copia existente](continuidad-copia-existente.json) |
| Custodia de clave en HP y recuperación por SSH con nueva protección DPAPI | APROBADO | [Prueba de custodia](custodia-clave.json) |
| Tarea diaria de copia: ejecución real desde Programador de tareas | Código 0 | [Tarea y resultado de sus tres restauraciones](tarea-continuidad.json) |
| Conmutación SQL con escritura de APIcore y retorno; elección MongoDB con escritura por mayoría | Ensayos históricos APROBADO, conservados con su fecha original | [SQL principal](historico-recuperacion-MariaDB-WindowsFijo.json), [SQL réplica](historico-recuperacion-MariaDB.json), [MongoDB](historico-recuperacion-MongoDB.json) |

El panel contiene ahora 35 pruebas: conserva las 33 anteriores y añade la réplica SQL del VPS y la copia externa cifrada. También permite ejecutar las mismas comprobaciones sin ventana, con salida JSON y sin duplicar las funciones de validación:

La validación del código aprobó diez pruebas Python (incluidas corrupción GCM, clave incorrecta y continuidad con HP inaccesible), SelfTest de 35 filas, validación del repositorio y UiSmokeTest de las cuatro secciones del panel con despacho real y exportación. [Lectura final del HP](hp-cierre-auditoria.json): MariaDB y ambos runners activos, IO/SQL Yes y retraso 0.

```powershell
./presentacion/interfaz-pruebas.ps1 -RunTests safe -ReportPath ./evidencias-locales/operativa.json
./presentacion/interfaz-pruebas.ps1 -RunTests restore-maria,restore-mongo,restore-apicore -IncludeIsolatedRestores
./presentacion/interfaz-pruebas.ps1 -RunTests continuity-encrypted -IncludeIsolatedRestores
```

Las copias externas y su clave se almacenan en la laptop, fuera de Git. La tarea diaria `Moodsitto-CopiaExternaCifrada` usa el usuario actual a las 09:00 y recupera ejecuciones omitidas cuando pueda ejecutarse. Ver [procedimiento, requisitos y recuperación](../../continuidad/README.md). La tarea requiere sesión iniciada y conectividad; su programación no equivale a una garantía de funcionamiento con la laptop apagada.

## Cobertura y límites

Spider/FederatedX/CONNECT son implementaciones académicas reales en contenedores aislados entre dos máquinas físicas. La aplicación conserva MariaDB/MongoDB operativos. No se instalan plugins nuevos sobre las bases compartidas, no se detienen servicios del HP y no se cambian los runners.

No se repiten caídas operativas para actualizar una fecha: la salud y la replicación tienen evidencia actual; las conmutaciones tienen evidencias históricas explícitas. MaxScale tiene `auto_failover` y `auto_rejoin` configurados, y su API administrativa está deshabilitada; que `maxctrl` no conecte no demuestra que el listener SQL 4006 esté caído. El panel comprobó APIcore y su ruta por MaxScale. Las réplicas SQL y MongoDB mantienen su topología observada.

La redundancia no cubre todos los componentes: el coordinador académico y el proxy MaxScale conservan un punto único de fallo. XA no incluye un coordinador durable de producción. Las copias son lógicas por motor, sin snapshot atómico SQL/MongoDB ni recuperación puntual. La verificación compara objetos y conteos, no todos los valores ni las configuraciones completas de hosts. La clave dispone ahora de custodia independiente en el HP, pero la pérdida conjunta del perfil Windows y el acceso SSH al HP no fue ensayada. Tampoco se reconstruyeron hosts completos. Estas limitaciones se conservan visibles y no se presentan como resueltas.

SQL Server y Durus están excluidos por la elección expresa de MariaDB y MongoDB. Los requisitos de interfaz web, textos legales y Groq son entregables de otras ramas; este informe acredita infraestructura y DB Manager, no su finalización.
