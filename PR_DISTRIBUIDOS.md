## Resultado

Añade laboratorios reales Spider, FederatedX y CONNECT, con datos físicamente repartidos entre laptop y VPS, separados de las bases operativas. Comprueba además la integración de referencias entre MariaDB y el catálogo real de MongoDB. El Centro Integral PowerShell contiene 35 pruebas, resultados APROBADO/PARCIAL/PENDIENTE/BLOQUEADO, tiempos, exportación y ejecución sin ventana. Completa copias externas cifradas, custodia de clave en HP y verificación del tercer nodo SQL.

## Verificación

- CRUD Spider y FederatedX, con lectura directa de cada fragmento.
- CONNECT: CRUD MYSQL remoto y verificación del archivo CSV real.
- MongoDB real autenticado + referencias MariaDB: reconstrucción por aplicación, sin leer diarios ni escribir MongoDB.
- Fragmentación horizontal/vertical local y distribuida; reconstrucción JOIN/UNION ALL e identificadores únicos.
- Particionamiento InnoDB RANGE/HASH, identificado como local.
- Pérdida controlada del contenedor sintético VPS, error real y recuperación verificada.
- XA PREPARE/RECOVER/COMMIT/ROLLBACK y recuperación de una transacción preparada tras reiniciar el participante.
- Dump laptop → restauración VPS con comparación exacta y hash.
- Tests Python de seguridad y regresión de transporte LF; SelfTest y UiSmokeTest PS 5.1; exportación real de reporte.
- Auditoría actual: 19 pruebas seguras aprobadas y consulta adicional de réplica VPS aprobada; IO/SQL Yes, errores 0 y retraso 0 en ambas réplicas SQL.
- Tres restauraciones de respaldos programados aprobadas: SQL Moodsitto, SQL APIcore y MongoDB.
- Tres copias externas AES-256-GCM hacia laptop, manifiesto autenticado y restauración temporal; recuperación posterior desde los archivos guardados sin generar dumps nuevos.
- Clave protegida por DPAPI en Windows y custodiada en un archivo privado del HP; recuperación por SSH y nueva protección DPAPI comprobadas sin publicar la clave.
- Tarea diaria ejecutada desde Programador de tareas: código 0 y tres restauraciones aprobadas.
- Diez tests Python, SelfTest de 35 filas y UiSmokeTest; recuperación histórica SQL/MongoDB exportada con su fecha original.

## Alcance y limitaciones

La matriz integral distingue resultados actuales de históricos. La arquitectura elegida es exclusivamente MariaDB y MongoDB; SQL Server y Durus quedan fuera de alcance. Los plugins MariaDB se instalaron solo en el coordinador aislado. La coordinación XA es académica, no un gestor 2PC de producción. El HP se reconectó: la lectura final confirmó MariaDB y ambos runners activos, réplica IO/SQL Yes y 0 segundos de retraso. Se renovó el inventario de los tres nodos. No se modificaron sus servicios. La verificación puntual no sustituye una prueba de failover operativo.

La resiliencia integral permanece parcial: coordinador académico y proxy conservan puntos únicos de fallo; no se reconstruyeron hosts completos. Los respaldos lógicos no garantizan una instantánea atómica entre motores ni recuperación puntual. La custodia depende del perfil Windows o del acceso SSH al HP. Los límites y las evidencias actuales están en `docs/pruebas/AUDITORIA_INFRAESTRUCTURA_2026-11-30.md` y la matriz integral.

Evidencias JSON y documentación en `laboratorio/distribuido/evidencias/` y `docs/pruebas/`. No fusionar automáticamente.
