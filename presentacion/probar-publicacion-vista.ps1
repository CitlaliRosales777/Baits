# Comprueba botones con respuestas simuladas; solo la lectura final usa SSH real.
$form.Add_Shown({
    try {
        $navigation.SelectedTab = $publicationPage
        if ($publicationOpen.Enabled -or $publicationCopy.Enabled -or $navigation.TabPages.Count -ne 5) { throw 'Estado inicial incorrecto.' }
        $script:PublicationFixture = [pscustomobject]@{
            Action='Status'; Succeeded=$true; Snapshot=[pscustomobject]@{
                ObservedAtUtc=[DateTimeOffset]::UtcNow.ToString('o'); Node='VPS · simulación de controles'
                Url='https://prueba-panel.trycloudflare.com'; Ready=$true; LocalApiHealthy=$true; PublicApiHealthy=$true
                Services=[pscustomobject]@{
                    tunnel=[pscustomobject]@{ActiveState='active'}; web=[pscustomobject]@{ActiveState='active'}
                    api=[pscustomobject]@{ActiveState='active'}; mailer=[pscustomobject]@{ActiveState='active'}
                }
            }
        }
        $script:PublicationOriginalControl = ${function:Invoke-PublicationControl}
        function script:Invoke-PublicationControl {
            param($Action)
            if ($Action -eq 'StopTunnel') {
                $script:PublicationFixture.Snapshot.Services.tunnel.ActiveState='inactive'
                $script:PublicationFixture.Snapshot.Url=$null
                $script:PublicationFixture.Snapshot.Ready=$false
                if ($script:PublicationFixture.Snapshot.Mode -eq 'domain') { $script:PublicationFixture.Snapshot.PublicEnabled=$false }
            } elseif ($Action -eq 'StartTunnel') {
                $script:PublicationFixture.Snapshot.Services.tunnel.ActiveState='active'
                $script:PublicationFixture.Snapshot.Url='https://prueba-panel.trycloudflare.com'
                $script:PublicationFixture.Snapshot.Ready=$true
                if ($script:PublicationFixture.Snapshot.Mode -eq 'domain') {
                    $script:PublicationFixture.Snapshot.PublicEnabled=$true
                    $script:PublicationFixture.Snapshot.Url='https://moodsito.lvltechmx.com'
                }
            }
            $script:PublicationFixture
        }
        $publicationRefresh.PerformClick()
        if (-not $publicationOpen.Enabled -or $publicationStart.Enabled -or -not $publicationStop.Enabled) { throw 'Controles de túnel activo incorrectos.' }
        $publicationStop.PerformClick()
        if ($publicationOpen.Enabled -or $publicationCopy.Enabled -or $publicationUrl.Text -or -not $publicationStart.Enabled) { throw 'El túnel detenido conserva un enlace antiguo.' }
        $publicationStart.PerformClick()
        if (-not $publicationOpen.Enabled) { throw 'No se restauró el enlace activo.' }
        $script:PublicationFixture.Snapshot | Add-Member Mode 'domain'
        $script:PublicationFixture.Snapshot | Add-Member PublicEnabled $true
        $script:PublicationFixture.Snapshot.Url='https://moodsito.lvltechmx.com'
        $script:PublicationFixture.Snapshot.Services.tunnel.ActiveState='inactive'
        $publicationRefresh.PerformClick()
        if (-not $publicationOpen.Enabled -or $publicationStop.Text -ne 'Pausar publicación') { throw 'El dominio depende indebidamente del túnel.' }
        $publicationStop.PerformClick()
        if ($publicationOpen.Enabled -or -not $publicationStart.Enabled) { throw 'El dominio pausado conserva acceso.' }
        $publicationStart.PerformClick()
        if ($publicationUrl.Text -ne 'https://moodsito.lvltechmx.com') { throw 'No volvió al dominio fijo.' }
        function script:Invoke-PublicationControl { param($Action) throw 'Fallo SSH simulado' }
        $publicationRefresh.PerformClick()
        if ($publicationCopy.Enabled -or $publicationStatus.Text -notlike 'No se pudo confirmar*') { throw 'El error conserva un estado antiguo.' }
        ${function:Invoke-PublicationControl}=$script:PublicationOriginalControl
        $publicationRefresh.PerformClick()
        if (-not $script:PublicationSnapshot) { throw 'No se pudo leer el estado real del VPS.' }
        # La captura representa la lectura real final, sin detener el túnel durante la prueba.
        $form.Refresh()
        $bitmap = [Drawing.Bitmap]::new($form.Width,$form.Height)
        try {
            $form.DrawToBitmap($bitmap,[Drawing.Rectangle]::new(0,0,$form.Width,$form.Height))
            $folder=Join-Path $env:LOCALAPPDATA 'Moodsitto'
            [void][IO.Directory]::CreateDirectory($folder)
            $bitmap.Save((Join-Path $folder 'publicacion-panel.png'),[Drawing.Imaging.ImageFormat]::Png)
        } finally { $bitmap.Dispose() }
        Write-Output '[OK] Publicación: activar/desactivar simulados, enlaces, error SSH y lectura real del VPS.'
    } catch {
        $script:PublicationSmokeFailed=$true
        Write-Output ('[ERROR] '+$_.Exception.Message)
    } finally { $form.Close() }
})
$form.Add_FormClosed({ if ($script:PublicationSmokeFailed) { $global:LASTEXITCODE=1 } })
