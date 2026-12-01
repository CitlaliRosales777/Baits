"""Segundo MaxScale acotado en HP y monitores cooperativos; sin reiniciar runners."""
import configparser
import importlib.util
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import time
from datetime import datetime, timezone

IMAGE = 'mariadb/maxscale@sha256:8db6aefe5dc4fa6eb90578efc76be868d133a59cae28e95f09aae00244221b2a'
NAME = 'moodsitto-maxscale-ha'
SSH = ['ssh','-o','BatchMode=yes','-o','ConnectTimeout=8']
HP = 'fredy@100.112.196.81'
VPS = 'root@100.94.145.63'
source = Path(__file__).resolve().parents[1]/'continuidad/respaldo-externo.py'
spec = importlib.util.spec_from_file_location('backup', source)
backup = importlib.util.module_from_spec(spec)
spec.loader.exec_module(backup)


def remote(host, script, data=None, timeout=90):
    result = subprocess.run(SSH+[host,script], input=data, capture_output=True, timeout=timeout)
    if result.returncode:
        # Los errores pueden contener consultas; nunca vuelca configuraciones o secretos.
        raise RuntimeError('Operación HA falló en '+host+'; código '+str(result.returncode))
    return result.stdout


def hp_health():
    values = remote(HP, "systemctl is-active actions.runner.tec-2022-municipalos.ubuntu-hp-municipalos.service actions.runner.tec-2022-transportesjulian.ubuntu-hp-transportesjulian.service; awk '/MemAvailable/ {print $2}' /proc/meminfo").decode().splitlines()
    if values[:2] != ['active','active'] or int(values[-1]) < 650000:
        raise RuntimeError('HP sin reserva de 650 MiB o runners no activos; se aborta el cambio')
    units=remote(HP,"for unit in actions.runner.tec-2022-municipalos.ubuntu-hp-municipalos.service actions.runner.tec-2022-transportesjulian.ubuntu-hp-transportesjulian.service; do printf 'UNIT=%s\\n' \"$unit\"; TZ=UTC systemctl show \"$unit\" -p MainPID -p ActiveEnterTimestamp -p NRestarts; done").decode().splitlines()
    details=[]
    for line in units:
        if line.startswith('UNIT='):details.append({'Unit':line.split('=',1)[1]})
        elif '=' in line and details:
            key,value=line.split('=',1);details[-1][key]=value
    return {'Runners':values[:2], 'AvailableKiB':int(values[-1]),'RunnerProcesses':details}


def config_text(original, host, cooperative):
    config = configparser.ConfigParser(interpolation=None,strict=True)
    config.read_string(original)
    config['maxscale']['threads']='1'
    config['maxscale']['admin_enabled']='false'
    # Directorios escribibles del volumen propio; el contenedor ejecuta como fredy, sin capacidades.
    for key in ('logdir','cachedir','piddir','persistdir','datadir'):
        config['maxscale'][key]='/var/lib/maxscale/'+key
    config['APIcoreListener']['address']=host
    monitor = config['MoodsittoGTID']
    monitor['cooperative_monitoring_locks']='majority_of_all' if cooperative else 'none'
    monitor['auto_failover']='true' if cooperative else 'false'
    monitor['auto_rejoin']='true' if cooperative else 'false'
    monitor['monitor_interval']='2500ms'
    import io
    output=io.StringIO(); config.write(output,space_around_delimiters=False)
    return output.getvalue()


