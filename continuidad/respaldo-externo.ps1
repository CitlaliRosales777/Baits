param([string]$ReportPath, [switch]$VerifyExisting, [switch]$RecoverKeyFromHp)
# Conserva la clave y las copias fuera del repositorio, bajo el usuario de Windows.
$ErrorActionPreference = 'Stop'
$folder = Join-Path $env:LOCALAPPDATA 'Moodsitto\continuidad'
[void][IO.Directory]::CreateDirectory($folder)
$keyPath = Join-Path $folder 'cifrado.credential.xml'
if (-not (Test-Path -LiteralPath $keyPath)) {
    if ($VerifyExisting -and -not $RecoverKeyFromHp) { throw 'Falta la clave DPAPI. Usa -RecoverKeyFromHp para recuperar la custodia mediante SSH.' }
    if ($RecoverKeyFromHp) {
        # El secreto se captura en memoria; nunca se imprime ni se pone en argv.
        $encoded = & ssh -o BatchMode=yes -o ConnectTimeout=8 fredy@100.112.196.81 'base64 -w0 ~/.local/share/moodsitto-continuidad/aes256-laptop.key'
        if ($LASTEXITCODE -ne 0) { throw 'No se pudo recuperar la clave custodiada en el HP.' }
        $bytes = [Convert]::FromBase64String(($encoded -join ''))
        if ($bytes.Length -ne 32) { throw 'La clave de recuperación no tiene el tamaño esperado.' }
        $encoded = $null
    } else {
        $bytes = New-Object byte[] 32
        $rng = [Security.Cryptography.RandomNumberGenerator]::Create()
        try { $rng.GetBytes($bytes) } finally { $rng.Dispose() }
    }
    $secret = ConvertTo-SecureString ([Convert]::ToBase64String($bytes)) -AsPlainText -Force
    [pscredential]::new('moodsitto-backup-aes256', $secret) | Export-Clixml -LiteralPath $keyPath
    [Array]::Clear($bytes, 0, $bytes.Length)
}
$credential = Import-Clixml -LiteralPath $keyPath
$payload = @{ key=$credential.GetNetworkCredential().Password; folder=$folder; existing=[bool]$VerifyExisting } | ConvertTo-Json -Compress
$prior = $OutputEncoding
try {
    $OutputEncoding = [Text.UTF8Encoding]::new($false)
    $lines = $payload | python (Join-Path $PSScriptRoot 'respaldo-externo.py')
    $code = $LASTEXITCODE
} finally { $OutputEncoding = $prior; $payload = $null }
$json = $lines -join "`n"
$report = $json | ConvertFrom-Json
if (-not $ReportPath) { $ReportPath = Join-Path $folder 'ultimo-resultado.json' }
[IO.File]::WriteAllText($ReportPath, $json, [Text.UTF8Encoding]::new($false))
if ($code -ne 0) { throw 'La copia externa no completó sus verificaciones. Consulta el informe sin secretos.' }
$report
