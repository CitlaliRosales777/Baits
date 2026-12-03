param([string]$ReportPath)
# Solo lectura; comparte los accesos protegidos del panel, sin almacenarlos en el reporte.
$ErrorActionPreference='Stop'
$access=Import-Clixml -LiteralPath (Join-Path $env:LOCALAPPDATA 'Moodsitto\presentacion.credential.xml')
$request=@{user=$access.apicoreMaria.UserName;password=$access.apicoreMaria.GetNetworkCredential().Password}
$result=($request | ConvertTo-Json -Compress) | python (Join-Path $PSScriptRoot 'estado-ha.py')
if($LASTEXITCODE -ne 0){throw 'No se pudo verificar toda la topología HA.'}
if($ReportPath){[IO.File]::WriteAllText($ReportPath,($result -join "`n"),[Text.UTF8Encoding]::new($false))}
$result
