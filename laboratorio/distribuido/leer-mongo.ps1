# Devuelve solo metadatos y cartas públicas del catálogo; credenciales únicamente en entorno.
function Read-DistributedMongoCatalog {
    $path = Join-Path $env:LOCALAPPDATA 'Moodsitto\presentacion.credential.xml'
    if (-not (Test-Path -LiteralPath $path)) { throw 'No está disponible la credencial protegida de MongoDB del panel.' }
    $access = Import-Clixml -LiteralPath $path
    $credential = $access.panelMongo
    if ($credential -isnot [pscredential]) { throw 'El acceso protegido de MongoDB no es válido.' }
    $client = (Get-Command mongosh -ErrorAction Stop).Source
    $oldUser = $env:MOODSITTO_MONGO_USER
    $oldPassword = $env:MOODSITTO_MONGO_PASSWORD
    $oldEncoding = [Console]::OutputEncoding
    try {
        $env:MOODSITTO_MONGO_USER = $credential.UserName
        $env:MOODSITTO_MONGO_PASSWORD = $credential.GetNetworkCredential().Password
        [Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
        $lines = & $client --quiet --nodb --file (Join-Path $PSScriptRoot 'consultar-catalogo.js')
        $code = $LASTEXITCODE
        $data = ($lines -join "`n") | ConvertFrom-Json
        if ($code -ne 0 -or -not $data.cartas) { throw "MongoDB no confirmó el catálogo (código $code)." }
        $data
    } finally {
        $env:MOODSITTO_MONGO_USER = $oldUser
        $env:MOODSITTO_MONGO_PASSWORD = $oldPassword
        [Console]::OutputEncoding = $oldEncoding
    }
}
