# Publicación temporal: SSH privado y operaciones limitadas a servicios propios de Moodsitto.
function Invoke-PublicationControl {
    param([ValidateSet('Status','StartTunnel','StopTunnel','SyncUrl','RestartApi','RestartWeb','RestartMailer')][string]$Action = 'Status')
    $source = Join-Path $script:Repo 'demo-vps\control-publicacion.py'
    $encoded = [Convert]::ToBase64String([IO.File]::ReadAllBytes($source))
    $command = "python3 -c `"import base64;exec(compile(base64.b64decode('$encoded'),'control-publicacion.py','exec'))`" $Action"
    $result = Invoke-SshCommand $script:Config.VpsSsh $command -TimeoutSeconds 75 -AllowFailure -DisplayCommand "python3 control-publicacion.py $Action"
    try { $report = $result.Output | ConvertFrom-Json } catch { throw 'No se pudo leer el VPS por SSH. Verifica Tailscale y el acceso SSH.' }
    if ($report.Snapshot) { return $report }
    throw $(if ($report.Error) { $report.Error } else { 'El VPS no devolvió un estado válido.' })
}

function Test-PublicationUrl {
    param([string]$Url)
    return $Url -ceq 'https://moodsito.lvltechmx.com' -or $Url -cmatch '^https://[a-z0-9-]+\.trycloudflare\.com$'
}
