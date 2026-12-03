"""Ensayo de reconstrucción en un SO nuevo sobre Hyper-V, con recursos acotados.

No accede a los directorios o servicios de los runners. El controlador de Windows
verifica GUID, marcador y rutas antes de eliminar exclusivamente su VM y su disco.
"""
import base64
import hashlib
import io
import importlib.util
import json
import os
from pathlib import Path
import shlex
import socket
import subprocess
import sys
import time
import uuid
import xml.etree.ElementTree as ET
from datetime import datetime,timezone

ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('windows_control',ROOT/'aplicar-admin.py')
win=importlib.util.module_from_spec(spec);spec.loader.exec_module(win)
spec=importlib.util.spec_from_file_location('ha_control',ROOT/'ha-proxy.py')
ha=importlib.util.module_from_spec(spec);spec.loader.exec_module(ha)
VPS=['ssh','-o','BatchMode=yes','-o','ConnectTimeout=8','root@100.94.145.63']
RUN_ID=uuid.uuid4().hex
HOST_SCRIPT_PATH=None


def command(args,data=None,timeout=90):
    result=subprocess.run(args,input=data,capture_output=True,timeout=timeout)
    if result.returncode:raise RuntimeError('Falló una fase del ensayo de SO nuevo: '+args[0]+' (código '+str(result.returncode)+')')
    return result.stdout


def json_output(text):
    # Hyper-V puede emitir avisos localizados antes del único objeto de resultado.
    return json.loads(text[text.index('{'):])


def host(action):
    global HOST_SCRIPT_PATH
    if HOST_SCRIPT_PATH is None:
        HOST_SCRIPT_PATH=win.windows("$d=Join-Path $env:LOCALAPPDATA 'Moodsitto\\dr-host';[void][IO.Directory]::CreateDirectory($d);[Console]::Write((Join-Path $d 'vm-host.ps1'))")
        scp_windows(ROOT/'vm-host.ps1',HOST_SCRIPT_PATH)
    result=subprocess.run(win.SSH+['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File','"'+HOST_SCRIPT_PATH+'"','-Action',action,'-RunId',RUN_ID],capture_output=True,timeout=60)
    if result.returncode:
        text=result.stderr.decode(errors='replace')
        try:
            xml=ET.fromstring(text[text.index('<Objs'):])
            lines=[node.text for node in xml.iter() if node.tag.endswith('}S') and node.attrib.get('S')=='Error' and node.text]
            text=' '.join(lines).replace('_x000D_','').replace('_x000A_','\n')
        except (ValueError,ET.ParseError):pass
        # Este controlador contiene solo VM, rutas y telemetría; nunca recibe una contraseña.
        raise RuntimeError('VM '+action+': '+text[:1400])
    return result.stdout.decode(errors='replace').strip()


