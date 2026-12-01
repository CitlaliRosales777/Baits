"""Copias SQL/MongoDB cifradas en otro equipo y ensayo en espacios temporales.

No escribe respaldos en claro. La clave llega por stdin desde DPAPI y nunca se exporta.
Son copias lógicas por motor: no representan un snapshot atómico SQL/MongoDB.
"""
import base64
import hashlib
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import uuid
from datetime import datetime, timezone
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

MAGIC = b'MOODSITTO-GCM-v1\0'
SSH = ['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=8',
       '-o', 'ServerAliveInterval=5', '-o', 'ServerAliveCountMax=3', 'root@100.94.145.63']
SQL_AUTH = 'export MYSQL_PWD="$(cat "$MARIADB_ROOT_PASSWORD_FILE")"; '
MONGO_AUTH = '''set -e; set -a; source /root/.moodsitto-secrets.env; set +a; umask 077;
MOODSITTO_MONGO_CONFIG=$(mktemp /tmp/moodsitto-mongo.XXXXXX); export MOODSITTO_MONGO_CONFIG;
trap 'rm -f -- "$MOODSITTO_MONGO_CONFIG"' EXIT;
python3 -c 'import os,json; open(os.environ["MOODSITTO_MONGO_CONFIG"],"w").write("password: "+json.dumps(os.environ["MONGO_ADMIN_PASS"])+"\\n")';
'''
MONGO_ARGS = '--config "$MOODSITTO_MONGO_CONFIG" --host 127.0.0.1 -u "$MONGO_ADMIN_USER" --authenticationDatabase admin'


def remote(command, data=None):
    # Solo devuelve datos al proceso; ni comandos con claves ni dumps se imprimen.
    result = subprocess.run(SSH + [command], input=data, capture_output=True, timeout=180)
    if result.returncode:
        raise RuntimeError('Operación remota de continuidad falló, código ' + str(result.returncode))
    if len(result.stdout) > 256 * 1024 * 1024:
        raise RuntimeError('El respaldo supera el límite de 256 MiB del ensayo en memoria.')
    return result.stdout


def sql(query, database=None, data=None, dump=False, headers=False):
    args = ['mariadb-dump', '--single-transaction', '--skip-comments', '--skip-dump-date',
            '--routines', '--triggers', '-uroot', database] if dump else [
            'mariadb', '-uroot', '--batch', '--skip-column-names',
            '--init-command=SET SESSION sql_log_bin=0']
    if not dump:
        if headers:
            args.remove('--skip-column-names')
        if database:
            args.append(database)
        if query is not None:
            args += ['-e', query]
    command = 'docker exec -i moodsitto-mariadb-vps sh -c ' + shlex.quote(SQL_AUTH + 'exec ' + shlex.join(args))
    return remote(command, data)


def sql_counts(database):
    names = sql(f"SELECT table_name FROM information_schema.tables WHERE table_schema='{database}' AND table_type='BASE TABLE' ORDER BY table_name;").decode().splitlines()
    if not names:
        return {}
    # Una sola conexión obtiene todos los conteos, sin devolver registros privados.
    queries = ["SELECT '" + name.replace("'", "''") + "',COUNT(*) FROM `" + name.replace('`', '``') + '`' for name in names]
    rows = sql(' UNION ALL '.join(queries) + ';', database).decode().splitlines()
    return {row.split('\t')[0]: int(row.split('\t')[1]) for row in rows}


def mongo_eval(code, database='moodsitto'):
    # mongosh usa el entorno; Database Tools usa un archivo temporal 0600. Ninguno recibe -p.
    prefix="const c=new Mongo('mongodb://'+encodeURIComponent(process.env.MONGO_ADMIN_USER)+':'+encodeURIComponent(process.env.MONGO_ADMIN_PASS)+'@127.0.0.1:27017/?authSource=admin&directConnection=true&readPreference=secondaryPreferred');const db=c.getDB("+json.dumps(database)+");"
    command = 'set -a; source /root/.moodsitto-secrets.env; mongosh --quiet --nodb --eval ' + shlex.quote(prefix+code)
    return remote(command).decode().strip()


def mongo_counts(database='moodsitto'):
    return json.loads(mongo_eval('print(JSON.stringify(Object.fromEntries(db.getCollectionNames().sort().map(n=>[n,db.getCollection(n).countDocuments({})]))))', database))


def seal(key, plain):
    nonce = os.urandom(12)
    return MAGIC + nonce + AESGCM(key).encrypt(nonce, plain, MAGIC)


def unseal(key, blob):
    if not blob.startswith(MAGIC):
        raise ValueError('Formato de copia inválido')
    offset = len(MAGIC)
    # GCM autentica todo el archivo antes de devolver bytes para restauración.
    return AESGCM(key).decrypt(blob[offset:offset+12], blob[offset+12:], MAGIC)


def escrow_key(key):
    """Custodia en otra máquina: SSH, directorio 0700 y archivo 0600 del usuario HP."""
    code = '''import os,sys
from pathlib import Path
key=sys.stdin.buffer.read()
if len(key)!=32: raise SystemExit(2)
folder=Path.home()/'.local/share/moodsitto-continuidad'
folder.mkdir(parents=True,exist_ok=True,mode=0o700)
folder.chmod(0o700)
path=folder/'aes256-laptop.key'
try:
 fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
except FileExistsError:
 if path.is_symlink() or path.read_bytes()!=key: raise SystemExit(3)
else:
 with os.fdopen(fd,'wb') as target: target.write(key)
path.chmod(0o600)
print('CUSTODIA_OK')
'''
    args = SSH[:-1] + ['fredy@100.112.196.81', 'python3 -c ' + shlex.quote(code)]
    result = subprocess.run(args, input=key, capture_output=True, timeout=20)
    if result.returncode or result.stdout.strip() != b'CUSTODIA_OK':
        raise RuntimeError('No se pudo confirmar la custodia independiente en HP; no se reemplaza una clave distinta')


