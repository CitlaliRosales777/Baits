param([string]$ReportPath)
# La autorización abarca el ensayo; credenciales privadas exclusivamente por stdin.
$ErrorActionPreference='Stop'
$access=Import-Clixml -LiteralPath (Join-Path $env:LOCALAPPDATA 'Moodsitto\presentacion.credential.xml')
$payload=@{folder=(Join-Path $env:LOCALAPPDATA 'Moodsitto\continuidad');app=@{user=$access.apicoreMaria.UserName;password=$access.apicoreMaria.GetNetworkCredential().Password};mongo=@{user=$access.panelMongo.UserName;password=$access.panelMongo.GetNetworkCredential().Password}} | ConvertTo-Json -Depth 4 -Compress
$result=$payload | python (Join-Path $PSScriptRoot 'probar-perdida-vps.py')
if($LASTEXITCODE -ne 0){throw 'El ensayo conjunto no terminó; comprueba reintegración antes de repetir.'}
if($ReportPath){[IO.File]::WriteAllText($ReportPath,($result -join "`n"),[Text.UTF8Encoding]::new($false))}
$result
