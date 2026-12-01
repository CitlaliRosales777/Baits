# Resiliencia comprobada el 1 de diciembre de 2026

Alcance: servicios de datos MariaDB/MongoDB, proxies, clientes SQL y recuperación.
Equipos disponibles: HP Ubuntu, VPS, Windows fijo y laptop. SQL Server y Durus
permanecen fuera del alcance por decisión del equipo.

| Recorrido real | Resultado y evidencia |
|---|---|
| Topología SQL y monitores | Tres nodos, un escritor, dos MaxScale cooperativos por mayoría; [estado](estado-ha-produccion.json) |
| Cada proxy detenido | Escritura/lectura/rollback por la ruta alterna y APIcore HTTP 200; [caídas](ha-proxies-gpl.json) |
| SQL/MongoDB/proxy VPS detenidos juntos | Windows fijo asumió escrituras SQL y MongoDB; confirmación en 18,125 s; [servicios VPS](perdida-servicios-vps.json) |
| Replicación desde el nuevo escritor | INSERT confirmado en los tres nodos con GTID `0-1-232`; DELETE confirmado con `0-1-233`; [reintegración](reintegracion-escritor-nuevo.json) |
| Recuperación desde copias guardadas | Tres SQL, tres MongoDB y dos proxies nuevos, originales inaccesibles; [recuperación aislada](recuperacion-completa-panel.json) |
| Sistema operativo nuevo | VM Ubuntu en Hyper-V, red sin gateway, imágenes locales verificadas, recuperación completa y nueva elección; [SO nuevo](recuperacion-so-gpl.json) |
| Copias y custodia | AES-256-GCM, copia integral en laptop y Windows fijo, clave separada y custodia HP; [tarea completa](continuidad-produccion.json) |
| Runners HP | Mismos PID 3221/3227, inicio 06:23:51 UTC y cero reinicios antes/después de las pruebas; [SO nuevo](recuperacion-so-gpl.json) y [VPS](perdida-servicios-vps.json) |
| Integración y CI | 22 regresiones, 40 pruebas registradas en panel, sintaxis y validación de repositorio; [CI](https://github.com/CitlaliRosales777/Baits/actions/workflows/infra-ha.yml) |

El ensayo de SO nuevo tardó 645,579 s desde artefactos ya almacenados; la fase de
recuperación dentro de Ubuntu duró 110,956 s. El tiempo inicial de descarga y
preparación de imágenes no está incluido. Son mediciones de este recorrido, no
objetivos de recuperación garantizados. La VM usó tres GiB y dos CPU limitadas
al 50%; se eliminaron su disco y switch propios al terminar.

Los miembros recuperados del ensayo están juntos en una VM. La caída interna
detiene un grupo de contenedores que representa un nodo de cada servicio; no
apaga el hipervisor. Ese recorrido comprueba reconstrucción y lógica de
conmutación, y no convierte la VM temporal en un reemplazo físicamente redundante
de los tres equipos operativos. La prueba separada del VPS sí usa nodos originales
en equipos distintos.

La caída conjunta del VPS detuvo tres servicios concretos de Moodsitto. No apagó
el host, Tailscale, SSH ni otras aplicaciones. Se validó previamente ausencia de
bases de otras aplicaciones, igualdad GTID, mayoría MongoDB y respaldo reciente.
La prueba tiene watchdog y recuperación en `finally`.

El coordinador alterno académico también reconstruyó cuatro filas exactas y
ejecutó CRUD durante la caída de su coordinador VPS. Los fragmentos del laboratorio
siguen sin réplica y sus túneles se habilitan durante el recorrido; no es una
dependencia del plano de datos operativo.

## Proxies GPL desplegados y recuperación repetida

Ambos proxies operativos usan MaxScale 23.08.13 por digest
`sha256:166f6e0b95f318cdc82eeddf516557a96b2ed06768f2ff2d49a0874503503020`.
La licencia de esta rama cambió a GPL v2 o posterior el 21 de septiembre de 2026.
No se requiere la suscripción de MaxScale 24.02 para esta versión. La sustitución
se hizo primero en HP y después en VPS, con escritura/lectura/rollback antes de
aceptar cada proxy. Se conservaron los anteriores detenidos con reinicio desactivado;
no se modificaron los motores ni los runners del HP.

Evidencia: [migración](migracion-gpl.json), [caída alterna de los nuevos proxies](ha-proxies-gpl.json),
[captura cifrada de su configuración real](backup-completo-gpl.json) y
[recuperación desde Ubuntu nuevo con los proxies GPL](recuperacion-so-gpl.json).
Los dos procesos corren sin root, con límites de recursos y API administrativa
apagada. El estado consulta la ruta de configuración realmente montada, también
después de migrar; la recuperación usa la misma imagen GPL.

Mantenimiento: el artefacto público comprobado es 23.08.13. Las notas oficiales
anuncian 23.08.15, cuyo tag y repositorio públicos exactos consultados no lo ofrecen.
Estas pruebas funcionales no certifican incluir las correcciones de revisiones
posteriores. Revisar disponibilidad y parches antes de exponer el producto al público
y planificar sustitución o actualización antes del fin de soporte de 23.08
(1 de agosto de 2027).

Fuentes: [licencia 23.08](https://github.com/mariadb-corporation/MaxScale/blob/23.08/licenses/LICENSE2308.TXT),
[notas 23.08.15](https://github.com/mariadb-corporation/mariadb-docs/blob/main/release-notes/maxscale/23.08/23.08.15.md),
[política de mantenimiento](https://mariadb.com/wp-content/uploads/2025/11/mariadb-engineering-policies-v4-31_policy_1210.pdf).

## Límites que permanecen

- La [comprobación de red](dominios-red-energia.json) encontró una misma salida
  HTTPS para HP, Windows fijo y laptop, y otra para VPS. Windows fijo respondió
  además por LAN directa. La pérdida de un enlace común puede romper ambas
  mayorías. No se acredita independencia de energía; solo se observó batería
  en la laptop. Ubicar Windows fijo en una tercera ubicación con red y energía
  independientes separaría los tres dominios de ambos conjuntos, conservando
  estos cuatro equipos.
- MariaDB es asíncrono: no se garantiza RPO cero ni fencing físico ante toda
  partición de red. Los clientes no repiten transacciones de resultado incierto.
- Las capturas por motor no constituyen un snapshot atómico SQL/MongoDB.
- La tarea Windows depende del inicio del perfil; existen timers independientes
  HP/VPS. El procedimiento de recuperación requiere acceso administrativo y a la
  clave custodiada, además del paquete cifrado.
- Estas pruebas no certifican disponibilidad del alojamiento público frontend/API,
  recuperación de toda la red, ni la pérdida simultánea de los cuatro equipos.

No se declara eliminada toda posibilidad de fallo ni disponibilidad continua del
producto completo. Los componentes y recorridos aprobados tienen evidencia
separada. Operación y comandos en [producción](../../produccion/README.md).