def run(request):
    key = base64.b64decode(request['key'], validate=True)
    if len(key) != 32:
        raise ValueError('Clave AES-256 inválida')
    # La ausencia del HP no debe impedir respaldar los motores accesibles del VPS.
    try:
        escrow_key(key)
        escrow_status = 'APROBADO'
    except (RuntimeError, subprocess.TimeoutExpired):
        escrow_status = 'PENDIENTE'
    folder = Path(request['folder'])
    folder.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    results = []
    for engine, database in [('MariaDB', 'moodsitto'), ('MariaDB', 'apicore'), ('MongoDB', 'moodsitto')]:
        temporary = 'moodsitto_dr_' + uuid.uuid4().hex
        if request.get('existing'):
            candidates = sorted(folder.glob(f'*-{engine}-{database}.aesgcm'))
            if not candidates:
                raise RuntimeError('Falta una copia externa del motor solicitado')
            path = candidates[-1]
            encrypted = path.read_bytes()
        else:
            counts = sql_counts(database) if engine == 'MariaDB' else mongo_counts()
            plain = sql(None, database, dump=True) if engine == 'MariaDB' else remote(
                MONGO_AUTH + 'mongodump ' + MONGO_ARGS + ' --readPreference=secondaryPreferred --db moodsitto --archive --gzip')
            if not plain:
                raise RuntimeError('El motor devolvió un respaldo vacío')
            # El manifiesto queda autenticado junto a los datos, no en un archivo modificable aparte.
            package = json.dumps({'engine': engine, 'database': database, 'counts': counts,
                                  'dump': base64.b64encode(plain).decode('ascii')}).encode()
            path = folder / f'{stamp}-{engine}-{database}.aesgcm'
            encrypted = seal(key, package)
            part = path.with_suffix('.partial')
            part.write_bytes(encrypted)
            part.replace(path)
        package = json.loads(unseal(key, path.read_bytes()))
        if package['engine'] != engine or package['database'] != database:
            raise RuntimeError('El manifiesto no corresponde al motor y esquema esperado')
        restored = base64.b64decode(package['dump'], validate=True)
        counts = package['counts']
        created = False
        try:
            if engine == 'MariaDB':
                # Prefijo y UUID propios; no reutiliza ni borra un esquema existente.
                sql(f'CREATE DATABASE `{temporary}`;')
                created = True
                sql(None, temporary, data=restored)
                recovered = sql_counts(temporary)
            else:
                if mongo_eval('print(db.getCollectionNames().length)', temporary) != '0':
                    raise RuntimeError('El espacio temporal ya existe')
                created = True
                command = MONGO_AUTH + 'mongorestore ' + MONGO_ARGS + ' --archive --gzip --nsInclude=' + shlex.quote('moodsitto.*') + ' --nsFrom=' + shlex.quote('moodsitto.*') + ' --nsTo=' + shlex.quote(temporary + '.*')
                remote(command, restored)
                recovered = mongo_counts(temporary)
            if counts != recovered:
                raise RuntimeError('Los conteos cambiaron durante el respaldo o la restauración')
            results.append({'Engine': engine, 'Database': database, 'Status': 'APROBADO',
                            'Objects': len(counts), 'Records': sum(counts.values()),
                            'EncryptedFile': path.name,
                            'CiphertextSha256': hashlib.sha256(encrypted).hexdigest(),
                            'EncryptedBytes': len(encrypted), 'RestoredCountsMatch': True})
        finally:
            if created and engine == 'MariaDB':
                sql(f'DROP DATABASE IF EXISTS `{temporary}`;')
            elif created:
                mongo_eval('if(!db.dropDatabase().ok) quit(1)', temporary)
    return {'ObservedAtUtc': datetime.now(timezone.utc).isoformat(), 'Source': 'VPS / 100.94.145.63',
            'Destination': os.environ.get('COMPUTERNAME', 'Windows local'), 'Encryption': 'AES-256-GCM',
            'Mode': 'RestoreExisting' if request.get('existing') else 'BackupAndRestore',
            'KeyProtection': 'Windows DPAPI / CurrentUser', 'PlaintextOnDisk': False,
            'KeyEscrow': 'HP: archivo privado 0600, directorio 0700; no se modifican runners',
            'KeyEscrowStatus': escrow_status,
            'Scope': 'Copias lógicas por motor; sin snapshot atómico entre motores ni recuperación puntual por oplog',
            'Results': results}


if __name__ == '__main__':
    try:
        request = json.load(sys.stdin)
        folder = Path(request['folder'])
        folder.mkdir(parents=True, exist_ok=True)
        # Impide que un recorrido manual se superponga al programado.
        with (folder / 'ejecucion.lock').open('a+b') as lock:
            if os.name == 'nt':
                import msvcrt
                lock.seek(0)
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            report = run(request)
        print(json.dumps(report, ensure_ascii=True, indent=2))
    except Exception as exc:
        # No copia stderr de motores: puede contener SQL o información privada.
        print(json.dumps({'Status': 'BLOQUEADO', 'ErrorType': type(exc).__name__,
                          'Summary': 'No se completó el respaldo y su restauración. Conservar las copias cifradas para diagnóstico.'}))
        sys.exit(1)
