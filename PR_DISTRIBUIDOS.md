## Resultado

Añade laboratorios reales Spider, FederatedX y CONNECT, con datos físicamente repartidos entre laptop y VPS, separados de las bases operativas. Comprueba además la integración de referencias entre MariaDB y el catálogo real de MongoDB. Integra 13 categorías nuevas en el Centro Integral PowerShell (33 pruebas en total), con resultados APROBADO/PARCIAL/PENDIENTE/BLOQUEADO, tiempos y exportación.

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

## Alcance y limitaciones

La matriz integral distingue resultados actuales de históricos. La arquitectura elegida es exclusivamente MariaDB y MongoDB; SQL Server y Durus quedan fuera de alcance. Los plugins MariaDB se instalaron solo en el coordinador aislado. La coordinación XA es académica, no un gestor 2PC de producción. El HP se reconectó: la lectura final confirmó MariaDB y ambos runners activos, réplica IO/SQL Yes y 0 segundos de retraso. Se renovó el inventario de los tres nodos. No se modificaron sus servicios. La verificación puntual no sustituye una prueba de failover operativo.

Evidencias JSON y documentación en `laboratorio/distribuido/evidencias/` y `docs/pruebas/MATRIZ_TECNOLOGIAS_DISTRIBUIDAS.md`. No fusionar automáticamente.
