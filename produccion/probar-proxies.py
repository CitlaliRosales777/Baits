"""Ensayo real de cada proxy. Watchdog y finally arrancan solo el contenedor elegido."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timezone

spec=importlib.util.spec_from_file_location('ha',Path(__file__).with_name('ha-proxy.py'))
ha=importlib.util.module_from_spec(spec); spec.loader.exec_module(ha)


def probe(payload):
    result=subprocess.run(['C:\\xampp\\php\\php.exe',str(Path(__file__).with_name('probar-conexion.php'))],input=json.dumps(payload).encode(),capture_output=True,timeout=20)
    if result.returncode:
        raise RuntimeError('No se confirmó una escritura sintética por los proxies disponibles')
    return json.loads(result.stdout)


def run(payload):
    before=ha.hp_health()
    baseline=probe(payload)
    results=[]
    for host,name in [(ha.VPS,'moodsitto-maxscale'),(ha.HP,ha.NAME)]:
        # El contenedor operativo del VPS se identifica por su configuración conocida.
        if host==ha.HP:
            label=ha.remote(host,'docker inspect --format \'{{index .Config.Labels "moodsitto.ha"}}\' '+name).strip()
            if label!=b'v1': raise RuntimeError('Contenedor no autorizado para el ensayo')
        else:
            image=ha.remote(host,'docker inspect --format \'{{.Config.Image}}\' '+name).decode().strip()
            if image!=ha.IMAGE: raise RuntimeError('El proxy VPS no coincide con la imagen verificada')
        # HP no requiere sudo: un proceso mínimo independiente arranca el proxy
        # aunque se pierda la consola de prueba. No toca Docker ni servicios ajenos.
        command='sleep 25; docker start '+name+' >/dev/null'
        watchdog=subprocess.Popen(ha.SSH+[host,'nohup sh -c '+ha.shlex.quote(command)+' >/dev/null 2>&1 < /dev/null &'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        watchdog.wait(timeout=10)
        started=time.monotonic()
        try:
            ha.remote(host,'docker stop --time 5 '+name)
            time.sleep(2)
            observed=probe(payload)
            state=ha.remote(host,'docker inspect --format \'{{.State.Running}}\' '+name).strip()
            if state!=b'false':raise RuntimeError('El watchdog ya había arrancado el proxy; la caída no queda acreditada')
            with urllib.request.urlopen('http://localhost:8000/health',timeout=12) as response:
                http=response.status
            if http!=200: raise RuntimeError('APIcore no respondió durante la caída del proxy')
            results.append({'Stopped':name,'Host':host,'Status':'APROBADO','Client':observed,'ApiCoreHttp':http,'Seconds':round(time.monotonic()-started,3)})
        finally:
            ha.remote(host,'docker start '+name)
        time.sleep(6)
    return {'ObservedAtUtc':datetime.now(timezone.utc).isoformat(),'Baseline':baseline,'Results':results,'HpBefore':before,'HpAfter':ha.hp_health(),'DataEnginesStopped':False}


if __name__=='__main__':
    print(json.dumps(run(json.load(sys.stdin)),indent=2))
