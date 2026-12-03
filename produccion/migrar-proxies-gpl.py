"""Sustitución secuencial por la imagen GPL comprobada; no cambia motores ni runners.

Cada proxy conserva su contenedor/configuración anterior y tiene un watchdog
independiente que revierte si no se confirma su salud dentro de dos minutos.
"""
import importlib.util
import json
import shlex
import subprocess
import sys
import time
import uuid
from pathlib import Path
from datetime import datetime,timezone

ROOT=Path(__file__).resolve().parent
def load(name,file):
    spec=importlib.util.spec_from_file_location(name,ROOT/file)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module
ha=load('ha_gpl','ha-proxy.py')
probe=load('probe_gpl','probar-proxies.py')
NEW='mariadb/maxscale@sha256:166f6e0b95f318cdc82eeddf516557a96b2ed06768f2ff2d49a0874503503020'
OLD='mariadb/maxscale@sha256:8db6aefe5dc4fa6eb90578efc76be868d133a59cae28e95f09aae00244221b2a'
TAG='moodsitto.gpl=2308-v1'


def inspect(host,name):
    return json.loads(ha.remote(host,'docker inspect '+name))[0]


def swap(host,name,address,request):
    before=ha.hp_health()
    previous=inspect(host,name)
    if previous['Config']['Image']==NEW:
        value=probe.probe({**request,'endpoints':[address+':4006']})
        return {'Host':host,'AlreadyMigrated':True,'Probe':value}
    if previous['Config']['Image']!=OLD:raise RuntimeError('Se rechazó un proxy diferente al inventariado')
    if host==ha.HP and previous['Config']['Labels'].get('moodsitto.ha')!='v1':raise RuntimeError('Proxy HP sin etiqueta de propiedad')
    old_name=name+'-pre-gpl'
    exists=subprocess.run(ha.SSH+[host,'docker inspect '+old_name],capture_output=True)
    if exists.returncode==0:raise RuntimeError('Ya existe el contenedor de reversión; no se sobrescribe')
    config_path=next(m['Source'] for m in previous['Mounts'] if m['Destination']=='/etc/maxscale.cnf')
    original=ha.remote(host,'cat '+shlex.quote(config_path)).decode()
    base='/home/fredy/.local/share/moodsitto-ha/gpl2308' if host==ha.HP else '/etc/moodsitto-maxscale/gpl2308'
    fresh=base+'/maxscale.cnf';state=base+'/state';accepted=base+'/accepted-'+uuid.uuid4().hex
    ha.remote(host,'umask 077; mkdir -p '+shlex.quote(base)+' '+shlex.quote(state)+'; chmod 700 '+shlex.quote(base)+'; cat > '+shlex.quote(fresh),ha.config_text(original,address,True).encode())
    dirs=[state]+[state+'/'+s for s in ['logdir','cachedir','piddir','persistdir','datadir']]
    ha.remote(host,'mkdir -p '+' '.join(map(shlex.quote,dirs))+'; chmod 770 '+' '.join(map(shlex.quote,dirs))+'; chmod 640 '+shlex.quote(fresh))
    if host==ha.VPS:
        ha.remote(host,'chown root:995 '+shlex.quote(fresh)+'; chown -R 997:995 '+shlex.quote(state))
    ha.remote(host,'docker pull '+NEW,timeout=300)
    common=['--user','997:995','--group-add','1000','--memory','192m','--memory-swap','192m','--cpus','.25','--pids-limit','96','--cap-drop','ALL','--security-opt','no-new-privileges','--read-only','--tmpfs','/tmp:rw,noexec,nosuid,size=16m']
    mounts=['-v',fresh+':/etc/maxscale.cnf:ro','-v',state+':/var/lib/maxscale:rw']
    # Comprobar sintaxis no abre listeners ni inicia monitores sobre los originales.
    check=['docker','run','--rm','--network','none','--entrypoint','maxscale']+common+mounts+[NEW,'--config-check','--log=stdout']
    ha.remote(host,shlex.join(check),timeout=45)
    # Nunca recuperar bajo un nombre ocupado por un contenedor ajeno.
    rollback = (
        "if [ ! -f " + shlex.quote(accepted) + " ]; then "
        "if [ \"$(docker inspect --format '{{index .Config.Labels \"moodsitto.gpl\"}}' "
        + name + " 2>/dev/null)\" = '2308-v1' ]; then docker rm -f " + name + " >/dev/null; fi; "
        "if ! docker inspect " + name + " >/dev/null 2>&1 && "
        "[ \"$(docker inspect --format '{{.Config.Image}}' " + old_name
        + " 2>/dev/null)\" = " + shlex.quote(OLD) + " ]; then "
        "docker rename " + old_name + ' ' + name + ' && '
        'docker update --restart unless-stopped ' + name + ' >/dev/null && '
        'docker start ' + name + ' >/dev/null; fi; fi'
    )
    ha.remote(host,'nohup sh -c '+shlex.quote('sleep 120; '+rollback)+' >/dev/null 2>&1 < /dev/null &')
    try:
        ha.remote(host,'docker stop --time 5 '+name+' >/dev/null; docker rename '+name+' '+old_name+'; docker update --restart no '+old_name+' >/dev/null')
        run=['docker','run','-d','--name',name,'--label',TAG,'--label','moodsitto.ha=v1','--network','host','--restart','unless-stopped','--entrypoint','maxscale']+common+mounts+[NEW,'--nodaemon','--log=stdout']
        ha.remote(host,shlex.join(run))
        for _ in range(15):
            try:
                value=probe.probe({**request,'endpoints':[address+':4006']});break
            except RuntimeError:time.sleep(2)
        else:raise RuntimeError('El candidato no confirmó escritura y rollback')
        observed=inspect(host,name)
        if observed['Config']['Image']!=NEW or not observed['State']['Running']:raise RuntimeError('El candidato no está activo')
        after=ha.hp_health()
        if before['RunnerProcesses']!=after['RunnerProcesses']:raise RuntimeError('Cambió la identidad de un runner; se revierte el proxy')
        ha.remote(host,'touch '+shlex.quote(accepted))
        return {'Host':host,'Proxy':name,'Image':NEW,'Version':'23.08.13','PreviousContainerPreserved':old_name,'Probe':value,'HpBefore':before,'HpAfter':after,'AdministrationApiEnabled':False}
    except Exception:
        ha.remote(host,rollback)
        raise


if __name__=='__main__':
    request=json.load(sys.stdin)
    results=[]
    # HP primero: el VPS conserva la primera ruta hasta validar el candidato alterno.
    for host,name,address in [(ha.HP,ha.NAME,'100.112.196.81'),(ha.VPS,'moodsitto-maxscale','100.94.145.63')]:
        results.append(swap(host,name,address,request))
    print(json.dumps({'ObservedAtUtc':datetime.now(timezone.utc).isoformat(),'Status':'APROBADO','LicenseChangeDate':'2026-09-21','License':'GPL v2 or later','Results':results},indent=2))
