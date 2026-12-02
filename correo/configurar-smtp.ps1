param(
    [Parameter(Mandatory=$true)][string]$Sender,
    [string]$ResetUrl='',
    [Parameter(Mandatory=$true)][string]$SmtpUser,
    [ValidateSet('SMTP2GO','Google')][string]$Provider='SMTP2GO',
    [switch]$TestOnly,
    [string]$ReportPath=''
)
# La contraseña se solicita oculta; no se recibe como argumento ni se guarda en el repositorio.
$ErrorActionPreference='Stop'
function Write-ConnectionState([string]$State){
    if($ReportPath){
        $parent=Split-Path -Parent $ReportPath
        [void][IO.Directory]::CreateDirectory($parent)
        $value=@{State=$State;ObservedAtUtc=[DateTimeOffset]::UtcNow.ToString('o')}|ConvertTo-Json -Compress
        [IO.File]::WriteAllText($ReportPath,$value,[Text.UTF8Encoding]::new($false))
    }
}
if(-not $TestOnly -and [string]::IsNullOrWhiteSpace($ResetUrl)){
    throw 'Indica la URL pública HTTPS en ResetUrl, o usa TestOnly para comprobar únicamente SMTP.'
}
$Host.UI.RawUI.WindowTitle='Moodsitto - conexión SMTP privada'
Write-ConnectionState 'WAITING_FOR_SECRET'
$prompt=if($Provider -eq 'Google'){'Contraseña de aplicación de Google (16 caracteres)'}else{'Contraseña SMTP de SMTP2GO'}
$secret=Read-Host $prompt -AsSecureString
$credential=[pscredential]::new($SmtpUser,$secret)
$payload=@{smtp_from=$Sender;reset_url=$ResetUrl;smtp_user=$SmtpUser;smtp_password=$credential.GetNetworkCredential().Password;provider=$Provider.ToLowerInvariant();test_only=[bool]$TestOnly}
try {
    Write-ConnectionState 'CHECKING_SMTP'
    # El script remoto usa la cuenta dedicada; únicamente puede escribir su configuración privada.
    $result=@(($payload|ConvertTo-Json -Compress)|ssh -o BatchMode=yes root@100.94.145.63 'runuser -u moodsitto-mailer -- /opt/moodsitto-mailer/venv/bin/python /opt/moodsitto-mailer/activar.py' 2>&1)
    $expected=if($TestOnly){'SMTP_TEST_ACCEPTED'}else{'SMTP_ACCEPTED'}
    if($LASTEXITCODE -ne 0 -or ($result -join '').Trim() -ne $expected){
        throw 'No se activó SMTP: verifica la migración, la página HTTPS y el remitente. No se modificó la API.'
    }
    if($TestOnly){
        Write-ConnectionState 'SMTP_TEST_ACCEPTED'
        Write-Output 'El proveedor aceptó el correo de prueba y se guardó SMTP en el VPS. Revisa tu bandeja. Este comando no activa la recuperación.'
        return
    }
    # La API se activa al final: así no acepta solicitudes con una cola sin salida SMTP.
    $envPath=Join-Path $env:USERPROFILE 'Desktop\Baits-demo\apicore\api\v1\php\.env'
    $content=[IO.File]::ReadAllText($envPath)
    if($content -notmatch '(?m)^PASSWORD_RESET_KEY=.+$'){throw 'Falta la clave privada compartida del correo en la API.'}
    $content=[regex]::Replace($content,'(?m)^PASSWORD_RESET_ENABLED=.*$','PASSWORD_RESET_ENABLED=true')
    $content=[regex]::Replace($content,'(?m)^PASSWORD_RESET_URL=.*$',('PASSWORD_RESET_URL='+$ResetUrl))
    # Escritura sobre el archivo existente conserva su ACL restringida.
    [IO.File]::WriteAllText($envPath,$content,[Text.UTF8Encoding]::new($false))
    Write-ConnectionState 'RECOVERY_ENABLED'
    Write-Output 'Activado: el proveedor aceptó el correo de prueba. Revisa su llegada al remitente y prueba recuperar una cuenta propia.'
} catch {
    Write-ConnectionState 'FAILED'
    throw
} finally {
    $payload.smtp_password=$null
    $credential=$null
    $secret=$null
}
