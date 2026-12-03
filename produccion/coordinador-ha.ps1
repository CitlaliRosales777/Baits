param([string]$ReportPath)
# Reutiliza únicamente el acceso protegido del laboratorio sintético.
$ErrorActionPreference='Stop'
$path=Join-Path $PSScriptRoot '..\laboratorio\distribuido\.privado\laboratorio.credential.xml'
$credential=Import-Clixml -LiteralPath $path
$result=(@{password=$credential.GetNetworkCredential().Password} | ConvertTo-Json -Compress) | python (Join-Path $PSScriptRoot 'coordinador-ha.py')
if($LASTEXITCODE -ne 0){throw 'El ensayo de coordinador alterno no terminó.'}
if($ReportPath){[IO.File]::WriteAllText($ReportPath,($result -join "`n"),[Text.UTF8Encoding]::new($false))}
$result
