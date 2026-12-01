param([ValidateSet('Capture','Recover')][string]$Action='Recover',[string]$ReportPath,[ValidatePattern('^sha256:[a-f0-9]{64}$')][string]$ProxyImageId)
# La copia completa incluye autenticación y configuración: siempre se guarda cifrada fuera de Git.
$ErrorActionPreference='Stop'
$folder=Join-Path $env:LOCALAPPDATA 'Moodsitto\continuidad'
$key=Import-Clixml -LiteralPath (Join-Path $folder 'cifrado.credential.xml')
$access=Import-Clixml -LiteralPath (Join-Path $env:LOCALAPPDATA 'Moodsitto\presentacion.credential.xml')
$request=@{key=$key.GetNetworkCredential().Password;folder=$folder;action=$Action;app=@{user=$access.apicoreMaria.UserName;password=$access.apicoreMaria.GetNetworkCredential().Password};mongo=@{user=$access.panelMongo.UserName;password=$access.panelMongo.GetNetworkCredential().Password}}
if($ProxyImageId){$request.images=@{proxy=$ProxyImageId}}
$payload=$request | ConvertTo-Json -Depth 5 -Compress
$result=$payload | python (Join-Path $PSScriptRoot 'recuperacion-completa.py')
if($LASTEXITCODE -ne 0){throw 'La recuperación completa no terminó. No se marca aprobada.'}
if($ReportPath){[IO.File]::WriteAllText($ReportPath,($result -join "`n"),[Text.UTF8Encoding]::new($false))}
$result
