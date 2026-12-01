"""Coordinador alterno real para el laboratorio; no interviene en la aplicación operativa."""
import importlib.util
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
from datetime import datetime,timezone

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('lab',ROOT/'laboratorio/distribuido/runner.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
NAME='moodsitto-lab-coord-ha'
IMAGE='moodsitto-distribuido-coord:11.8.6'


def run(request):
    lab=module.Lab(request['password'])
    module.NODES['coord_ha']=(NAME,False,3306)
    # Transfiere únicamente la imagen pública de plugins, sin estado ni variables de contenedores.
    source=subprocess.Popen(module.SSH+[module.TARGET,'docker image save '+IMAGE],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    try:
        load=subprocess.run(['docker','image','load'],stdin=source.stdout,capture_output=True,timeout=180)
        source.stdout.close()
        if source.wait(timeout=15)!=0 or load.returncode:raise RuntimeError('No se pudo transferir la imagen del coordinador')
    finally:
        if source.poll() is None:source.terminate();source.wait(timeout=10)
    existing=lab.docker(['inspect','--format','{{index .Config.Labels "moodsitto.distribuido"}}',NAME],allow=True)
    if existing.returncode==0:
        lab.ownership('coord_ha');lab.docker(['start',NAME])
    else:
        lab.command(['docker','run','-d','--name',NAME,'--label',module.LABEL,'--memory','256m','--memory-swap','256m','--cpus','.5',
                     '--pids-limit','128','--restart','unless-stopped','-p','127.0.0.1:13374:3306','--env','MARIADB_ROOT_PASSWORD',IMAGE,
                     '--innodb-buffer-pool-size=32M','--performance-schema=OFF','--max-connections=25','--skip-log-bin'],
                    env={**os.environ,'MARIADB_ROOT_PASSWORD':lab.password})
    lab.wait('coord_ha')
    forward=subprocess.Popen(module.SSH+['-o','ExitOnForwardFailure=yes','-N','-L','127.0.0.1:13372:127.0.0.1:13372',module.TARGET],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    try:
        for _ in range(20):
            if forward.poll() is not None:raise RuntimeError('El túnel alterno no quedó disponible')
            try:
                with socket.create_connection(('127.0.0.1',13372),timeout=.2):break
            except OSError:time.sleep(.2)
        else:raise RuntimeError('No se alcanzó el fragmento remoto por el túnel alterno')
        with lab.tunnel():
            lab.sql('coord_ha','CREATE DATABASE IF NOT EXISTS '+module.DB+';',database=None)
            for plugin in ['ha_spider','ha_federatedx']:
                lab.sql('coord_ha',"INSTALL SONAME '"+plugin+"';",allow=True)
            for suffix,port in [('laptop',13371),('vps',13372)]:
                statement=f"CREATE OR REPLACE SERVER lab_{suffix} FOREIGN DATA WRAPPER mysql OPTIONS(HOST 'host.docker.internal',DATABASE '{module.DB}',USER 'lab_bridge',PASSWORD '{lab.password}',PORT {port});"
                lab.sql('coord_ha',statement)
                for table,columns in [('horizontal','id INT PRIMARY KEY,alias VARCHAR(40)'),('identidad','id INT PRIMARY KEY,alias VARCHAR(40)'),('contacto','id INT PRIMARY KEY,correo VARCHAR(80)')]:
                    lab.sql('coord_ha',f"CREATE TABLE IF NOT EXISTS {table}_{suffix}({columns}) ENGINE=FEDERATED CONNECTION='lab_{suffix}/{table}';")
            lab.sql('coord_ha',"CREATE TABLE IF NOT EXISTS horizontal_spider(id INT NOT NULL,alias VARCHAR(40),PRIMARY KEY(id)) ENGINE=SPIDER COMMENT='wrapper \"mysql\", table \"horizontal\"' PARTITION BY RANGE(id) (PARTITION p_laptop VALUES LESS THAN(1000) COMMENT='srv \"lab_laptop\"', PARTITION p_vps VALUES LESS THAN MAXVALUE COMMENT='srv \"lab_vps\"');")
            query='SELECT id,alias FROM horizontal_spider ORDER BY id;'
            original=lab.value('coord',query)
            recovered=lab.value('coord_ha',query)
            if original!=recovered or len(original.splitlines())!=4:raise RuntimeError('El coordinador alterno no reconstruyó los cuatro registros físicos')
            # Escritura por Spider alterno, verificada directamente en el servidor del fragmento.
            if lab.value('vps','SELECT COUNT(*) FROM horizontal WHERE id=2201;')!='0':raise RuntimeError('Identificador sintético ocupado')
            try:
                lab.sql('coord_ha',"INSERT INTO horizontal_spider VALUES(2201,'coordinador_ha_sintetico'); UPDATE horizontal_spider SET alias='coordinador_ha_actualizado' WHERE id=2201;")
                if lab.value('vps','SELECT alias FROM horizontal WHERE id=2201;')!='coordinador_ha_actualizado':raise RuntimeError('No se verificó la escritura física por el coordinador alterno')
            finally:
                lab.sql('vps',"DELETE FROM horizontal WHERE id=2201 AND alias IN ('coordinador_ha_sintetico','coordinador_ha_actualizado');")
            lab.ownership('coord')
            lab.remote("nohup sh -c 'sleep 25; docker start moodsitto-lab-coord >/dev/null' >/dev/null 2>&1 < /dev/null &")
            started=time.monotonic()
            try:
                lab.docker(['stop','--time','5','moodsitto-lab-coord'],True)
                selected=None
                for candidate in ['coord','coord_ha']:
                    try:
                        value=lab.value(candidate,query)
                        if value==original:selected=candidate;break
                    except RuntimeError:pass
                if selected!='coord_ha':raise RuntimeError('No se demostró el cambio al coordinador alterno')
                seconds=round(time.monotonic()-started,3)
            finally:
                lab.docker(['start','moodsitto-lab-coord'],True);lab.wait('coord')
            return {'ObservedAtUtc':datetime.now(timezone.utc).isoformat(),'Status':'APROBADO',
                    'PhysicalCoordinatorHosts':['VPS','Laptop'],'SelectedDuringFailure':selected,
                    'RowsRecovered':4,'ExactRowsMatch':True,'AlternateCrudPhysicallyVerified':True,
                    'Seconds':seconds,'OperationalServicesChanged':False,'HpUsedForLab':False,
                    'Scope':'Coordinadores alternos del laboratorio; fragmentos compartidos sin réplica. Túneles activos durante el recorrido.'}
    finally:
        forward.terminate();forward.wait(timeout=10)


if __name__=='__main__':
    private=ROOT/'laboratorio/distribuido/.privado'
    with (private/'ejecucion.lock').open('a+b') as lock:
        import msvcrt
        lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        print(json.dumps(run(json.load(sys.stdin)),indent=2))
