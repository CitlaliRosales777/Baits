# Continuidad de MariaDB y MongoDB

La copia externa se ejecuta desde la laptop y lee los motores del VPS por SSH/Tailscale. Conserva tres archivos AES-256-GCM: `moodsitto` SQL, `apicore` SQL y `moodsitto` MongoDB. La contraseña administrativa permanece en el VPS. La clave de cifrado se genera en Windows, se guarda con DPAPI para el usuario actual y no se incorpora a Git.

Los dumps pasan por memoria y SSH; no se escriben en claro en la laptop. El manifiesto de objetos y conteos se cifra y autentica junto al dump. Se autentica el archivo completo antes de enviarlo a restaurar. Cada restauración usa un esquema o espacio documental `moodsitto_dr_<uuid>`, comprueba conteos y lo elimina al terminar; nunca sustituye las bases operativas. SQL desactiva el binlog para las sesiones de restauración. Los eventos programados SQL se excluyen para evitar ejecutarlos durante un ensayo.

```powershell
# Requisito local: Python y el paquete de requirements.txt, además de SSH autorizado al VPS.
python -m pip install -r ./continuidad/requirements.txt
./continuidad/respaldo-externo.ps1
# Recupera copias guardadas sin generar otro dump desde las bases originales.
./continuidad/respaldo-externo.ps1 -VerifyExisting
# En otro perfil Windows, recupera primero la clave custodiada mediante SSH al HP.
# Requiere disponer de las copias cifradas y del acceso SSH previamente autorizado.
./continuidad/respaldo-externo.ps1 -VerifyExisting -RecoverKeyFromHp
./continuidad/programar.ps1
```

La tarea `Moodsitto-CopiaExternaCifrada` se programa a las 09:00 de la zona horaria de Windows, bajo el usuario actual, sin elevación y con recuperación de ejecuciones omitidas. Requiere sesión de usuario iniciada, laptop encendida y conectividad al VPS. No superpone ejecuciones. El panel ofrece el mismo recorrido con confirmación y exportación, más una consulta de solo lectura al tercer nodo SQL.

Copias, clave DPAPI e informe reciente: `%LOCALAPPDATA%\Moodsitto\continuidad`. Esa ubicación queda fuera del repositorio. `ultimo-resultado.json` permite revisar el resultado de la tarea sin exponer registros ni secretos. Consultar también `Get-ScheduledTaskInfo Moodsitto-CopiaExternaCifrada`.

La clave tiene una segunda custodia en el HP: `~/.local/share/moodsitto-continuidad/aes256-laptop.key`, con permisos 0600 en directorio 0700 del usuario `fredy`. Se transmite por SSH y nunca aparece en informes ni argumentos de procesos. Se verifica que una clave existente coincida antes de reutilizarla; no se reemplaza una clave diferente. `probar-custodia.ps1` comprobó su recuperación y protección con DPAPI sin tocar la credencial original. El archivo del HP es un secreto protegido por permisos; no se afirma que su disco esté cifrado. Si el HP no responde, las copias del VPS continúan y el informe marca `KeyEscrowStatus=PENDIENTE`.

Son respaldos lógicos independientes: no garantizan una instantánea atómica SQL/MongoDB ni recuperación a un instante arbitrario mediante oplog/binlog. El ensayo verifica objetos y conteos, no equivalencia completa de cada valor ni de toda la configuración de los hosts. El almacenamiento en laptop constituye otra máquina; no es almacenamiento inmutable. La recuperación depende de conservar acceso SSH al HP o el perfil DPAPI; la pérdida conjunta de esos accesos requiere una custodia externa adicional. No se debe publicar la clave en el repositorio o el chat.

Las copias cifradas se conservan para permitir recuperación. El script no elimina automáticamente respaldos históricos. Límite de este recorrido en memoria: 256 MiB de salida por comando; para un crecimiento mayor hace falta adaptar el flujo a streaming y establecer una política de retención y capacidad.

Evidencias de ejecución y límites generales: [auditoría de infraestructura](../docs/pruebas/AUDITORIA_INFRAESTRUCTURA_2026-11-30.md).