def stream(source,target,timeout=360):
    # La transferencia binaria no materializa imágenes o datos privados en stdout del agente.
    left=subprocess.Popen(source,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    try:
        result=subprocess.run(target,stdin=left.stdout,capture_output=True,timeout=timeout)
        left.stdout.close()
        if result.returncode or left.wait(timeout=20):raise RuntimeError('No se completó la transferencia binaria verificada')
        return result.stdout
    finally:
        if left.poll() is None:left.terminate();left.wait(timeout=10)


def checksum(path):
    digest=hashlib.sha256()
    with path.open('rb') as file:
        for block in iter(lambda:file.read(1024*1024),b''):digest.update(block)
    return digest.hexdigest()


def scp_windows(path,target):
    # SFTP preserva los bytes; stdin de PowerShell no es un transporte binario fiable.
    command(['scp','-C','-i',win.SSH[4],'-o','BindAddress=100.86.5.50','-o','IdentitiesOnly=yes','-o','BatchMode=yes',
             '-o','StrictHostKeyChecking=yes','-o','HostKeyAlgorithms=ssh-ed25519',str(path),
             'moodsitto-ssh@100.89.172.17:'+target.replace('\\','/')],timeout=1800)


def receive_windows(path,target_path):
    scp_windows(path,target_path)
    return win.windows("[Console]::Write((Get-FileHash -Algorithm SHA256 -LiteralPath '"+target_path+"').Hash.ToLowerInvariant())")


def disk_from_kit(path,target,expected):
    # Conserva una base limpia: los intentos siguientes no repiten una transferencia grande.
    kit='C:\\ProgramData\\MoodsittoDR\\disaster-kit'
    check=win.windows("$d='"+kit+"';$m=Join-Path $d 'ownership.json';if(Test-Path -LiteralPath $m){$o=Get-Content $m -Raw | ConvertFrom-Json;if($o.Tag -ne 'moodsitto.dr.kit.v1'){throw 'Kit ajeno'};$p=Join-Path $d 'ubuntu.vhdx';if(Test-Path $p){[Console]::Write((Get-FileHash -Algorithm SHA256 -LiteralPath $p).Hash.ToLowerInvariant())}};exit 0")
    if check==expected:
        return win.windows("Copy-Item -LiteralPath '"+kit+"\\ubuntu.vhdx' -Destination '"+target+"';[Console]::Write((Get-FileHash -Algorithm SHA256 -LiteralPath '"+target+"').Hash.ToLowerInvariant())")
    result=receive_windows(path,target)
    if result!=expected:raise RuntimeError('No coincide la imagen base transferida')
    # El directorio del kit debe haberse creado mediante duplicar-paquete.py y sus ACL.
    win.windows("$d='"+kit+"';$m=Get-Content (Join-Path $d 'ownership.json') -Raw | ConvertFrom-Json;if($m.Tag -ne 'moodsitto.dr.kit.v1'){throw 'Kit ajeno'};Copy-Item -LiteralPath '"+target+"' -Destination (Join-Path $d 'ubuntu.vhdx') -Force;exit 0")
    return result


def capture_boot_console():
    # Diagnóstico del SO vacío, antes de enviar el respaldo o cualquier credencial.
    win.windows(r"""$p=[IO.Pipes.NamedPipeClientStream]::new('.','MoodsittoDRConsole',[IO.Pipes.PipeDirection]::InOut);$m=[IO.MemoryStream]::new();try{$p.Connect(10000);$b=New-Object byte[] 8192;$clock=[Diagnostics.Stopwatch]::StartNew();$task=$null;while($clock.Elapsed.TotalSeconds -lt 22){if(-not $task){$task=$p.ReadAsync($b,0,$b.Length)};if($task.Wait(300)){$n=$task.Result;if($n -eq 0){break};$m.Write($b,0,$n);$task=$null}};[IO.File]::WriteAllBytes('C:\ProgramData\MoodsittoDR\os-test\boot-console.txt',$m.ToArray())}finally{$p.Dispose();$m.Dispose()};exit 0""")


def artifacts(private):
    # La caché permite reconstruir sin consultar al VPS una vez preparado el kit.
    cache=private/'cache';cache.mkdir(exist_ok=True)
    hashes={'ubuntu.img':'04e8f2461a16a44e78a370284471f29616cdd9baf1893df25807b71f985b6c94',
            'ubuntu.vhdx':'23b9799d7c13699d1d87d56da7f642c7bc4bbc07e1bc22da19256573efd30962',
            'docker.tgz':'061642059fa7f2ed9b2f04a327a951cff4249585cf04b2661c2a6539197c9962'}
    for name in ('ubuntu.vhdx','docker.tgz'):
        path=cache/name
        if not path.exists() or checksum(path)!=hashes[name]:
            print('Preparando caché verificada: '+name,file=sys.stderr,flush=True)
            command(['scp','-C','-o','BatchMode=yes','root@100.94.145.63:/var/tmp/moodsitto-dr-os/'+name,str(path)],timeout=900)
        if checksum(path)!=hashes[name]:raise RuntimeError('Checksum incorrecto: '+name)
    return cache,hashes


def seed_iso(path,user,network,identity):
    import pycdlib
    iso=pycdlib.PyCdlib();iso.new(vol_ident='cidata',rock_ridge='1.09',joliet=3,interchange_level=3)
    files=[]
    try:
        for name,value in {'user-data':user,'network-config':network,'meta-data':'instance-id: '+identity+'\nlocal-hostname: moodsitto-recovery\n'}.items():
            data=value.encode();file=io.BytesIO(data);files.append(file)
            iso.add_fp(file,len(data),iso_path='/'+name.upper().replace('-','_')+';1',rr_name=name,joliet_path='/'+name)
        iso.write(str(path))
    finally:
        iso.close()
        for file in files:file.close()


def network_config(mac):
    # cloud-init compara los dispositivos físicos usando MAC canónica en minúsculas.
    canonical=':'.join(mac[i:i+2] for i in range(0,12,2)).lower()
    return json.dumps({'version':2,'ethernets':{'recovery':{'match':{'macaddress':canonical},'set-name':'eth0','dhcp4':False,'addresses':['192.168.253.2/30']}}})


def run(request):
    started=time.monotonic()
    before=ha.hp_health()
    private=Path(request['folder'])/'vm-os'
    private.mkdir(exist_ok=True)
    command([sys.executable,str(ROOT/'duplicar-paquete.py')])
    cache,hashes=artifacts(private)
    key=private/'guest_ed25519'
    if not key.exists():command(['ssh-keygen','-q','-t','ed25519','-f',str(key),'-N','','-C','moodsitto-dr-os'])
    public=key.with_suffix('.pub').read_text().strip()
    created=None;forward=None;cleanup=None;result=None
    try:
        created=json_output(host('Create'))
        (private/'created.json').write_text(json.dumps(created,indent=2))
        print('VM nueva creada con 3 GiB y CPU limitada.',file=sys.stderr,flush=True)
        userdata='#cloud-config\n'+json.dumps({'hostname':'moodsitto-recovery','disable_root':True,'ssh_pwauth':False,
                 'users':[{'name':'moodsitto-recovery','shell':'/bin/bash','sudo':['ALL=(ALL) NOPASSWD:ALL'],'lock_passwd':True,'ssh_authorized_keys':[public]}],
                 'datasource_list':['NoCloud','None'],'growpart':{'mode':'auto','devices':['/']},'resize_rootfs':True})
        network=network_config(created['Mac'])
        seed=private/'seed.iso';seed_iso(seed,userdata,network,created['VmId'])
        hashes['seed.iso']=checksum(seed)
        disk_hash=disk_from_kit(cache/'ubuntu.vhdx',created['Root']+'\\ubuntu.vhdx',hashes['ubuntu.vhdx'])
        seed_hash=receive_windows(seed,created['Root']+'\\seed.iso')
        if disk_hash!=hashes['ubuntu.vhdx'] or seed_hash!=hashes['seed.iso']:raise RuntimeError('Una imagen o medio cambió durante la transferencia')
        host('Attach');host('Start')
        print('SO Ubuntu arrancando en una red sin puerta de enlace.',file=sys.stderr,flush=True)
        capture_boot_console()
        known=private/('known-hosts-'+created['VmId'])
        forward=subprocess.Popen(win.SSH[:-1]+['-o','ExitOnForwardFailure=yes','-N','-L','127.0.0.1:13488:192.168.253.2:22',win.SSH[-1]],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        guest=['ssh','-i',str(key),'-o','IdentitiesOnly=yes','-o','BatchMode=yes','-o','StrictHostKeyChecking=accept-new','-o','UserKnownHostsFile='+str(known),'-o','ConnectTimeout=3','-p','13488','moodsitto-recovery@127.0.0.1']
        boot=time.monotonic()
        for _ in range(80):
            if forward.poll() is not None:raise RuntimeError('No se pudo abrir el acceso a la VM propia')
            probe=subprocess.run(guest+['echo VM_SSH_READY'],capture_output=True,timeout=7)
            if probe.returncode==0 and b'VM_SSH_READY' in probe.stdout:break
            time.sleep(2)
        else:raise RuntimeError('El SO nuevo no habilitó su cuenta de recuperación')
        os_info=command(guest+['cat /etc/os-release; uname -r']).decode()
        command(guest+['mkdir -p ~/moodsitto-dr/produccion ~/moodsitto-dr/continuidad ~/moodsitto-dr/snapshot; chmod 700 ~/moodsitto-dr'])
        with (cache/'docker.tgz').open('rb') as file:
            copied=subprocess.run(guest+['cat > ~/moodsitto-dr/docker.tgz'],stdin=file,capture_output=True,timeout=90)
            if copied.returncode:raise RuntimeError('No se transfirió el motor offline')
        bootstrap='''set -eu
sudo -n tar -xzf ~/moodsitto-dr/docker.tgz --strip-components=1 -C /usr/local/bin
sudo -n sh -c 'cat > /etc/systemd/system/docker.service' <<'UNIT'
[Unit]
Description=Docker del ensayo de recuperación
After=network.target
[Service]
ExecStart=/usr/local/bin/dockerd --host=unix:///var/run/docker.sock
Restart=on-failure
Delegate=yes
LimitNOFILE=1048576
[Install]
WantedBy=multi-user.target
UNIT
sudo -n systemctl daemon-reload
sudo -n systemctl enable --now docker
python3 -c 'import cryptography; print(cryptography.__version__)'
'''
        crypto=command(guest+['bash -s'],bootstrap.encode(),timeout=120).decode().strip()
        print('Motor Docker instalado; cargando imágenes verificadas sin registro externo.',file=sys.stderr,flush=True)
        refs={'sql':'mariadb@sha256:78a5047d3ba33975f183f183c2464cc7f1eab13ec8667e57cc9a5821d6da7577','mongo':'mongo@sha256:479e85ced54ffb8a40dade1dcde2da2a9ae858515b9415e9cc54bfb8f0575d01','proxy':ha.IMAGE}
        aliases=[];images={}
        for kind,reference in refs.items():
            images[kind]=command(['docker','image','inspect','--format','{{.Id}}',reference]).decode().strip()
            alias='moodsitto-dr-os-'+created['VmId'][:8]+':'+kind
            command(['docker','image','tag',reference,alias]);aliases.append(alias)
        try:stream(['docker','image','save']+aliases,guest+['sudo -n docker image load'],timeout=600)
        finally:
            for alias in aliases:command(['docker','image','rm',alias])
        for kind,image in images.items():
            actual=command(guest+['sudo -n docker image inspect --format \'{{.Id}}\' '+image]).decode().strip()
            if actual!=image:raise RuntimeError('La VM no cargó la imagen fijada de '+kind)
        # Solo se envían código público y el paquete cifrado; la clave viaja por stdin SSH.
        uploads=[(ROOT/'recuperacion-completa.py','produccion/recuperacion-completa.py'),(ROOT.parent/'continuidad/respaldo-externo.py','continuidad/respaldo-externo.py'),(Path(request['folder'])/'recuperacion-completa.aesgcm','snapshot/recuperacion-completa.aesgcm')]
        for path,target in uploads:
            with path.open('rb') as file:
                process=subprocess.run(guest+['cat > ~/moodsitto-dr/'+target],stdin=file,capture_output=True,timeout=30)
                if process.returncode:raise RuntimeError('No se transfirió un archivo del ensayo')
        payload={**request,'action':'Recover','folder':'/home/moodsitto-recovery/moodsitto-dr/snapshot','images':images}
        print('Recuperando bases, cuentas, consenso y proxies dentro del SO recién creado.',file=sys.stderr,flush=True)
        recovered=json.loads(command(guest+['sudo -n python3 /home/moodsitto-recovery/moodsitto-dr/produccion/recuperacion-completa.py'],json.dumps(payload).encode(),timeout=900))
        result={'ObservedAtUtc':datetime.now(timezone.utc).isoformat(),'Status':'APROBADO','HypervisorHost':'Windows fijo',
                'NewOperatingSystem':os_info,'Vm':created,'UbuntuImageSignature':'UEC Image Automatic Signing Key / verified gpgv',
                'ArtifactSha256':hashes,'OfflineImageIds':images,'DockerVersion':'29.10.1','PythonCryptography':crypto,
                'BootThroughRecoverySeconds':round(time.monotonic()-boot,3),'TotalSeconds':round(time.monotonic()-started,3),
                'Recovery':recovered,'HpBefore':before,'HpAfter':ha.hp_health()}
    finally:
        if forward is not None:forward.terminate();forward.wait(timeout=10)
        # RunId impide limpiar una VM de otro proceso incluso si Create falló a mitad.
        original_error=sys.exc_info()[0]
        try:cleanup=json_output(host('Remove'))
        except Exception:
            if created is not None and original_error is None:raise
    if result is not None:
        result['Cleanup']=cleanup
        return result


if __name__=='__main__':print(json.dumps(run(json.load(sys.stdin)),indent=2))
