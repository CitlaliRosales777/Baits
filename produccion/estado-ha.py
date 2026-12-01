"""Salud HA sin mutaciones: roles SQL, ambos proxies y runners del HP."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
from datetime import datetime,timezone

spec=importlib.util.spec_from_file_location('ha',Path(__file__).with_name('ha-proxy.py'))
ha=importlib.util.module_from_spec(spec);spec.loader.exec_module(ha)


def run(request):
    nodes=[];proxies=[]
    for endpoint in ['100.89.172.17:3306','100.112.196.81:3306','100.94.145.63:3306','100.94.145.63:4006','100.112.196.81:4006']:
        payload={**request,'endpoints':[endpoint],'readOnlyProbe':True,'directProbe':endpoint.endswith(':3306')}
        result=subprocess.run(['C:\\xampp\\php\\php.exe',str(Path(__file__).with_name('probar-conexion.php'))],input=json.dumps(payload).encode(),capture_output=True,timeout=10)
        value=json.loads(result.stdout) if result.returncode==0 else {'Status':'BLOQUEADO'}
        value['Endpoint']=endpoint
        (nodes if payload['directProbe'] else proxies).append(value)
    before=ha.hp_health()
    locks={}
    images={}
    for host,name in [(ha.VPS,'moodsitto-maxscale'),(ha.HP,ha.NAME)]:
        # Solo devuelve el valor público del modo de consenso, no las credenciales de la configuración.
        values=[s for s in ha.active_config(host,name).splitlines() if s.startswith('cooperative_monitoring_locks=')]
        locks[host]=values[0].split('=',1)[1] if values else None
        images[host]=ha.remote(host,"docker inspect --format '{{.Config.Image}}' "+name).decode().strip()
    writers=[n['Node']['server_id'] for n in nodes if n.get('Node',{}).get('read_only')==0]
    good=len(writers)==1 and all(x.get('Node',{}).get('server_id')==writers[0] for x in proxies)
    good=good and all(n['Status']=='APROBADO' for n in nodes+proxies) and all(v=='majority_of_all' for v in locks.values())
    return {'ObservedAtUtc':datetime.now(timezone.utc).isoformat(),'Status':'APROBADO' if good else 'PENDIENTE',
            'SqlNodes':nodes,'Proxies':proxies,'CooperativeLocks':locks,'ProxyImages':images,'AllProxiesGpl':all(v==ha.IMAGE for v in images.values()),'HpHealth':before,'ExactlyOneWriter':len(writers)==1}


if __name__=='__main__':print(json.dumps(run(json.load(sys.stdin)),indent=2))
