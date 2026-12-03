# Ejecuta las mismas pruebas de producción desde la interfaz sin bloquear sus eventos.
function Invoke-ProductionTest {
    param([ValidateSet('Estado','Proxies','Capture','Recover','Coordinador')][string]$Action)
    $scripts=@{Estado='estado-ha.ps1';Proxies='probar-proxies.ps1';Capture='recuperacion-completa.ps1';Recover='recuperacion-completa.ps1';Coordinador='coordinador-ha.ps1'}
    $runner=Join-Path $script:Repo ('produccion\'+$scripts[$Action])
    $shell=Join-Path $PSHOME 'powershell.exe'
    $arguments='-NoProfile -ExecutionPolicy Bypass -File "'+$runner+'"'
    if($Action -in 'Capture','Recover'){$arguments+=' -Action '+$Action}
    Register-TestCommand $shell @('-NoProfile','-File',$runner,'# Credenciales por DPAPI; nunca se imprimen.')
    $info=[Diagnostics.ProcessStartInfo]::new()
    $info.FileName=$shell;$info.Arguments=$arguments;$info.UseShellExecute=$false;$info.CreateNoWindow=$true
    $info.RedirectStandardOutput=$true;$info.RedirectStandardError=$true
    $info.StandardOutputEncoding=[Text.Encoding]::UTF8;$info.StandardErrorEncoding=[Text.Encoding]::UTF8
    $process=[Diagnostics.Process]::Start($info)
    try {
        $output=$process.StandardOutput.ReadToEndAsync();$errors=$process.StandardError.ReadToEndAsync()
        $clock=[Diagnostics.Stopwatch]::StartNew()
        while(-not $process.WaitForExit(150)) {
            if($script:LogBox){[Windows.Forms.Application]::DoEvents()}
            if($clock.Elapsed.TotalSeconds -gt 900){throw 'La prueba superó 15 minutos; revisa los recursos propios del ensayo antes de repetir.'}
        }
        if($process.ExitCode -ne 0){return New-Result BLOQUEADO 'La prueba real no terminó; no se acredita su resultado.' ($errors.GetAwaiter().GetResult())}
        $json=$output.GetAwaiter().GetResult()
        $report=$json | ConvertFrom-Json
        $status=if($report.Status){$report.Status}elseif(@($report.Results | Where-Object Status -ne 'APROBADO').Count){'PARCIAL'}else{'APROBADO'}
        New-Result $status "$Action · verificación real de infraestructura y recuperación." $json
    } finally {$process.Dispose()}
}
