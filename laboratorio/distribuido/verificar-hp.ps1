param([string]$OutputPath)
# Verificación final de solo lectura. No reinicia servicios ni ejecuta SQL de escritura.
$ErrorActionPreference = 'Stop'
$state = tailscale status --json | ConvertFrom-Json
$peer = $state.Peer.PSObject.Properties.Value | Where-Object { $_.TailscaleIPs -contains '100.112.196.81' } | Select-Object -First 1
$ssh = @(& ssh -o BatchMode=yes -o ConnectTimeout=8 fredy@100.112.196.81 'timeout 12 sh -c "hostname; systemctl is-active mariadb actions.runner.tec-2022-municipalos.ubuntu-hp-municipalos.service actions.runner.tec-2022-transportesjulian.ubuntu-hp-transportesjulian.service; free -m"')
$sshCode = $LASTEXITCODE
$credential = Import-Clixml -LiteralPath (Join-Path $env:LOCALAPPDATA 'Moodsitto\replica-monitor.credential.xml')
if ($credential -isnot [pscredential]) { throw 'Falta la credencial protegida de monitoreo.' }
$previous = $env:MYSQL_PWD
try {
    $env:MYSQL_PWD = $credential.GetNetworkCredential().Password
    $output = @(& docker run --rm --memory=128m --cpus=0.25 --env MYSQL_PWD mariadb:11.8 mariadb --connect-timeout=5 --batch -h 100.112.196.81 -u $credential.UserName -e 'SELECT @@hostname,@@server_id,VERSION(),@@read_only; SHOW ALL SLAVES STATUS\G' 2>&1)
    $sqlCode = $LASTEXITCODE
} finally { $env:MYSQL_PWD = $previous }
# Solo exporta campos de salud; no copia consultas, datos de aplicación ni mensajes SQL privados.
$replication = @{}
foreach ($line in $output) {
    if ([string]$line -match '^\s*(Master_Host|Slave_IO_Running|Slave_SQL_Running|Seconds_Behind_Master|Using_Gtid|Slave_SQL_Running_State):\s*(.*)$') {
        $replication[$matches[1]] = $matches[2]
    }
}
$healthy = $peer.Online -and $sshCode -eq 0 -and $ssh.Count -ge 4 -and
    $ssh[1] -eq 'active' -and $ssh[2] -eq 'active' -and $ssh[3] -eq 'active' -and
    $sqlCode -eq 0 -and $replication.Slave_IO_Running -eq 'Yes' -and
    $replication.Slave_SQL_Running -eq 'Yes' -and $replication.Seconds_Behind_Master -eq '0'
$report = [pscustomobject]@{
    ObservedAtUtc = [DateTimeOffset]::UtcNow.ToString('o')
    Status = $(if ($healthy) { 'APROBADO' } else { 'BLOQUEADO' })
    Target = '100.112.196.81'; Online = [bool]$peer.Online
    SshExitCode = $sshCode; Hostname = $ssh[0]
    MariaDB = $ssh[1]; RunnerMunicipalos = $ssh[2]; RunnerTransportesJulian = $ssh[3]
    Resources = @($ssh | Select-Object -Skip 4)
    SqlExitCode = $sqlCode; Replication = $replication
    ReadOnlyVerification = $true
}
$json = $report | ConvertTo-Json -Depth 5
if ($OutputPath) { [IO.File]::WriteAllText($OutputPath, $json, [Text.UTF8Encoding]::new($false)) }
$json
