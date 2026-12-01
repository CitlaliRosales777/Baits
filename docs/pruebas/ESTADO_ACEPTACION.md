# Estado de criterios de aceptación

Esta tabla conserva el estado histórico de las primeras entregas. La [auditoría actual del 30 de noviembre](AUDITORIA_INFRAESTRUCTURA_2026-11-30.md) y la [matriz integral](MATRIZ_TECNOLOGIAS_DISTRIBUIDAS.md) contienen las verificaciones recientes, incluidos respaldos externos cifrados, replicación y laboratorios distribuidos.

Actualización del 1 de diciembre: la [guía de producción](../../produccion/README.md)
y la matriz registran dos proxies cooperativos, clientes HA, recuperación integral
aislada y continuidad de los runners. Las filas siguientes conservan sus fechas;
no deben interpretarse como un diagnóstico actual del frontend o de los motores.

| Criterio | Estado | Evidencia o bloqueo |
|---|---|---|
| Comunicación Tailscale | APROBADO | `tailscale status/ping` desde `desktop-smecf2n` a los otros tres candidatos |
| Recursos dimensionados | APROBADO | inventario real de Windows fijo, VPS y HP; laptop pendiente de inventario administrativo |
| MariaDB principal | APROBADO | 11.4.3, GTID/binlog, 23 tablas y catálogos verificados |
| MariaDB réplica y runners HP | APROBADO | IO/SQL `Yes`, retraso 0, inserción/eliminación replicadas y runners activos |
| MongoDB tres miembros | APROBADO | VPS PRIMARY p2, Windows fijo SECONDARY p1, laptop SECONDARY p0; todos health 1 |
| Esquema híbrido | APROBADO | 23 tablas y cuatro colecciones desplegadas |
| Usuarios/permisos | APROBADO | usuarios mínimos app/replicación, autenticación interna y firewalls por Tailscale |
| Fragmentación local histórica | APROBADO | horizontal 4/4 y vertical 2/2 reconstruidas en una instancia; esto no acredita distribución física entre servidores |
| Auditoría | APROBADO | tablas/colección y evento sintético replicado |
| Respaldos/restauración | APROBADO | MongoDB recuperó las cuatro colecciones base y la del historial de APIcore. MariaDB recuperó las 23 tablas base de moodsitto. |
| Monitoreo | APROBADO | script ejecutado; detecta correctamente laptop MongoDB pendiente |
| Demostración | PENDIENTE | guion preparado; requiere infraestructura activa |
| APIcore en laptop | APROBADO | registro y sesión de prueba realizados contra la base apicore del principal |
| Tablas de inicio de sesión del backend Moodsitto | APROBADO | el principal permite consultar users, api_tokens y login_intentos |
| Restauración de APIcore | APROBADO | El HP generó la copia y recuperó cinco tablas en un esquema temporal. La copia contenía una cuenta de prueba y cero recordatorios. |
| Persistencia del tablero | APROBADO EN LOS MOTORES | PHP escribió y leyó datos sintéticos en ambos motores y comprobó el acceso por cuenta. MongoDB confirmó por mayoría y el documento se observó en el fijo y en la laptop. |
| Tablero completo en la laptop | PENDIENTE | Falta habilitar el controlador MongoDB en XAMPP, usar las dos cuentas de aplicación y repetir el recorrido desde el navegador. |
| Caída controlada | PENDIENTE | la recuperación operativa de la mayoría MongoDB fue observada; falta un ensayo controlado con tiempos |
| Paquete backend | APROBADO (estático) | asistentes y verificadores presentes |
| Asistente probado | PENDIENTE | sintaxis aprobada; ejecución desde laptop requiere motores/credenciales finales |
| Contratos/incompatibilidades | APROBADO | documentación basada en rama backend observada |

Las filas PENDIENTE no se presentan como infraestructura funcional.

La ampliación de Spider, FederatedX y tecnologías adicionales se evalúa en [la matriz integral](MATRIZ_TECNOLOGIAS_DISTRIBUIDAS.md). Esta tabla histórica no acredita por sí misma motores distribuidos ni transacciones entre nodos.

