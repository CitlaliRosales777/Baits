# Cada categoría ejecuta el laboratorio real y conserva el reporte JSON exportable.
function Invoke-DistributedLabTest {
    param([string]$Action)
    $runner = Join-Path $script:Repo 'laboratorio\distribuido\ejecutar.ps1'
    $shell = Join-Path $PSHOME 'powershell.exe'
    if (-not (Test-Path -LiteralPath $shell)) { $shell = (Get-Command powershell.exe -ErrorAction Stop).Source }
    Register-TestCommand $shell @('-NoProfile','-ExecutionPolicy','Bypass','-File',$runner,'-Action',$Action,'-Json')
    $info = [Diagnostics.ProcessStartInfo]::new()
    $info.FileName = $shell
    $info.Arguments = '-NoProfile -ExecutionPolicy Bypass -File "' + $runner + '" -Action ' + $Action + ' -Json'
    $info.UseShellExecute = $false
    $info.CreateNoWindow = $true
    $info.RedirectStandardOutput = $true
    $info.RedirectStandardError = $true
    $info.StandardOutputEncoding = [Text.Encoding]::UTF8
    $info.StandardErrorEncoding = [Text.Encoding]::UTF8
    $info.EnvironmentVariables['PYTHONIOENCODING'] = 'utf-8'
    $process = [Diagnostics.Process]::new()
    $process.StartInfo = $info
    try {
        [void]$process.Start()
        $output = $process.StandardOutput.ReadToEndAsync()
        $errors = $process.StandardError.ReadToEndAsync()
        $clock = [Diagnostics.Stopwatch]::StartNew()
        while (-not $process.WaitForExit(100)) {
            if ($script:LogBox) { [Windows.Forms.Application]::DoEvents() }
            if ($clock.Elapsed.TotalSeconds -gt 600) {
                $process.Kill()
                return New-Result BLOQUEADO 'El laboratorio superó el tiempo permitido. Revisa sus contenedores antes de repetir.'
            }
        }
        $text = $output.GetAwaiter().GetResult()
        if ($process.ExitCode -ne 0) {
            return New-Result BLOQUEADO 'No fue posible ejecutar el laboratorio aislado.' ($errors.GetAwaiter().GetResult())
        }
        $report = $text | ConvertFrom-Json
        if (-not $report.results -or -not $report.physicalHosts -or -not $report.endedAt) {
            throw 'El ejecutor no devolvió evidencias suficientes.'
        }
        $states = @($report.results | ForEach-Object { $_.status })
        $status = if (@($states | Where-Object { $_ -eq 'APROBADO' }).Count -eq $states.Count) { 'APROBADO' }
            elseif ($states -contains 'APROBADO') { 'PARCIAL' }
            elseif ($states -contains 'BLOQUEADO') { 'BLOQUEADO' } else { 'PENDIENTE' }
        $details = @("Equipos físicos: $($report.physicalHosts -join '; ')", "Transporte: $($report.transport)", "Última lectura UTC: $($report.endedAt)", "Evidencia JSON: $($report.evidence)")
        foreach ($result in $report.results) { $details += "`n$($result.status) · $($result.test) · $($result.milliseconds) ms`n$($result.details)" }
        New-Result $status "$Action · $($report.results.Count) comprobaciones sobre el laboratorio aislado." ($details -join "`r`n")
    } finally { $process.Dispose() }
}
