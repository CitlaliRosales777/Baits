"""Aplica la migración aditiva de favoritos en el primario observado, sin reiniciar servicios."""
import importlib.util
from pathlib import Path

root=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('backup',root/'continuidad/respaldo-externo.py')
backup=importlib.util.module_from_spec(spec)
spec.loader.exec_module(backup)
script=Path(__file__).with_name('07-bienestar-favoritos.js').read_text(encoding='utf-8')
# La cuenta administradora se obtiene del entorno privado remoto; no se pasan claves por argumentos.
prefix="const h=db.getSiblingDB('admin').runCommand({hello:1});const conn=h.isWritablePrimary?c:new Mongo('mongodb://'+encodeURIComponent(process.env.MONGO_ADMIN_USER)+':'+encodeURIComponent(process.env.MONGO_ADMIN_PASS)+'@'+h.primary+'/?authSource=admin&directConnection=true');"
script=script.replace("db.getSiblingDB('moodsitto')","conn.getDB('moodsitto')")
result=backup.mongo_eval(prefix+script)
if 'FAVORITOS_COLLECTION_AND_MINIMAL_PERMISSIONS_READY' not in result:
    raise RuntimeError('No se confirmó la migración de favoritos')
print('Colección, índice y permisos de favoritos confirmados sin reinicios.')
preferencias=Path(__file__).with_name('09-preferencia-tratamiento.js').read_text(encoding='utf-8').replace("db.getSiblingDB('moodsitto')","conn.getDB('moodsitto')")
result=backup.mongo_eval(prefix+preferencias)
if 'TRATAMIENTO_COLLECTION_AND_PERMISSIONS_READY' not in result:raise RuntimeError('No se confirmó la preferencia de trato')
print('Preferencia de trato preparada sin reinicios.')
