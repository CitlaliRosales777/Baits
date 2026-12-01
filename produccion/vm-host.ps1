param([ValidateSet('Create','Attach','Start','State','Remove')][string]$Action,[ValidatePattern('^[0-9a-f]{32}$')][string]$RunId)
# Este controlador actúa solo sobre la VM identificada por nombre, GUID y marcador propios.
$ErrorActionPreference='Stop'
$name='Moodsitto-DR-OS'
$switchName='MoodsittoDRPrivate'
$root=[IO.Path]::GetFullPath('C:\ProgramData\MoodsittoDR\os-test')
$marker=Join-Path $root 'ownership.json'
$tag='moodsitto.dr.os.v1'
function Assert-OwnedPath([string]$Path){
    $full=[IO.Path]::GetFullPath($Path)
    if(-not $full.StartsWith($root+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'Ruta fuera del ensayo de VM.'}
    return $full
}
function Get-OwnedVm {
    if(-not(Test-Path -LiteralPath $marker)){throw 'Falta el marcador de propiedad de la VM.'}
    $script:owned=Get-Content -LiteralPath $marker -Raw | ConvertFrom-Json
    if($script:owned.Tag -ne $tag -or $script:owned.Root -ne $root){throw 'El marcador no identifica el directorio del ensayo.'}
    if($script:owned.RunId -ne $RunId){throw 'El marcador pertenece a otra ejecución.'}
    $vm=Get-VM -Name $name -ErrorAction SilentlyContinue
    if($vm -and ($vm.Notes -ne $tag -or [string]$vm.Id -ne $script:owned.VmId)){throw 'La VM no pertenece al ensayo.'}
    return $vm
}
if($Action -eq 'Create'){
    $identity=[Security.Principal.WindowsIdentity]::GetCurrent()
    if(-not([Security.Principal.WindowsPrincipal]::new($identity).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator))){throw 'Se requiere el acceso administrativo ya autorizado.'}
    $os=Get-CimInstance Win32_OperatingSystem
    if($os.FreePhysicalMemory -lt 7GB/1KB){throw 'Se preserva el margen del host: se requieren 7 GiB libres antes de crear la VM.'}
    if((Get-VM -Name $name -ErrorAction SilentlyContinue) -or (Get-VMSwitch -Name $switchName -ErrorAction SilentlyContinue)){throw 'Ya existen recursos con el nombre del ensayo; no se sobrescriben.'}
    if(Get-NetRoute -AddressFamily IPv4 | Where-Object {$_.DestinationPrefix -like '192.168.253.*'}){throw 'La subred del ensayo ya está en uso.'}
    if(Test-Path -LiteralPath $root){
        if(-not(Test-Path -LiteralPath $marker)){throw 'El directorio existente no pertenece al ensayo.'}
        $previous=Get-Content -LiteralPath $marker -Raw | ConvertFrom-Json
        if($previous.Tag -ne $tag -or $previous.Root -ne $root){throw 'El marcador existente no corresponde al ensayo.'}
        foreach($file in @('ubuntu.vhdx','seed.iso')){
            if(Test-Path -LiteralPath (Join-Path $root $file)){throw 'Queda un medio de otro ensayo; requiere su limpieza por RunId antes de continuar.'}
        }
    }
    [void][IO.Directory]::CreateDirectory($root)
    & icacls.exe $root /inheritance:r /grant:r '*S-1-5-18:(OI)(CI)F' '*S-1-5-32-544:(OI)(CI)F' | Out-Null
    if($LASTEXITCODE -ne 0){throw 'No se pudo proteger el directorio de recuperación.'}
    $sw=New-VMSwitch -Name $switchName -SwitchType Internal
    $owned=[ordered]@{Tag=$tag;RunId=$RunId;SwitchId=[string]$sw.Id;VmId='';Root=$root;HostFreeMiBBefore=[math]::Round($os.FreePhysicalMemory/1024)}
    [IO.File]::WriteAllText($marker,($owned | ConvertTo-Json),[Text.UTF8Encoding]::new($false))
    for($i=0;$i -lt 20 -and -not(Get-NetAdapter -Name "vEthernet ($switchName)" -ErrorAction SilentlyContinue);$i++){Start-Sleep -Milliseconds 250}
    New-NetIPAddress -InterfaceAlias "vEthernet ($switchName)" -IPAddress '192.168.253.1' -PrefixLength 30 | Out-Null
    $vm=New-VM -Name $name -Generation 2 -MemoryStartupBytes 3GB -NoVHD -SwitchName $switchName -Path (Join-Path $root 'definition')
    Set-VM -VM $vm -Notes $tag
    $owned.VmId=[string]$vm.Id
    [IO.File]::WriteAllText($marker,($owned | ConvertTo-Json),[Text.UTF8Encoding]::new($false))
    Set-VM -VM $vm -AutomaticStartAction Nothing -AutomaticStopAction TurnOff -AutomaticCheckpointsEnabled $false -CheckpointType Disabled
    $mac='00155D'+$vm.Id.ToString('N').Substring(0,6).ToUpperInvariant()
    if(Get-VMNetworkAdapter -All | Where-Object {$_.MacAddress -eq $mac}){throw 'MAC del ensayo ya en uso.'}
    Set-VMNetworkAdapter -VMName $name -StaticMacAddress $mac
    Set-VMMemory -VMName $name -DynamicMemoryEnabled $false
    Set-VMProcessor -VMName $name -Count 2 -Maximum 50
    Set-VMFirmware -VMName $name -EnableSecureBoot On -SecureBootTemplate MicrosoftUEFICertificateAuthority
    Set-VMComPort -VMName $name -Number 1 -Path '\\.\pipe\MoodsittoDRConsole'
    $owned.VmId=[string]$vm.Id
    [IO.File]::WriteAllText($marker,($owned | ConvertTo-Json),[Text.UTF8Encoding]::new($false))
    [pscustomobject]@{Name=$name;VmId=[string]$vm.Id;Root=$root;Mac=(Get-VMNetworkAdapter -VMName $name).MacAddress;MemoryMiB=3072;VirtualCpus=2;CpuMaximumPercent=50;PrivateAddress='192.168.253.2';HostFreeMiBBefore=$owned.HostFreeMiBBefore} | ConvertTo-Json -Compress
}elseif($Action -eq 'Attach'){
    $vm=Get-OwnedVm
    if(-not $vm){throw 'No existe la VM propia.'}
    $disk=Assert-OwnedPath (Join-Path $root 'ubuntu.vhdx')
    $seed=Assert-OwnedPath (Join-Path $root 'seed.iso')
    if(-not(Test-Path -LiteralPath $disk) -or -not(Test-Path -LiteralPath $seed)){throw 'Faltan los artefactos verificados.'}
    Resize-VHD -Path $disk -SizeBytes 24GB
    Add-VMHardDiskDrive -VMName $name -Path $disk
    Add-VMDvdDrive -VMName $name -Path $seed
    foreach($file in @($disk,$seed)){
        & icacls.exe $file /grant "NT VIRTUAL MACHINE\$($vm.Id):(F)" | Out-Null
        if($LASTEXITCODE -ne 0){throw 'No se pudo autorizar el acceso de la VM a su propio medio.'}
    }
    Set-VMFirmware -VMName $name -FirstBootDevice (Get-VMHardDiskDrive -VMName $name)
    Write-Output 'ATTACHED'
}elseif($Action -eq 'Start'){
    $vm=Get-OwnedVm
    $os=Get-CimInstance Win32_OperatingSystem
    if($os.FreePhysicalMemory -lt 6GB/1KB){throw 'El host perdió su margen de memoria; la VM no se inicia.'}
    Start-VM -VM $vm | Out-Null
    Write-Output 'STARTED'
}elseif($Action -eq 'State'){
    $vm=Get-OwnedVm
    [pscustomobject]@{Name=$name;State=[string]$vm.State;MemoryAssignedMiB=[math]::Round($vm.MemoryAssigned/1MB);CpuUsage=$vm.CPUUsage;HostFreeMiB=[math]::Round((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1024)} | ConvertTo-Json -Compress
}elseif($Action -eq 'Remove'){
    $vm=Get-OwnedVm
    if($vm){
        foreach($drive in @(Get-VMHardDiskDrive -VMName $name)){[void](Assert-OwnedPath $drive.Path)}
        Stop-VM -VM $vm -TurnOff -Force -ErrorAction SilentlyContinue
        Remove-VM -VM $vm -Force
    }
    $sw=Get-VMSwitch -Name $switchName -ErrorAction SilentlyContinue
    if($sw){
        if([string]$sw.Id -ne $script:owned.SwitchId){throw 'El switch no coincide con el marcador.'}
        if(Get-VMNetworkAdapter -All | Where-Object {$_.SwitchId -eq $sw.Id -and -not $_.IsManagementOs}){throw 'Otro equipo utiliza el switch; no se elimina.'}
        Remove-VMSwitch -VMSwitch $sw -Force
    }
    # Solo archivos concretos creados por el ensayo; no hay borrado recursivo ni rutas externas.
    foreach($file in @('ubuntu.vhdx','seed.iso')){
        $path=Assert-OwnedPath (Join-Path $root $file)
        if(Test-Path -LiteralPath $path){Remove-Item -LiteralPath $path -Force}
    }
    [pscustomobject]@{RemovedVm=$true;RemovedPrivateSwitch=$true;RemovedOwnDisk=$true;HostFreeMiB=[math]::Round((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1024)} | ConvertTo-Json -Compress
}
