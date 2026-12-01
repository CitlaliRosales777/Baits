param(
    [ValidateSet('Preparar','Inventario','Spider','FederatedX','Fragmentacion','Particionamiento','Consultas','Comparacion','Transacciones','Recuperacion','Adicionales','Todo')]
    [string]$Action = 'Inventario',
    [switch]$Json
)
# La contraseña del laboratorio se protege con DPAPI y solo viaja por stdin al ejecutor.
$ErrorActionPreference = 'Stop'
$private = Join-Path $PSScriptRoot '.privado'
$credentialPath = Join-Path $private 'laboratorio.credential.xml'
if (-not (Test-Path -LiteralPath $credentialPath)) {
    if ($Action -ne 'Preparar') { throw '[BLOQUEADO] Prepara primero el laboratorio distribuido aislado.' }
    [void][IO.Directory]::CreateDirectory($private)
    $bytes = New-Object byte[] 32
    $rng = [Security.Cryptography.RandomNumberGenerator]::Create()
    try { $rng.GetBytes($bytes) } finally { $rng.Dispose() }
    $password = [BitConverter]::ToString($bytes).Replace('-', '').ToLowerInvariant()
    $secret = ConvertTo-SecureString $password -AsPlainText -Force
    [pscredential]::new('root', $secret) | Export-Clixml -LiteralPath $credentialPath
    [Array]::Clear($bytes, 0, $bytes.Length)
    $password = $null
}
$credential = Import-Clixml -LiteralPath $credentialPath
if ($credential -isnot [pscredential]) { throw 'La credencial de laboratorio no es válida.' }
$python = (Get-Command python -ErrorAction Stop).Source
$payload = @{ password=$credential.GetNetworkCredential().Password; action=$Action } | ConvertTo-Json -Compress
# No se construyen comandos con la contraseña ni se imprime el payload.
$oldPythonEncoding = $env:PYTHONIOENCODING
try {
    $env:PYTHONIOENCODING = 'utf-8'
    $payload | & $python (Join-Path $PSScriptRoot 'runner.py')
} finally { $env:PYTHONIOENCODING = $oldPythonEncoding }
if ($LASTEXITCODE -ne 0) { throw 'El ejecutor no pudo producir un reporte válido.' }
$payload = $null
