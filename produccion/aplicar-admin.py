"""Aplica exclusivamente los nuevos orígenes HA mediante el acceso SSH ya autorizado."""
import base64
import json
import os
from pathlib import Path
import subprocess
import importlib.util
from datetime import datetime, timezone

SSH = ['ssh', '-b', '100.86.5.50', '-i', str(Path.home()/'.ssh/moodsitto_replica_vps_20261128'),
       '-o', 'IdentitiesOnly=yes', '-o', 'BatchMode=yes', '-o', 'StrictHostKeyChecking=yes',
       '-o', 'HostKeyAlgorithms=ssh-ed25519', 'moodsitto-ssh@100.89.172.17']


def windows(script):
    encoded = base64.b64encode(script.encode('utf-16le')).decode()
    result = subprocess.run(SSH + ['powershell.exe', '-NoProfile', '-NonInteractive', '-EncodedCommand', encoded], capture_output=True, timeout=45)
    if result.returncode:
        raise RuntimeError('La operación administrativa no terminó; no se exportan mensajes SQL privados')
    return result.stdout.decode('utf-8', errors='replace').strip()


if __name__ == '__main__':
    local = Path(os.environ['LOCALAPPDATA'])/'Moodsitto/produccion/habilitar-ha.sql'
    if not local.is_file():
        raise SystemExit('Prepara primero el archivo administrativo privado.')
    # Los roles pueden cambiar: aplica DDL en el escritor observado, nunca en una réplica.
    source = Path(__file__).resolve().parents[1]/'continuidad/respaldo-externo.py'
    spec = importlib.util.spec_from_file_location('backup', source)
    backup = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(backup)
    role = backup.sql('SELECT CONCAT(@@server_id,CHAR(124),@@read_only+0);').decode().strip()
    if role == '3|0':
        backup.sql(None, data=b'SET SESSION sql_log_bin=1;\n' + local.read_bytes())
        print(json.dumps({'ObservedAtUtc':datetime.now(timezone.utc).isoformat(), 'Status':'APROBADO',
                          'Target':'VPS / server_id 3 / escritor observado', 'NewAccountOrigins':5,
                          'CredentialsPrinted':False, 'ReplicatedDDL':True}))
        raise SystemExit(0)
    folder = windows("$p=Join-Path $env:LOCALAPPDATA 'Moodsitto\\ha'; [void][IO.Directory]::CreateDirectory($p); [Console]::Write($p)")
    if not folder.lower().startswith('c:\\users\\moodsitto-ssh\\appdata\\local\\moodsitto\\ha'):
        raise SystemExit('El destino SSH no corresponde al perfil esperado.')
    target = folder.replace('\\','/') + '/habilitar-ha.sql'
    args = ['scp', '-i', SSH[4], '-o', 'IdentitiesOnly=yes', '-o', 'BatchMode=yes', '-o', 'StrictHostKeyChecking=yes', str(local), 'moodsitto-ssh@100.89.172.17:' + target]
    subprocess.run(args, check=True, capture_output=True, timeout=30)
    # La clave root se lee en el host que ya la custodia; no sale por SSH ni aparece en argv.
    script = r'''$ErrorActionPreference='Stop'
$path=Join-Path $env:LOCALAPPDATA 'Moodsitto\ha\habilitar-ha.sql'
$secrets='C:\Users\kdl_m\OneDrive\Documentos2\ChatGPT\moodsito dbmanager\secrets\windows-fixed.env'
$client='C:\Program Files\MariaDB 11.8.6 Moodsitto\mariadb-11.8.6-winx64\bin\mariadb.exe'
$line=Get-Content -LiteralPath $secrets | Where-Object {$_ -match '^MARIADB_ROOT_PASSWORD='} | Select-Object -First 1
if(-not $line){throw 'No está disponible el acceso administrativo local.'}
$prior=$env:MYSQL_PWD
try {
 $env:MYSQL_PWD=($line -split '=',2)[1]
 $state=@(& $client --batch --skip-column-names --connect-timeout=5 -h 127.0.0.1 -u root -e 'SELECT CONCAT(@@server_id,CHAR(124),@@read_only+0);' 2>&1)
 if($LASTEXITCODE -ne 0 -or ($state -join '').Trim() -ne '1|0'){throw 'El destino no es el primario esperado.'}
 $sql=[IO.File]::ReadAllText($path)
 $result=@($sql | & $client --binary-mode --batch --skip-column-names -h 127.0.0.1 -u root 2>&1)
 if($LASTEXITCODE -ne 0){throw 'No se completaron los nuevos orígenes HA.'}
 Write-Output 'APROBADO: orígenes privados HA aplicados en el primario.'
} finally {
 $env:MYSQL_PWD=$prior
 # Solo se elimina la copia temporal de este procedimiento, nunca el archivo de credenciales.
 if(Test-Path -LiteralPath $path){Remove-Item -LiteralPath $path}
}
'''
    message = windows(script)
    print(json.dumps({'ObservedAtUtc':datetime.now(timezone.utc).isoformat(), 'Status':'APROBADO',
                      'Target':'Windows fijo / server_id 1', 'NewAccountOrigins':5,
                      'CredentialsPrinted':False, 'Result':message}))
