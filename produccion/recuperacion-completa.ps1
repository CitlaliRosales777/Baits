param([ValidateSet('Capture','Recover')][string]$Action='Recover',[string]$ReportPath)
# La copia completa incluye autenticación y configuración: siempre se guarda cifrada fuera de Git.
$ErrorActionPreference='Stop'
$folder=Join-Path $env:LOCALAPPDATA 'Moodsitto\continuidad'
$key=Import-Clixml -LiteralPath (Join-Path $folder 'cifrado.credential.xml')
$access=Import-Clixml -LiteralPath (Join-Path $env:LOCALAPPDATA 'Moodsitto\presentacion.credential.xml')
$payload=@{key=$key.GetNetworkCredential().Password;folder=$folder;action=$Action;app=@{user=$access.apicoreMaria.UserName;password=$access.apicoreMaria.GetNetworkCredential().Password};mongo=@{user=$access.panelMongo.UserName;password=$access.panelMongo.GetNetworkCredential().Password}} | ConvertTo-Json -Depth 4 -Compress
$result=$payload | python (Join-Path $PSScriptRoot 'recuperacion-completa.py')
if($LASTEXITCODE -ne 0){throw 'La recuperación completa no terminó. No se marca aprobada.'}
if($ReportPath){[IO.File]::WriteAllText($ReportPath,($result -join "`n"),[Text.UTF8Encoding]::new($false))}
$result
