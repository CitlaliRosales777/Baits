param([string]$ReportPath)
# Reconstruye una VM nueva, verifica los servicios y elimina solo los recursos del ensayo.
$ErrorActionPreference='Stop'
$folder=Join-Path $env:LOCALAPPDATA 'Moodsitto\continuidad'
$key=Import-Clixml -LiteralPath (Join-Path $folder 'cifrado.credential.xml')
$access=Import-Clixml -LiteralPath (Join-Path $env:LOCALAPPDATA 'Moodsitto\presentacion.credential.xml')
$payload=@{folder=$folder;key=$key.GetNetworkCredential().Password;app=@{user=$access.apicoreMaria.UserName;password=$access.apicoreMaria.GetNetworkCredential().Password};mongo=@{user=$access.panelMongo.UserName;password=$access.panelMongo.GetNetworkCredential().Password}} | ConvertTo-Json -Depth 4 -Compress
$python=Join-Path $env:LOCALAPPDATA 'Moodsitto\produccion\python-tests\Scripts\python.exe'
if(-not(Test-Path -LiteralPath $python)){throw 'Instala produccion/requirements.txt en el entorno privado de producción.'}
$result=$payload | & $python (Join-Path $PSScriptRoot 'vm-dr.py')
if($LASTEXITCODE -ne 0){throw 'El ensayo de SO nuevo no terminó; no se acredita como aprobado.'}
if($ReportPath){[IO.File]::WriteAllText($ReportPath,($result -join "`n"),[Text.UTF8Encoding]::new($false))}
$result
