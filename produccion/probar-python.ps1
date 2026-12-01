param([string]$ReportPath)
$ErrorActionPreference='Stop'
$access=Import-Clixml -LiteralPath (Join-Path $env:LOCALAPPDATA 'Moodsitto\presentacion.credential.xml')
$python=Join-Path $env:LOCALAPPDATA 'Moodsitto\produccion\python-tests\Scripts\python.exe'
if(-not(Test-Path -LiteralPath $python)){throw 'Prepara el entorno Python de pruebas con mysql-connector-python de APIcore.'}
$request=@{user=$access.apicoreMaria.UserName;password=$access.apicoreMaria.GetNetworkCredential().Password} | ConvertTo-Json -Compress
$result=$request | & $python (Join-Path $PSScriptRoot 'probar-python.py')
if($LASTEXITCODE -ne 0){throw 'El cliente Python no completó el ensayo HA.'}
if($ReportPath){[IO.File]::WriteAllText($ReportPath,($result -join "`n"),[Text.UTF8Encoding]::new($false))}
$result
