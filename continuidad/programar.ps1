# Programa una copia diaria bajo el mismo usuario que protege la clave DPAPI.
$ErrorActionPreference = 'Stop'
$runner = Join-Path $PSScriptRoot 'respaldo-externo.ps1'
$shell = Join-Path $PSHOME 'powershell.exe'
$action = New-ScheduledTaskAction -Execute $shell -Argument ('-NoProfile -NonInteractive -ExecutionPolicy Bypass -File "' + $runner + '"')
$trigger = New-ScheduledTaskTrigger -Daily -At '09:00'
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 20)
$principal = New-ScheduledTaskPrincipal -UserId ([Security.Principal.WindowsIdentity]::GetCurrent().Name) -LogonType Interactive -RunLevel Limited
Register-ScheduledTask -TaskName 'Moodsitto-CopiaExternaCifrada' -Action $action -Trigger $trigger -Settings $settings -Principal $principal -Description 'Copia SQL/MongoDB cifrada en laptop y restauración temporal verificable.' -Force | Select-Object TaskName,State
