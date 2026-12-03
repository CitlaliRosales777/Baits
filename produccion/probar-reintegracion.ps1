param([string]$ReportPath)
# El registro sintético se confirma para comprobar GTID y se elimina con otro commit.
$ErrorActionPreference='Stop'
$access=Import-Clixml -LiteralPath (Join-Path $env:LOCALAPPDATA 'Moodsitto\presentacion.credential.xml')
$payload=@{user=$access.apicoreMaria.UserName;password=$access.apicoreMaria.GetNetworkCredential().Password} | ConvertTo-Json -Compress
$python=Join-Path $env:LOCALAPPDATA 'Moodsitto\produccion\python-tests\Scripts\python.exe'
$result=$payload | & $python (Join-Path $PSScriptRoot 'probar-reintegracion.py')
if($LASTEXITCODE -ne 0){throw 'No se acreditó la réplica del escritor promovido; revisa la topología.'}
if($ReportPath){[IO.File]::WriteAllText($ReportPath,($result -join "`n"),[Text.UTF8Encoding]::new($false))}
$result
