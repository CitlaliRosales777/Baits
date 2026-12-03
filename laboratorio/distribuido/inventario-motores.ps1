param([string]$OutputPath)
# Solo lectura con la cuenta de aplicación protegida del panel. Nunca muestra credenciales.
$ErrorActionPreference = 'Stop'
$credentialsPath = Join-Path $env:LOCALAPPDATA 'Moodsitto\presentacion.credential.xml'
if (-not (Test-Path -LiteralPath $credentialsPath)) { throw 'No existe el acceso protegido del panel.' }
$credentials = Import-Clixml -LiteralPath $credentialsPath
$credential = $credentials.panelMaria
if ($credential -isnot [pscredential]) { throw 'La credencial de lectura MariaDB no está disponible.' }
$previous = $env:MYSQL_PWD
$results = @()
try {
    $env:MYSQL_PWD = $credential.GetNetworkCredential().Password
    foreach ($node in @(@{Name='Windows fijo';Host='100.89.172.17'}, @{Name='HP';Host='100.112.196.81'}, @{Name='VPS';Host='100.94.145.63'})) {
        $clock = [Diagnostics.Stopwatch]::StartNew()
        $query = "SELECT @@hostname,@@server_id,VERSION(),@@version_compile_os; SHOW ENGINES; SHOW PLUGINS; SHOW PLUGINS SONAME LIKE 'ha_spider%'; SHOW PLUGINS SONAME LIKE 'ha_federated%'; SHOW PLUGINS SONAME LIKE 'ha_connect%';"
        $output = & docker run --rm --memory=128m --cpus=0.25 --env MYSQL_PWD mariadb:11.8 mariadb --connect-timeout=5 --batch --skip-column-names -h $node.Host -u $credential.UserName -e $query 2>&1
        $code = $LASTEXITCODE
        $text = ($output | ForEach-Object { $_.ToString() }) -join "`n"
        $text = $text.Replace($env:MYSQL_PWD, '[OCULTO]')
        $results += [pscustomobject]@{Node=$node.Name;Host=$node.Host;ExitCode=$code;Milliseconds=$clock.ElapsedMilliseconds;Output=$text}
    }
} finally { $env:MYSQL_PWD = $previous }
$report = [pscustomobject]@{ObservedAt=[DateTimeOffset]::UtcNow.ToString('o');Source=$env:COMPUTERNAME;ReadOnly=$true;Nodes=$results}
$json = $report | ConvertTo-Json -Depth 5
if ($OutputPath) { [IO.File]::WriteAllText($OutputPath, $json, [Text.UTF8Encoding]::new($false)) }
$json
