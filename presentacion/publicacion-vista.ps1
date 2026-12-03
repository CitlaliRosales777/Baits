# La publicación tiene su propio estado, con hora y nodo, sin reutilizar resultados antiguos como actuales.
$publicationUi = New-OperationPage $publicationPage 'Publicación de Moodsitto' 'Controla el acceso HTTPS y los servicios propios del VPS.' 352 'Estado observado y operaciones'
$publicationStatus = [Windows.Forms.Label]::new()
$publicationStatus.Location = [Drawing.Point]::new(20, 83)
$publicationStatus.Size = [Drawing.Size]::new(940, 27)
$publicationStatus.Font = [Drawing.Font]::new('Segoe UI Semibold', 11)
$publicationStatus.Text = 'Sin consultar · pulsa Ver estado'
$publicationUi.Card.Controls.Add($publicationStatus)
$publicationServices = [Windows.Forms.Label]::new()
$publicationServices.Location = [Drawing.Point]::new(20, 114)
$publicationServices.Size = [Drawing.Size]::new(970, 25)
$publicationServices.Text = 'VPS · túnel, web, API y correo pendientes de consultar'
$publicationUi.Card.Controls.Add($publicationServices)
$publicationUrl = Add-Field $publicationUi.Card 'Enlace público vigente' 20 148 925 ''
$publicationUrl.ReadOnly = $true
$publicationUrl.AccessibleName = 'Enlace público vigente de Moodsitto'
$publicationButtons = New-OperationButtons $publicationUi.Card 208
$publicationRefresh = New-PanelButton $publicationButtons 'Ver estado' 112 $blue
$publicationStart = New-PanelButton $publicationButtons 'Activar túnel' 137 $blue
$publicationStop = New-PanelButton $publicationButtons 'Desactivar túnel' 150 $slate
$publicationOpen = New-PanelButton $publicationButtons 'Abrir web' 112 $slate
$publicationCopy = New-PanelButton $publicationButtons 'Copiar enlace' 130 $slate
$publicationSync = New-PanelButton $publicationButtons 'Sincronizar enlace' 165 $slate
$publicationMaintenance = New-OperationButtons $publicationUi.Card 260
$publicationApi = New-PanelButton $publicationMaintenance 'Reiniciar API' 142 $slate
$publicationWeb = New-PanelButton $publicationMaintenance 'Reiniciar web' 142 $slate
$publicationMail = New-PanelButton $publicationMaintenance 'Reiniciar correo' 155 $slate
$publicationManual = New-PanelButton $publicationMaintenance 'Manual PDF' 135 $slate
$publicationManual.Add_Click({
    $manual = Join-Path $script:Repo 'docs\tecnica\Moodsitto_documentacion_tecnica.pdf'
    if (Test-Path -LiteralPath $manual -PathType Leaf) { Start-Process -FilePath $manual }
    else { [Windows.Forms.MessageBox]::Show('No se encontró el PDF en docs\tecnica. Actualiza la copia del panel.', 'Manual de Moodsitto', 'OK', 'Information') | Out-Null }
})
$publicationNote = [Windows.Forms.Label]::new()
$publicationNote.Location = [Drawing.Point]::new(20, 316)
$publicationNote.Size = [Drawing.Size]::new(975, 25)
$publicationNote.Text = 'Al reactivar el túnel puede cambiar la URL. Los nuevos correos usarán el enlace sincronizado.'
$publicationNote.ForeColor = $slate
$publicationUi.Card.Controls.Add($publicationNote)
$script:PublicationSnapshot = $null
$script:PublicationButtons = @($publicationRefresh,$publicationStart,$publicationStop,$publicationOpen,$publicationCopy,$publicationSync,$publicationApi,$publicationWeb,$publicationMail)

function Get-PublicationEnabled {
    if (-not $script:PublicationSnapshot) { return $false }
    if ($script:PublicationSnapshot.Mode -eq 'domain') { return [bool]$script:PublicationSnapshot.PublicEnabled }
    return $script:PublicationSnapshot.Services.tunnel.ActiveState -eq 'active'
}

