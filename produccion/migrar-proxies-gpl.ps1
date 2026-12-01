param([string]$ReportPath)
# La clave entra por stdin; los informes solo contienen identidades y resultados.
$ErrorActionPreference='Stop'
$access=Import-Clixml -LiteralPath (Join-Path $env:LOCALAPPDATA 'Moodsitto\presentacion.credential.xml')
$request=@{user=$access.apicoreMaria.UserName;password=$access.apicoreMaria.GetNetworkCredential().Password} | ConvertTo-Json -Compress
$result=$request | python (Join-Path $PSScriptRoot 'migrar-proxies-gpl.py')
if($LASTEXITCODE -ne 0){throw 'La sustitución no terminó; el proxy en curso tiene reversión independiente.'}
if($ReportPath){[IO.File]::WriteAllText($ReportPath,($result -join "`n"),[Text.UTF8Encoding]::new($false))}
$result
