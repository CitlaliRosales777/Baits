"""Prueba el cliente Python real con primer endpoint caído y escritura reversible."""
import importlib.util
import json
import os
from pathlib import Path
import sys
import time
from types import ModuleType,SimpleNamespace

request=json.load(sys.stdin)
settings_module=ModuleType('core.settings')
settings_module.settings=SimpleNamespace(DB_HOST='100.94.145.63',DB_PORT=4006,DB_NAME='apicore',DB_USER=request['user'],DB_PASSWORD=request['password'])
exceptions=ModuleType('core.exceptions')
exceptions.ServiceUnavailableError=type('ServiceUnavailableError',(RuntimeError,),{})
sys.modules['core.settings']=settings_module;sys.modules['core.exceptions']=exceptions
# Se fuerza una conexión rechazada localmente; el segundo endpoint es el proxy real del HP.
os.environ['DB_ENDPOINTS']='127.0.0.1:1,100.112.196.81:4006'
spec=importlib.util.spec_from_file_location('ha_python',Path(__file__).with_name('database.py'))
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
database=module.Database();started=time.monotonic()
try:
    connection=database.connect();cursor=connection.cursor()
    cursor.execute('SELECT @@server_id,@@read_only');writer=cursor.fetchone()
    connection.rollback();connection.start_transaction()
    marker='ha_python_'+os.urandom(8).hex()
    cursor.execute('INSERT INTO example(ExampleName,ExampleCode) VALUES(%s,%s)',(marker,'HA'))
    cursor.execute('SELECT COUNT(*) FROM example WHERE ExampleName=%s',(marker,))
    if cursor.fetchone()[0]!=1:raise RuntimeError('No se verificó la escritura de Python')
    connection.rollback()
    cursor.execute('SELECT COUNT(*) FROM example WHERE ExampleName=%s',(marker,))
    if cursor.fetchone()[0]!=0:raise RuntimeError('La transacción Python no se revirtió')
    cursor.close()
    print(json.dumps({'Status':'APROBADO','Writer':writer,'FirstEndpointUnavailable':True,'WriteReadRollback':True,'Seconds':round(time.monotonic()-started,3)}))
finally:database.close()
