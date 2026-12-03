# Moodsitto: interfaz, APIcore e infraestructura

Esta rama integra los tres componentes del proyecto. La aplicación actual usa APIcore; `backend/` y las páginas antiguas de `fronted/` se conservan para compatibilidad. La raíz pública actual es **fronted/fronted**.

## Instalación para el maestro: dos opciones

Seguir [la guía de instalación](instalacion/README.md): Docker automatizado o instalación nativa para Windows/Linux, con MariaDB y MongoDB propias. El configurador genera claves locales y una cuenta demo. No necesita acceso al HP, VPS ni Tailscale. Groq y correo requieren configuración privada adicional.

Entrega lista para descargar:

- [Paquete ZIP con código, instrucciones y guía PDF](docs/entrega/Moodsitto_para_el_maestro.zip).
- [Guía PDF: ambas instalaciones y 53 casos de prueba](docs/entrega/Moodsitto_guia_del_maestro_instalacion_y_pruebas.pdf).
- [Sumas SHA-256 para comprobar los archivos descargados](docs/entrega/SHA256SUMS.txt).

El ZIP contiene la versión de código `93f75e1` y la guía en `Moodsitto/GUIA_DEL_MAESTRO.pdf`; se distribuye como una entrega fija, sin credenciales privadas.

## Inicio local con infraestructura ya configurada

1. Configurar de forma privada `apicore/api/v1/php/.env` desde su `.env.example`, con acceso autorizado a MariaDB y MongoDB. No subir secretos.
2. Desde `apicore/api/v1/php`, ejecutar `php -S localhost:8000 index.php`.
3. Desde la raíz de este repositorio, ejecutar `php -S localhost:5500 -t fronted/fronted fronted/router-local.php`.
4. Abrir http://localhost:5500. La API local usa el puerto 8000; producción usa `/api` bajo HTTPS.

Los scripts de infraestructura conservan sus instrucciones de configuración en sus carpetas. No ejecutar migraciones o recuperación contra datos existentes sin revisar el alcance. La guía PDF y el ZIP docente de `docs/entrega/` se versionan como entrega autorizada; los demás PDF e informes generales se conservan locales. Las licencias de fuentes se conservan como texto.

## Validación

- API: `php apicore/api/v1/php/tests/run.php`.
- Infraestructura: `python -m unittest discover -s tests -p 'test_*.py'`.
- Panel: `./presentacion/interfaz-pruebas.ps1 -SelfTest`.
- Repositorio: `./tests/validar-repositorio.ps1`.

---

# Moodsitto DB Manager

Infraestructura híbrida de Moodsitto con MariaDB y MongoDB Community. Parte de la infraestructura está desplegada y comprobada; cada afirmación se limita a las pruebas registradas.

## Verificación actual del 1 de diciembre de 2026

MariaDB dispone de tres nodos GTID y dos proxies MaxScale cooperativos (VPS y HP).
PHP/Python admiten ambos proxies. La caída alternada real de cada proxy mantuvo
escritura sintética con rollback y APIcore HTTP 200; los runners conservaron sus
PID y cero reinicios. La recuperación desde el paquete cifrado reconstruyó tres
MariaDB, tres MongoDB, usuarios y dos proxies aislados, comparó datos y verificó
conmutación y reintegración. El panel registra 40 pruebas. Consultar la
[guía de producción y límites](produccion/README.md), el
[cierre con recuperación de SO nuevo](docs/pruebas/CIERRE_RESILIENCIA_2026-12-01.md) y la
[matriz actual](docs/pruebas/MATRIZ_TECNOLOGIAS_DISTRIBUIDAS.md).

## Verificación anterior del 30 de noviembre de 2026

La [auditoría de infraestructura](docs/pruebas/AUDITORIA_INFRAESTRUCTURA_2026-11-30.md) registra 20 comprobaciones operativas aprobadas (19 del panel seguro y la nueva réplica SQL VPS), tres restauraciones de respaldos y nueve comprobaciones distribuidas reales. Se añadieron copias externas AES-256-GCM, recuperación desde archivos guardados, custodia de clave en HP y una tarea diaria ejecutada correctamente. El panel contiene 35 pruebas. Consultar la [matriz completa](docs/pruebas/MATRIZ_TECNOLOGIAS_DISTRIBUIDAS.md) para distinguir pruebas actuales, conmutaciones históricas y límites de redundancia/DR.

## Estado histórico al 19 de noviembre de 2026

- **APROBADO:** MariaDB 11.4.3 principal en `desktop-smecf2n`; esquema híbrido de 23 tablas; usuarios mínimos y laboratorio validado.
- **APROBADO:** MariaDB 11.8.6 ligera en HP; respaldo/restauración de 23 tablas y runners protegidos activos.
- **APROBADO:** MariaDB replica por GTID hacia HP; hilos IO/SQL activos, retraso 0 y escritura/eliminación sintética verificadas.
- **APROBADO:** MongoDB 8.0 con VPS PRIMARY prioridad 2, Windows fijo SECONDARY prioridad 1 y laptop SECONDARY prioridad 0; cuatro colecciones, escritura mayoritaria, réplica, respaldo y restauración comprobados.
- **PENDIENTE:** prueba autenticada del asistente backend con credenciales entregadas al equipo y copia cifrada fuera del HP.

Consulte [el inventario real](docs/INVENTARIO_REAL.md), [la arquitectura](docs/arquitectura/ARQUITECTURA.md), [el estado de aceptación](docs/pruebas/ESTADO_ACEPTACION.md) y [la guía de presentación](presentacion/GUIA_DEMO.md).

## Estructura

La [ampliación de motores distribuidos](laboratorio/distribuido/README.md) utiliza contenedores separados de producción y dos equipos físicos. Spider, FederatedX, fragmentación física, particionamiento y XA tienen categorías propias en PowerShell. Su estado real se limita a [la matriz integral y sus evidencias](docs/pruebas/MATRIZ_TECNOLOGIAS_DISTRIBUIDAS.md).

- `mariadb/`: esquema híbrido, replicación, seguridad, configuración, respaldo y restauración.
- `mongodb/`: colecciones, replica set, seguridad, configuración, respaldo y restauración.
- `despliegue/`: procedimientos por equipo; requieren ejecución administrativa explícita.
- `laboratorio/`: fragmentación separada de los datos operativos.
- `monitoreo/`: diagnóstico ligero desde Windows.
- `presentacion/`: preflight, demostración y contingencia.
- `presentacion/interfaz-pruebas.ps1`: interfaz de Windows para ejecutar y documentar las pruebas de la exposición.
- `backend-integracion/`: asistente guiado y verificadores para backend.
- `tests/`: validaciones estáticas y pruebas no destructivas.

## Seguridad

No hay credenciales reales en Git. Copie plantillas `.env.example` a `.env` localmente. Los servicios escuchan en localhost y direcciones Tailscale confirmadas, con reglas por origen. Nunca publique `secrets/`, archivos `.env`, keyfiles o respaldos.