def prepare():
    before=hp_health()
    existing=subprocess.run(SSH+[HP,'docker inspect --format \'{{index .Config.Labels "moodsitto.ha"}}\' '+NAME],capture_output=True)
    if existing.returncode==0:
        if existing.stdout.strip()!=b'v1':raise RuntimeError('Se rechazó un contenedor ajeno')
        active=remote(HP,'cat ~/.local/share/moodsitto-ha/maxscale.cnf').decode()
        if 'cooperative_monitoring_locks=majority_of_all' in active:
            return {'Before':before,'After':before,'NewProxy':'100.112.196.81:4006','PromotionEnabled':True,'AlreadyActive':True}
    original=remote(VPS,'cat /etc/moodsitto-maxscale/observe.cnf').decode()
    # Guarda el candidato en un directorio privado; ninguna clave se incorpora al repositorio.
    remote(HP,"umask 077; mkdir -p ~/.local/share/moodsitto-ha/state; chmod 700 ~/.local/share/moodsitto-ha; chmod 770 ~/.local/share/moodsitto-ha/state; for d in logdir cachedir piddir persistdir datadir; do mkdir -p ~/.local/share/moodsitto-ha/state/$d; chmod 770 ~/.local/share/moodsitto-ha/state/$d; done; cat > ~/.local/share/moodsitto-ha/maxscale.cnf; chmod 640 ~/.local/share/moodsitto-ha/maxscale.cnf",config_text(original,'100.112.196.81',False).encode())
    remote(HP,'docker pull '+IMAGE,timeout=240)
    existing=subprocess.run(SSH+[HP,'docker inspect --format \'{{index .Config.Labels "moodsitto.ha"}}\' '+NAME],capture_output=True)
    if existing.returncode == 0:
        if existing.stdout.strip()!=b'v1':
            raise RuntimeError('Se rechazó un contenedor ajeno')
        remote(HP,'docker rm -f '+NAME)
    # UID 999 existe en /etc/passwd de la imagen; grupo suplementario solo para su volumen privado.
    command='docker run -d --name '+NAME+' --label moodsitto.ha=v1 --network host --restart unless-stopped --user 999:999 --group-add 1000 --memory 192m --memory-swap 192m --cpus 0.25 --pids-limit 96 --cap-drop ALL --security-opt no-new-privileges --read-only --tmpfs /tmp:rw,noexec,nosuid,size=16m -v "$HOME/.local/share/moodsitto-ha/maxscale.cnf:/etc/maxscale.cnf:ro" -v "$HOME/.local/share/moodsitto-ha/state:/var/lib/maxscale:rw" '+IMAGE
    remote(HP,command)
    return {'Before':before,'After':hp_health(),'NewProxy':'100.112.196.81:4006','PromotionEnabled':False}


def activate():
    before=hp_health()
    hp_original=remote(HP,'cat ~/.local/share/moodsitto-ha/maxscale.cnf').decode()
    vps_original=remote(VPS,'cat /etc/moodsitto-maxscale/observe.cnf').decode()
    if all('cooperative_monitoring_locks=majority_of_all' in text for text in [hp_original,vps_original]):
        return {'Before':before,'After':before,'CooperativeLocks':'majority_of_all','AlreadyActive':True}
    # La copia anterior queda en el mismo servidor para revertir sin depender de la laptop.
    remote(VPS,'cp -p /etc/moodsitto-maxscale/observe.cnf /etc/moodsitto-maxscale/antes-cooperativo.cnf')
    original=remote(VPS,'cat /etc/moodsitto-maxscale/observe.cnf').decode()
    config=configparser.ConfigParser(interpolation=None)
    config.read_string(original)
    config['MoodsittoGTID']['cooperative_monitoring_locks']='majority_of_all'
    import io
    target=io.StringIO(); config.write(target,space_around_delimiters=False)
    # Primero activa los locks en el monitor existente. El segundo todavía solo observa.
    remote(VPS,'cat > /etc/moodsitto-maxscale/observe.cnf',target.getvalue().encode())
    try:
        remote(VPS,'docker restart --time 5 moodsitto-maxscale')
        time.sleep(5)
        remote(HP,'cat > ~/.local/share/moodsitto-ha/maxscale.cnf',config_text(original,'100.112.196.81',True).encode())
        remote(HP,'docker restart --time 5 '+NAME)
        time.sleep(5)
    except Exception:
        remote(HP,'cat > ~/.local/share/moodsitto-ha/maxscale.cnf',hp_original.encode())
        remote(HP,'docker restart --time 5 '+NAME)
        remote(VPS,'cat /etc/moodsitto-maxscale/antes-cooperativo.cnf > /etc/moodsitto-maxscale/observe.cnf; docker restart --time 5 moodsitto-maxscale')
        raise
    return {'Before':before,'After':hp_health(),'CooperativeLocks':'majority_of_all','ProxyHosts':['100.94.145.63:4006','100.112.196.81:4006']}


if __name__=='__main__':
    action=sys.argv[1]
    result=prepare() if action=='prepare' else activate() if action=='activate' else hp_health()
    print(json.dumps({'ObservedAtUtc':datetime.now(timezone.utc).isoformat(),'Status':'APROBADO','Action':action,'Details':result}))