function Update-PublicationButtons {
    param([bool]$Busy = $false)
    foreach ($button in $script:PublicationButtons) { $button.Enabled = -not $Busy }
    $active = Get-PublicationEnabled
    $link = $active -and (Test-PublicationUrl $script:PublicationSnapshot.Url)
    $publicationStop.Enabled = -not $Busy -and $active
    $publicationStart.Enabled = -not $Busy -and -not $active
    $publicationOpen.Enabled = -not $Busy -and $link
    $publicationCopy.Enabled = -not $Busy -and $link
}

function Show-PublicationReport {
    param($Report)
    $script:PublicationSnapshot = $Report.Snapshot
    $state = $Report.Snapshot
    $when = ([DateTimeOffset]::Parse($state.ObservedAtUtc)).ToLocalTime().ToString('dd/MM/yyyy HH:mm:ss')
    $active = Get-PublicationEnabled
    $domain = $state.Mode -eq 'domain'
    $publicationStart.Text = if ($domain) { 'Activar publicación' } else { 'Activar túnel' }
    $publicationStop.Text = if ($domain) { 'Pausar publicación' } else { 'Desactivar túnel' }
    $publicationNote.Text = if ($domain) { 'Dominio fijo con HTTPS directo al VPS. Pausar cierra el acceso público; los motores siguen encendidos.' }
        else { 'Al reactivar el túnel puede cambiar la URL. Los nuevos correos usarán el enlace sincronizado.' }
    $label = if ($state.Ready) { 'Publicación disponible · API comprobada' }
        elseif ($domain -and -not $active) { 'Publicación pausada · sin acceso público' }
        elseif ($domain) { 'Dominio activo · la API pública no responde correctamente' }
        elseif ($state.Services.tunnel.ActiveState -eq 'failed') { 'Túnel en fallo · consulta el servicio' }
        elseif (-not $active) { 'Túnel desactivado · sin acceso público' }
        elseif (-not $state.Url) { 'Túnel activo · esperando enlace sincronizado' }
        else { 'Túnel activo · la API pública no responde correctamente' }
    $publicationStatus.Text = "$label · $when"
    $publicationStatus.ForeColor = if ($state.Ready) { $green } elseif (-not $active) { $slate } else { $red }
    $access = if ($domain) { 'Dominio fijo' } else { "Túnel: $($state.Services.tunnel.ActiveState)" }
    $publicationServices.Text = "$($state.Node) | $access | Web: $($state.Services.web.ActiveState) | API: $($state.Services.api.ActiveState) | Correo: $($state.Services.mailer.ActiveState)"
    $publicationUrl.Text = if ($active -and (Test-PublicationUrl $state.Url)) { $state.Url } else { '' }
    Write-Log ($Report | ConvertTo-Json -Depth 7) 'ESTADO'
    if (-not $Report.Succeeded) { throw 'La operación no alcanzó el estado esperado; consulta el resultado observado.' }
}

function Run-PublicationAction {
    param([string]$RequestedAction)
    if ($script:Running) { return }
    Update-PublicationButtons $true
    $publicationStatus.Text = 'Consultando VPS…'
    try {
        Invoke-PanelOperation "Publicación · $RequestedAction" $publicationUi.Output {
            try { Show-PublicationReport (Invoke-PublicationControl $RequestedAction) }
            catch {
                $script:PublicationSnapshot = $null
                $publicationUrl.Clear()
                $publicationStatus.Text = 'No se pudo confirmar el estado · consulta la actividad'
                $publicationStatus.ForeColor = $red
                throw
            }
        }
    } finally { Update-PublicationButtons }
}

foreach ($pair in @(
    @($publicationRefresh,'Status'), @($publicationStart,'StartTunnel'), @($publicationStop,'StopTunnel'),
    @($publicationSync,'SyncUrl'), @($publicationApi,'RestartApi'), @($publicationWeb,'RestartWeb'), @($publicationMail,'RestartMailer')
)) {
    $pair[0].Tag = $pair[1]
    $pair[0].Add_Click({ param($sender,$eventArgs) Run-PublicationAction $sender.Tag })
}
$publicationOpen.Add_Click({
    if ($script:PublicationSnapshot -and (Test-PublicationUrl $publicationUrl.Text)) { Start-Process $publicationUrl.Text }
})
$publicationCopy.Add_Click({
    if ($script:PublicationSnapshot -and (Test-PublicationUrl $publicationUrl.Text)) { [Windows.Forms.Clipboard]::SetText($publicationUrl.Text) }
})
Update-PublicationButtons
