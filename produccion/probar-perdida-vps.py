"""Pérdida conjunta de los tres servicios Moodsitto del VPS, sin apagar su host.

No toca contenedores ajenos ni servicios del HP. Abortamos si hay bases de otras
aplicaciones, réplicas atrasadas, mayoría incompleta o un respaldo integral viejo.
"""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import time
from datetime import datetime, timezone

ROOT=Path(__file__).resolve().parent
def load(name,file):
    spec=importlib.util.spec_from_file_location(name,ROOT/file)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module
ha=load('ha_fault','ha-proxy.py')
dr=load('dr_fault','recuperacion-completa.py')


def php(script,payload):
    result=subprocess.run(['C:\\xampp\\php\\php.exe',str(ROOT/script)],input=json.dumps(payload).encode(),capture_output=True,timeout=15)
    if result.returncode:raise RuntimeError('Aún no se confirmó disponibilidad autenticada')
    return json.loads(result.stdout)


def sql_nodes(request):
    return [php('probar-conexion.php',{**request['app'],'endpoints':[host+':3306'],'readOnlyProbe':True,'directProbe':True,'gtidProbe':True})['Node']
            for host in ['100.89.172.17','100.112.196.81','100.94.145.63']]


def run(request):
    before=ha.hp_health()
    capture=json.loads((Path(request['folder'])/'ultimo-backup-completo.json').read_text(encoding='utf-8-sig'))
    if (datetime.now(timezone.utc)-datetime.fromisoformat(capture['ObservedAtUtc'])).total_seconds()>1800:
        raise RuntimeError('Se exige un paquete integral verificado de menos de 30 minutos')
    nodes=sql_nodes(request)
    if len({n['gtid'] for n in nodes})!=1 or [n['read_only'] for n in nodes]!=[1,1,0]:
        raise RuntimeError('Se exige VPS escritor y los tres nodos SQL en el mismo GTID')
    databases=set(dr.backup.sql('SHOW DATABASES;').decode().split())
    if databases-{'information_schema','mysql','performance_schema','sys','apicore','moodsitto'}:
        raise RuntimeError('Hay bases SQL fuera del alcance Moodsitto; no se detiene el servicio')
    databases=set(json.loads(dr.backup.mongo_eval("print(JSON.stringify(db.adminCommand({listDatabases:1,nameOnly:true}).databases.map(d=>d.name)))")))
    if databases-{'admin','config','local','moodsitto'}:raise RuntimeError('MongoDB aloja otras aplicaciones; no se detiene')
    members=json.loads(dr.backup.mongo_eval("print(JSON.stringify(rs.status().members.map(m=>({name:m.name,health:m.health,state:m.stateStr}))))"))
    if len(members)!=3 or any(m['health']!=1 or m['state'] not in ['PRIMARY','SECONDARY'] for m in members):
        raise RuntimeError('El replica set no tiene tres miembros saludables')
    baseline=php('probar-mongo-ha.php',request['mongo'])
    if baseline['PrimaryHost']!='100.94.145.63':raise RuntimeError('El VPS no es el primario MongoDB de este ensayo')
    sql_image=ha.remote(ha.VPS,"docker inspect --format '{{.Config.Image}}' moodsitto-mariadb-vps").decode().strip()
    proxy_image=ha.remote(ha.VPS,"docker inspect --format '{{.Config.Image}}' moodsitto-maxscale").decode().strip()
    if sql_image!='mariadb:11.8.6' or proxy_image!=ha.IMAGE:raise RuntimeError('Contenedores VPS distintos de los autorizados')
    # Proceso independiente: vuelve a iniciar solo estos servicios aunque se pierda esta consola.
    recovery='systemctl start mongod; docker start moodsitto-mariadb-vps moodsitto-maxscale >/dev/null'
    ha.remote(ha.VPS,"nohup sh -c "+ha.shlex.quote('sleep 90; '+recovery)+" >/dev/null 2>&1 < /dev/null &")
    started=time.monotonic();observed=None
    try:
        ha.remote(ha.VPS,'docker stop --time 5 moodsitto-maxscale moodsitto-mariadb-vps >/dev/null; systemctl stop mongod')
        last=None
        while time.monotonic()-started<65:
            try:
                sql=php('probar-conexion.php',{**request['app'],'endpoints':['100.112.196.81:4006']})
                mongo=php('probar-mongo-ha.php',{**request['mongo'],'write':True})
                if sql['Writer']['server_id']==3 or mongo['PrimaryHost']=='100.94.145.63':raise RuntimeError('No se observó promoción fuera del VPS')
                observed={'Sql':sql,'Mongo':mongo,'Seconds':round(time.monotonic()-started,3)};break
            except RuntimeError as error:last=error;time.sleep(1)
        if observed is None:raise RuntimeError('No se acreditó la conmutación conjunta dentro del margen del watchdog') from last
        state=ha.remote(ha.VPS,"docker inspect --format '{{.State.Running}}' moodsitto-mariadb-vps moodsitto-maxscale; systemctl is-active mongod || true").decode().split()
        if state!=['false','false','inactive']:raise RuntimeError('El VPS ya se había recuperado; no se acredita la caída')
        observed['ServicesStillStopped']=True
    finally:
        ha.remote(ha.VPS,recovery)
    # Reintegración: comprueba los tres GTID y la salud de los tres miembros originales.
    for _ in range(45):
        try:
            after_nodes=sql_nodes(request)
            members=json.loads(dr.backup.mongo_eval("print(JSON.stringify(rs.status().members.map(m=>({name:m.name,health:m.health,state:m.stateStr}))))"))
            if len({n['gtid'] for n in after_nodes})==1 and sum(n['read_only']==0 for n in after_nodes)==1 and len(members)==3 and all(m['health']==1 and m['state'] in ['PRIMARY','SECONDARY'] for m in members):break
        except RuntimeError:pass
        time.sleep(2)
    else:raise RuntimeError('Los servicios volvieron a iniciar, pero no se acreditó la reintegración')
    return {'ObservedAtUtc':datetime.now(timezone.utc).isoformat(),'Status':'APROBADO','Scope':'Pérdida simultánea de servicios SQL/MongoDB/MaxScale de Moodsitto en VPS; no se apaga el host ni se corta su red','BeforeSqlNodes':nodes,'DuringFailure':observed,'RejoinedSqlNodes':after_nodes,'RejoinedMongoMembers':members,'HpBefore':before,'HpAfter':ha.hp_health()}


if __name__=='__main__':print(json.dumps(run(json.load(sys.stdin)),indent=2))
