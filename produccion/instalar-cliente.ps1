param([Parameter(Mandatory)][string]$RepoPath)
# Instala solo la conexión HA de PHP; conserva una copia privada del archivo anterior.
$ErrorActionPreference='Stop'
$core=Join-Path $RepoPath 'apicore\api\v1\php\Core'
$database=Join-Path $core 'Database.php'
if(-not(Test-Path -LiteralPath $database)){throw 'La ruta no contiene APIcore PHP.'}
$private=Join-Path $env:LOCALAPPDATA ('Moodsitto\produccion\clientes\'+[Guid]::NewGuid().ToString('N'))
[void][IO.Directory]::CreateDirectory($private)
Copy-Item -LiteralPath $database -Destination (Join-Path $private 'Database.php')
Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'Database.php') -Destination $database
Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'PdoFailover.php') -Destination (Join-Path $core 'PdoFailover.php')
[IO.File]::WriteAllText((Join-Path $core 'database-endpoints.json'),'["100.94.145.63:4006","100.112.196.81:4006"]',[Text.UTF8Encoding]::new($false))
$pythonCore=Join-Path $RepoPath 'apicore\api\v1\py\core'
if(Test-Path -LiteralPath (Join-Path $pythonCore 'database.py')){
    Copy-Item -LiteralPath (Join-Path $pythonCore 'database.py') -Destination (Join-Path $private 'database.py')
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'database.py') -Destination (Join-Path $pythonCore 'database.py')
    [IO.File]::WriteAllText((Join-Path $pythonCore 'database-endpoints.json'),'["100.94.145.63:4006","100.112.196.81:4006"]',[Text.UTF8Encoding]::new($false))
}
Write-Output 'Clientes PHP/Python con dos proxies instalados. Archivos anteriores conservados fuera de Git.'
