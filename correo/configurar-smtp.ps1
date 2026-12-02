param(
    [Parameter(Mandatory=$true)][string]$Sender,
    [Parameter(Mandatory=$true)][string]$ResetUrl,
    [Parameter(Mandatory=$true)][string]$SmtpUser
)
# La contraseña se solicita oculta; no se recibe como argumento ni se guarda en el repositorio.
$ErrorActionPreference='Stop'
$secret=Read-Host 'Contraseña SMTP de SMTP2GO' -AsSecureString
$credential=[pscredential]::new($SmtpUser,$secret)
$payload=@{smtp_from=$Sender;reset_url=$ResetUrl;smtp_user=$SmtpUser;smtp_password=$credential.GetNetworkCredential().Password}
try {
    # El script remoto usa la cuenta dedicada; únicamente puede escribir su configuración privada.
    $result=@(($payload|ConvertTo-Json -Compress)|ssh -o BatchMode=yes root@100.94.145.63 'runuser -u moodsitto-mailer -- /opt/moodsitto-mailer/venv/bin/python /opt/moodsitto-mailer/activar.py' 2>&1)
    if($LASTEXITCODE -ne 0 -or ($result -join '').Trim() -ne 'SMTP_ACCEPTED'){
        throw 'No se activó SMTP: verifica la migración, la página HTTPS y el remitente. No se modificó la API.'
    }
    # La API se activa al final: así no acepta solicitudes con una cola sin salida SMTP.
    $envPath=Join-Path $env:USERPROFILE 'Desktop\Baits-demo\apicore\api\v1\php\.env'
    $content=[IO.File]::ReadAllText($envPath)
    if($content -notmatch '(?m)^PASSWORD_RESET_KEY=.+$'){throw 'Falta la clave privada compartida del correo en la API.'}
    $content=[regex]::Replace($content,'(?m)^PASSWORD_RESET_ENABLED=.*$','PASSWORD_RESET_ENABLED=true')
    $content=[regex]::Replace($content,'(?m)^PASSWORD_RESET_URL=.*$',('PASSWORD_RESET_URL='+$ResetUrl))
    # Escritura sobre el archivo existente conserva su ACL restringida.
    [IO.File]::WriteAllText($envPath,$content,[Text.UTF8Encoding]::new($false))
    Write-Output 'Activado: el proveedor aceptó el correo de prueba. Revisa su llegada al remitente y prueba recuperar una cuenta propia.'
} finally {
    $payload.smtp_password=$null
    $credential=$null
    $secret=$null
}
