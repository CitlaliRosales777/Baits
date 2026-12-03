"""Segunda custodia del paquete integral cifrado; nunca transfiere su clave."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
from datetime import datetime, timezone

ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('windows_control',ROOT/'aplicar-admin.py')
win=importlib.util.module_from_spec(spec);spec.loader.exec_module(win)


def run():
    path=Path(os.environ['LOCALAPPDATA'])/'Moodsitto/continuidad/recuperacion-completa.aesgcm'
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    # Solo se acepta un directorio nuevo o previamente identificado como propio.
    win.windows(r"""$ErrorActionPreference='Stop';$d='C:\ProgramData\MoodsittoDR\disaster-kit';$m=Join-Path $d 'ownership.json';
if(Test-Path -LiteralPath $d){if(-not(Test-Path -LiteralPath $m)){throw 'Kit existente sin marcador'};$v=Get-Content -LiteralPath $m -Raw | ConvertFrom-Json;if($v.Tag -ne 'moodsitto.dr.kit.v1'){throw 'Kit ajeno'}}else{[void][IO.Directory]::CreateDirectory($d);[IO.File]::WriteAllText($m,'{"Tag":"moodsitto.dr.kit.v1"}')};
& icacls.exe $d /inheritance:r /grant:r '*S-1-5-18:(OI)(CI)F' '*S-1-5-32-544:(OI)(CI)F' | Out-Null;if($LASTEXITCODE -ne 0){throw 'No se pudo proteger el kit'};exit 0""")
    destination='C:/ProgramData/MoodsittoDR/disaster-kit/recuperacion-completa.partial'
    copied=subprocess.run(['scp','-i',win.SSH[4],'-o','IdentitiesOnly=yes','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','HostKeyAlgorithms=ssh-ed25519',str(path),'moodsitto-ssh@100.89.172.17:'+destination],capture_output=True,timeout=45)
    if copied.returncode:raise RuntimeError('No se duplicó el paquete integral cifrado')
    verified=win.windows(r"""$ErrorActionPreference='Stop';$d='C:\ProgramData\MoodsittoDR\disaster-kit';$p=Join-Path $d 'recuperacion-completa.partial';$h=(Get-FileHash -Algorithm SHA256 -LiteralPath $p).Hash.ToLowerInvariant();if($h -ne '"""+digest+"""'){throw 'No coincide la copia cifrada'};$target=Join-Path $d 'recuperacion-completa.aesgcm';if(Test-Path -LiteralPath $target){Copy-Item -LiteralPath $target -Destination (Join-Path $d 'recuperacion-completa-anterior.aesgcm') -Force};Move-Item -LiteralPath $p -Destination $target -Force;[Console]::Write($h)""")
    if verified!=digest:raise RuntimeError('No se verificó la segunda copia')
    return {'ObservedAtUtc':datetime.now(timezone.utc).isoformat(),'Status':'APROBADO','Destination':'Windows fijo / directorio privado de administradores','CiphertextSha256':digest,'EncryptedBytes':path.stat().st_size,'DecryptionKeyTransferred':False,'PreviousVersionRetained':True}


if __name__=='__main__':print(json.dumps(run(),indent=2))
