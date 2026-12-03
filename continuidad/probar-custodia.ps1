param([string]$ReportPath)
# Comprueba la recuperación de la clave sin mover ni reemplazar la credencial original.
$ErrorActionPreference = 'Stop'
$folder = Join-Path $env:LOCALAPPDATA 'Moodsitto\continuidad'
$original = Import-Clixml -LiteralPath (Join-Path $folder 'cifrado.credential.xml')
$encoded = & ssh -o BatchMode=yes -o ConnectTimeout=8 fredy@100.112.196.81 'base64 -w0 ~/.local/share/moodsitto-continuidad/aes256-laptop.key'
if ($LASTEXITCODE -ne 0) { throw 'No se pudo leer la custodia mediante SSH.' }
$secret = $encoded -join ''
if ($secret -cne $original.GetNetworkCredential().Password) { throw 'La clave custodiada no coincide.' }
$temp = Join-Path $folder ('custodia-' + [Guid]::NewGuid().ToString('N') + '.credential.xml')
try {
    [pscredential]::new('prueba-custodia', (ConvertTo-SecureString $secret -AsPlainText -Force)) | Export-Clixml -LiteralPath $temp
    $recovered = Import-Clixml -LiteralPath $temp
    if ($recovered.GetNetworkCredential().Password -cne $secret) { throw 'DPAPI no confirmó la clave recuperada.' }
} finally {
    if (Test-Path -LiteralPath $temp) { Remove-Item -LiteralPath $temp }
    $secret=$null; $encoded=$null
}
$json = [ordered]@{ ObservedAtUtc=[DateTimeOffset]::UtcNow.ToString('o'); Status='APROBADO'; KeyRecoveredOverSsh=$true; DpapiRoundtrip=$true; MatchesOriginal=$true; SecretExportedInReport=$false } | ConvertTo-Json
if ($ReportPath) { [IO.File]::WriteAllText($ReportPath, $json, [Text.UTF8Encoding]::new($false)) }
$json
