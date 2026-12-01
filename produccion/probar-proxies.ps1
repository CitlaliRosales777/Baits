param([string]$ReportPath)
# El test escribe solo datos sintéticos y revierte su transacción en cada conexión.
$ErrorActionPreference='Stop'
$access=Import-Clixml -LiteralPath (Join-Path $env:LOCALAPPDATA 'Moodsitto\presentacion.credential.xml')
$request=@{user=$access.apicoreMaria.UserName; password=$access.apicoreMaria.GetNetworkCredential().Password; endpoints=@('100.94.145.63:4006','100.112.196.81:4006')}
$json=($request | ConvertTo-Json -Compress) | python (Join-Path $PSScriptRoot 'probar-proxies.py')
if($LASTEXITCODE -ne 0){throw 'El ensayo no terminó; los finally arrancaron los proxies.'}
if($ReportPath){[IO.File]::WriteAllText($ReportPath,($json -join "`n"),[Text.UTF8Encoding]::new($false))}
$json
