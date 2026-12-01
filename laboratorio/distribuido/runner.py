"""Laboratorio real en laptop y VPS. Ninguna operación apunta a contenedores operativos.

Invocar mediante ejecutar.ps1: recibe secreto DPAPI por stdin y escribe evidencia saneada.
Cada prueba es idempotente dentro de sus propias bases y verifica el almacenamiento físico.
"""
import contextlib
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import socket
import subprocess
import sys
import time
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parent
SSH = ['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=8', '-o', 'ServerAliveInterval=3', '-o', 'ServerAliveCountMax=2']
TARGET = 'root@100.94.145.63'
LABEL = 'moodsitto.distribuido=v1'
IMAGE = 'mariadb:11.8.6'
NODES = {'laptop': ('moodsitto-lab-shard-laptop', False, 3306), 'vps': ('moodsitto-lab-shard-vps', True, 3306), 'coord': ('moodsitto-lab-coord', True, 13373)}
DB = 'moodsitto_dist_lab'


class Lab:
    def __init__(self, password):
        if not re.fullmatch('[0-9a-f]{64}', password):
            raise ValueError('Credencial de laboratorio inválida')
        self.password = password
        self.results = []

    def clean(self, text):
        return str(text).replace(self.password, '[OCULTO]')

    def command(self, args, data=None, timeout=45, remote=False, allow=False, env=None):
        if remote:
            args = SSH + [TARGET, ' '.join(shlex.quote(a) for a in args)]
        try:
            # Binario evita que Windows convierta LF en CRLF dentro de scripts Bash enviados por SSH.
            result = subprocess.run(args, input=data.encode('utf-8') if data is not None else None, capture_output=True, timeout=timeout, env=env)
            result.stdout = result.stdout.decode('utf-8', errors='replace').replace('\r\n', '\n')
            result.stderr = result.stderr.decode('utf-8', errors='replace').replace('\r\n', '\n')
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError('Tiempo agotado al consultar el laboratorio aislado') from exc
        if result.returncode and not allow:
            raise RuntimeError(self.clean(result.stderr or result.stdout)[-3500:])
        return result

    def remote(self, script, **kw):
        return self.command(['bash', '-s'], data=script, remote=True, **kw)

    def docker(self, args, remote=False, **kw):
        return self.command(['docker'] + args, remote=remote, **kw)

    def ownership(self, node):
        name, remote, _ = NODES[node]
        result = self.docker(['inspect', '--format', '{{index .Config.Labels "moodsitto.distribuido"}}', name], remote, allow=True)
        if result.returncode:
            raise RuntimeError('Contenedor de laboratorio ausente: ' + name)
        if result.stdout.strip() != 'v1':
            raise RuntimeError('Se rechazó un contenedor sin la etiqueta de propiedad: ' + name)

    def sql(self, node, statement, allow=False, database=DB, timeout=35):
        self.ownership(node)
        name, remote, port = NODES[node]
        args = ['docker', 'exec', '-i', '--env', 'MYSQL_PWD', name, 'mariadb', '--connect-timeout=4', '--batch', '--skip-column-names', '--protocol=TCP', '-h127.0.0.1', '-uroot', '-P', str(port)]
        if database:
            args.append(database)
        if remote:
            # El secreto no aparece en argv, registros de consultas ni evidencias.
            script = 'export MYSQL_PWD=' + shlex.quote(self.password) + '\n' + ' '.join(shlex.quote(a) for a in args) + " <<'MOODSITTO_SQL'\n" + statement + '\nMOODSITTO_SQL\n'
            result = self.remote(script, allow=allow, timeout=timeout)
        else:
            result = self.command(args, data=statement, allow=allow, timeout=timeout, env={**os.environ, 'MYSQL_PWD': self.password})
        return result

    def value(self, node, sql):
        return self.sql(node, sql).stdout.strip()

    def check(self, category, title, action):
        started = time.monotonic()
        try:
            details = action()
            status = 'APROBADO'
        except Exception as exc:
            status, details = 'BLOQUEADO', self.clean(exc)
        self.results.append({'category': category, 'test': title, 'status': status, 'milliseconds': round((time.monotonic() - started) * 1000), 'details': self.clean(details)})

    def wait(self, node):
        for _ in range(45):
            result = self.sql(node, 'SELECT 1;', database=None, allow=True)
            if result.returncode == 0:
                return
            time.sleep(1)
        raise RuntimeError('MariaDB de laboratorio no quedó disponible: ' + node)

    def provision(self, node):
        name, remote, port = NODES[node]
        existing = self.docker(['inspect', name, '--format', '{{index .Config.Labels "moodsitto.distribuido"}}'], remote, allow=True)
        if existing.returncode == 0:
            self.ownership(node)
            self.docker(['start', name], remote)
            self.align_legacy_root(node)
            self.wait(node)
            return
        image = 'moodsitto-distribuido-coord:11.8.6' if node == 'coord' else IMAGE
        # Solo loopback. El acceso entre equipos se hace mediante túnel SSH cifrado.
        network = ['--network', 'host'] if node == 'coord' else ['-p', '127.0.0.1:' + ('13371' if node == 'laptop' else '13372') + ':3306']
        args = ['docker', 'run', '-d', '--name', name, '--label', LABEL, '--memory', '512m' if node == 'coord' else '256m', '--cpus', '0.5', '--restart', 'no', '--env', 'MARIADB_ROOT_PASSWORD'] + network + [image, '--port=' + str(port), '--bind-address=127.0.0.1' if node == 'coord' else '--bind-address=0.0.0.0', '--skip-log-bin', '--performance-schema=OFF', '--innodb-buffer-pool-size=64M', '--max-connections=25']
        if remote:
            self.remote('export MARIADB_ROOT_PASSWORD=' + shlex.quote(self.password) + '\n' + ' '.join(shlex.quote(a) for a in args), timeout=240)
        else:
            self.command(args, env={**os.environ, 'MARIADB_ROOT_PASSWORD': self.password}, timeout=240)
        self.wait(node)

    def align_legacy_root(self, node):
        """Migra solo contenedores propios creados antes de corregir CRLF por SSH."""
        result = self.sql(node, 'SELECT 1;', database=None, allow=True)
        if result.returncode == 0:
            return
        name, remote, port = NODES[node]
        if not remote or '1045' not in result.stderr:
            raise RuntimeError(self.clean(result.stderr))
        # Solo intenta la variante conocida de la misma credencial, nunca credenciales operativas.
        sql = f"ALTER USER 'root'@'localhost' IDENTIFIED BY '{self.password}'; ALTER USER 'root'@'%' IDENTIFIED BY '{self.password}';"
        args = ['docker','exec','-i','--env','MYSQL_PWD',name,'mariadb','--protocol=TCP','-h127.0.0.1','-uroot','-P',str(port)]
        script = 'export MYSQL_PWD=' + shlex.quote(self.password + '\r') + '\n' + ' '.join(shlex.quote(a) for a in args) + " <<'ROOT_LAB_SQL'\n" + sql + '\nROOT_LAB_SQL\n'
        self.remote(script)
        assert self.sql(node, 'SELECT 1;', database=None).stdout.strip() == '1', 'No se pudo confirmar la credencial del laboratorio'

    def setup(self):
        # Verifica recursos antes de descargar o iniciar instancias adicionales.
        memory = self.remote("awk '/MemAvailable/ {print $2}' /proc/meminfo").stdout.strip()
        if int(memory) < 1100000:
            raise RuntimeError('VPS con menos de 1.1 GB disponible; no se prepara el laboratorio.')
        self.docker(['pull', IMAGE], timeout=240)
        self.docker(['pull', IMAGE], True, timeout=240)
        self.docker(['build', '--tag', 'moodsitto-distribuido-coord:11.8.6', '-'], True, data=(ROOT / 'Dockerfile').read_text(encoding='utf-8'), timeout=300)
        for node in NODES:
            self.provision(node)
        for node in NODES:
            self.sql(node, f'CREATE DATABASE IF NOT EXISTS {DB};', database=None)
        for node in ('laptop', 'vps'):
            self.sql(node, f"CREATE USER IF NOT EXISTS lab_bridge@'%' IDENTIFIED BY '{self.password}'; GRANT SELECT,INSERT,UPDATE,DELETE ON {DB}.* TO lab_bridge@'%';")
            self.sql(node, 'CREATE TABLE IF NOT EXISTS horizontal(id INT PRIMARY KEY, alias VARCHAR(40)) ENGINE=InnoDB; CREATE TABLE IF NOT EXISTS identidad(id INT PRIMARY KEY, alias VARCHAR(40)) ENGINE=InnoDB; CREATE TABLE IF NOT EXISTS contacto(id INT PRIMARY KEY, correo VARCHAR(80)) ENGINE=InnoDB; CREATE TABLE IF NOT EXISTS transacciones(id INT PRIMARY KEY, valor INT) ENGINE=InnoDB; INSERT IGNORE INTO transacciones VALUES(1,0);')
        self.sql('coord', "INSTALL SONAME 'ha_spider';", allow=True)
        self.sql('coord', "INSTALL SONAME 'ha_federatedx';", allow=True)
        self.sql('coord', "INSTALL SONAME 'ha_connect';", allow=True)
        return self.inventory()

    def inventory(self):
        details = []
        for node in NODES:
            details.append(node + '\n' + self.value(node, 'SELECT @@hostname,@@server_id,VERSION(),@@version_compile_os; SHOW ENGINES; SHOW PLUGINS;'))
        return '\n'.join(details)

    @contextlib.contextmanager
    def tunnel(self):
        # Puerto reservado exclusivamente a este laboratorio; falla en vez de apropiarse de otro.
        process = subprocess.Popen(SSH + ['-o', 'ExitOnForwardFailure=yes', '-N', '-R', '127.0.0.1:13371:127.0.0.1:13371', TARGET], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            for _ in range(15):
                if process.poll() is not None:
                    raise RuntimeError('No se pudo abrir el túnel SSH aislado: ' + process.stderr.read().decode(errors='replace'))
                result = self.remote("timeout 2 bash -c 'echo > /dev/tcp/127.0.0.1/13371'", allow=True)
                if result.returncode == 0:
                    break
                time.sleep(.5)
            else:
                raise RuntimeError('El túnel no permite alcanzar el fragmento de la laptop')
            yield
        finally:
            process.terminate()
            process.wait(timeout=10)

    def definitions(self):
        self.sql('coord', f"CREATE OR REPLACE SERVER lab_laptop FOREIGN DATA WRAPPER mysql OPTIONS(HOST '127.0.0.1',DATABASE '{DB}',USER 'lab_bridge',PASSWORD '{self.password}',PORT 13371); CREATE OR REPLACE SERVER lab_vps FOREIGN DATA WRAPPER mysql OPTIONS(HOST '127.0.0.1',DATABASE '{DB}',USER 'lab_bridge',PASSWORD '{self.password}',PORT 13372);")
        for suffix, server in [('laptop','lab_laptop'), ('vps','lab_vps')]:
            for table, columns in [('horizontal','id INT PRIMARY KEY, alias VARCHAR(40)'), ('identidad','id INT PRIMARY KEY, alias VARCHAR(40)'), ('contacto','id INT PRIMARY KEY, correo VARCHAR(80)')]:
                self.sql('coord', f"CREATE TABLE IF NOT EXISTS {table}_{suffix}({columns}) ENGINE=FEDERATED CONNECTION='{server}/{table}';")

    def seed(self):
        self.sql('laptop', "DELETE FROM horizontal; INSERT INTO horizontal VALUES(1,'sintetica_1'),(2,'sintetica_2'); DELETE FROM identidad; INSERT INTO identidad VALUES(1,'sintetica_1'),(2,'sintetica_2');")
        self.sql('vps', "DELETE FROM horizontal; INSERT INTO horizontal VALUES(1001,'sintetica_1001'),(1002,'sintetica_1002'); DELETE FROM contacto; INSERT INTO contacto VALUES(1,'p1@example.invalid'),(2,'p2@example.invalid');")

    def spider(self):
        assert self.value('coord', "SELECT SUPPORT FROM information_schema.ENGINES WHERE ENGINE='SPIDER';") == 'YES', 'Spider no está activo'
        self.sql('coord', "CREATE TABLE IF NOT EXISTS horizontal_spider(id INT NOT NULL,alias VARCHAR(40),PRIMARY KEY(id)) ENGINE=SPIDER COMMENT='wrapper \"mysql\", table \"horizontal\"' PARTITION BY RANGE(id) (PARTITION p_laptop VALUES LESS THAN(1000) COMMENT='srv \"lab_laptop\"', PARTITION p_vps VALUES LESS THAN MAXVALUE COMMENT='srv \"lab_vps\"');")
        self.sql('coord', "INSERT INTO horizontal_spider VALUES(101,'crud_laptop'),(1101,'crud_vps');")
        assert self.value('laptop', 'SELECT COUNT(*) FROM horizontal WHERE id=101;') == '1'
        assert self.value('vps', 'SELECT COUNT(*) FROM horizontal WHERE id=1101;') == '1'
        assert self.value('laptop', 'SELECT COUNT(*) FROM horizontal WHERE id=1101;') == '0'
        self.sql('coord', "UPDATE horizontal_spider SET alias='actualizado' WHERE id IN(101,1101);")
        assert self.value('vps', 'SELECT alias FROM horizontal WHERE id=1101;') == 'actualizado'
        rows = self.value('coord', 'SELECT * FROM horizontal_spider ORDER BY id;')
        self.sql('coord', 'DELETE FROM horizontal_spider WHERE id IN(101,1101);')
        assert self.value('coord', 'SELECT COUNT(*) FROM horizontal_spider;') == '4'
        return 'CRUD mediante Spider. id101 físico laptop; id1101 físico VPS. No es réplica.\n' + rows

    def federated(self):
        self.sql('coord', "INSERT INTO horizontal_vps VALUES(1201,'federated_sintetica'); UPDATE horizontal_vps SET alias='federated_actualizada' WHERE id=1201;")
        assert self.value('vps', 'SELECT alias FROM horizontal WHERE id=1201;') == 'federated_actualizada'
        result = self.value('coord', 'SELECT * FROM horizontal_vps ORDER BY id;')
        self.sql('coord', 'DELETE FROM horizontal_vps WHERE id=1201;')
        assert self.value('vps', 'SELECT COUNT(*) FROM horizontal WHERE id=1201;') == '0'
        return 'CRUD remoto real: tabla FEDERATED del coordinador, almacenamiento InnoDB en VPS.\n' + result

    def fragmentation(self):
        self.sql('coord', "CREATE TABLE IF NOT EXISTS local_fuente(id INT PRIMARY KEY,alias VARCHAR(40),correo VARCHAR(80)) ENGINE=InnoDB; DELETE FROM local_fuente; INSERT INTO local_fuente VALUES(1,'uno','uno@example.invalid'),(2,'dos','dos@example.invalid'); CREATE OR REPLACE TABLE local_h1 AS SELECT * FROM local_fuente WHERE id=1; CREATE OR REPLACE TABLE local_h2 AS SELECT * FROM local_fuente WHERE id=2; CREATE OR REPLACE TABLE local_v1 AS SELECT id,alias FROM local_fuente; CREATE OR REPLACE TABLE local_v2 AS SELECT id,correo FROM local_fuente;")
        checks = [
            ('horizontal local', 'SELECT COUNT(*),COUNT(DISTINCT id) FROM (SELECT * FROM local_h1 UNION ALL SELECT * FROM local_h2) u;', '2\t2'),
            ('vertical local', 'SELECT COUNT(*),COUNT(DISTINCT a.id) FROM local_v1 a JOIN local_v2 b USING(id);', '2\t2'),
            ('horizontal distribuida', 'SELECT COUNT(*),COUNT(DISTINCT id) FROM (SELECT * FROM horizontal_laptop UNION ALL SELECT * FROM horizontal_vps) u;', '4\t4'),
            ('vertical distribuida', 'SELECT COUNT(*),COUNT(DISTINCT i.id) FROM identidad_laptop i JOIN contacto_vps c USING(id);', '2\t2')]
        out = []
        for name, query, expected in checks:
            value = self.value('coord', query)
            assert value == expected, name + ': ' + value
            out.append(name + ': filas e identificadores únicos = ' + value)
        out += ['laptop física\n' + self.value('laptop', 'SELECT * FROM horizontal ORDER BY id; SELECT * FROM identidad ORDER BY id;'), 'VPS físico\n' + self.value('vps', 'SELECT * FROM horizontal ORDER BY id; SELECT * FROM contacto ORDER BY id;')]
        return '\n'.join(out)

    def connect(self):
        """CONNECT real dentro de MariaDB: tabla remota y archivo CSV local aislado."""
        active = self.value('coord', "SELECT SUPPORT FROM information_schema.ENGINES WHERE ENGINE='CONNECT';")
        if active != 'YES':
            self.ownership('coord')
            # Paquete de la misma versión del servidor; jamás actualiza la instancia operativa.
            install = """set -eu
version=$(dpkg-query -W -f='${Version}' mariadb-server)
apt-get update >/dev/null
apt-get install -y --no-install-recommends "mariadb-plugin-connect=$version"
"""
            self.docker(['exec','-i','-u','0',NODES['coord'][0],'bash','-s'], True, data=install, timeout=300)
            self.sql('coord', "INSTALL SONAME 'ha_connect';")
        assert self.value('coord', "SELECT SUPPORT FROM information_schema.ENGINES WHERE ENGINE='CONNECT';") == 'YES', 'CONNECT no pudo cargarse'
        uri = f'mysql://lab_bridge:{self.password}@127.0.0.1:13372/{DB}/horizontal'
        self.sql('coord', f"CREATE TABLE IF NOT EXISTS connect_vps(id INT NOT NULL,alias VARCHAR(40)) ENGINE=CONNECT TABLE_TYPE=MYSQL CONNECTION='{uri}';")
        self.sql('coord', "INSERT INTO connect_vps VALUES(1301,'connect_sintetica'); UPDATE connect_vps SET alias='connect_actualizada' WHERE id=1301;")
        assert self.value('vps', 'SELECT alias FROM horizontal WHERE id=1301;') == 'connect_actualizada'
        remote_rows = self.value('coord','SELECT * FROM connect_vps ORDER BY id;')
        self.sql('coord','DELETE FROM connect_vps WHERE id=1301;')
        assert self.value('vps','SELECT COUNT(*) FROM horizontal WHERE id=1301;') == '0'
        self.sql('coord', "CREATE TABLE IF NOT EXISTS connect_csv(id INT,alias VARCHAR(40)) ENGINE=CONNECT TABLE_TYPE=CSV; DELETE FROM connect_csv; INSERT INTO connect_csv VALUES(1,'archivo_uno'),(2,'archivo_dos');")
        assert self.value('coord','SELECT COUNT(*) FROM connect_csv;') == '2'
        # Verificación del archivo real, no una tabla InnoDB presentada como CSV.
        file_rows = self.docker(['exec',NODES['coord'][0],'sh','-c',f"find /var/lib/mysql/{DB} -maxdepth 1 -type f -name 'connect_csv.*' ! -name '*.frm' -exec head -n 5 {{}} \\;"], True).stdout
        assert 'archivo_uno' in file_rows and 'archivo_dos' in file_rows, 'No se encontró el contenido físico del CSV'
        return 'CONNECT ACTIVE. CRUD remoto MYSQL verificado directamente en VPS. CSV físico en el coordinador, 2 filas.\n' + remote_rows + '\nArchivo CSV:\n' + file_rows

    def partitioning(self):
        self.sql('coord', 'CREATE TABLE IF NOT EXISTS particion_rango(id INT PRIMARY KEY) ENGINE=InnoDB PARTITION BY RANGE(id)(PARTITION p_bajo VALUES LESS THAN(1000),PARTITION p_alto VALUES LESS THAN MAXVALUE); CREATE TABLE IF NOT EXISTS particion_hash(id INT PRIMARY KEY) ENGINE=InnoDB PARTITION BY HASH(id) PARTITIONS 2; DELETE FROM particion_rango; DELETE FROM particion_hash; INSERT INTO particion_rango VALUES(1),(2),(1001),(1002); INSERT INTO particion_hash SELECT * FROM particion_rango;')
        assert self.value('coord','SELECT COUNT(*) FROM particion_rango PARTITION(p_bajo);') == '2'
        assert self.value('coord','SELECT COUNT(*) FROM particion_rango PARTITION(p_alto);') == '2'
        assert self.value('coord','SELECT COUNT(*),COUNT(DISTINCT id) FROM particion_hash;') == '4\t4'
        return 'Particionamiento LOCAL InnoDB, no distribución física. RANGE 2/2; HASH 4 filas únicas.\n' + self.value('coord', f"SELECT TABLE_NAME,PARTITION_NAME,PARTITION_METHOD FROM information_schema.PARTITIONS WHERE TABLE_SCHEMA='{DB}' AND TABLE_NAME IN('particion_rango','particion_hash') ORDER BY TABLE_NAME,PARTITION_ORDINAL_POSITION;")

    def heterogeneous(self, source):
        """Integración real de MariaDB y MongoDB por aplicación; sin transacción entre motores."""
        if not isinstance(source, dict) or source.get('motor') != 'MongoDB' or source.get('replicaSet') != 'rsMoodsitto':
            raise RuntimeError('MongoDB no confirmó una lectura autenticada del catálogo del replica set real.')
        cards = source.get('cartas', [])[:2]
        if len(cards) != 2 or any(not re.fullmatch('[a-z0-9-]{1,80}', card.get('codigo', '')) for card in cards):
            raise RuntimeError('El catálogo no devolvió dos referencias válidas para la reconstrucción.')
        self.sql('coord', 'CREATE TABLE IF NOT EXISTS referencias_mongo(codigo VARCHAR(80) PRIMARY KEY,alias VARCHAR(40)) ENGINE=InnoDB; DELETE FROM referencias_mongo;')
        for index, card in enumerate(cards):
            self.sql('coord', f"INSERT INTO referencias_mongo VALUES('{card['codigo']}','referencia_sintetica_{index + 1}');")
        rows = self.value('coord','SELECT codigo,alias FROM referencias_mongo ORDER BY codigo;').splitlines()
        names = {card['codigo']: card['nombre'] for card in cards}
        joined = []
        for row in rows:
            code, alias = row.split('\t')
            if code not in names:
                raise RuntimeError('Referencia SQL sin correspondencia en MongoDB')
            joined.append({'codigo':code,'referenciaSQL':alias,'nombreMongo':names[code]})
        assert len(joined) == 2, 'La reconstrucción heterogénea está incompleta'
        return 'MariaDB + MongoDB reales. JOIN de aplicación por código de catálogo; MongoDB solo lectura. No es JOIN SQL entre motores ni transacción distribuida.\n' + json.dumps({'mongoOrigen':source['origen'],'mongoPrimary':source.get('primary'),'mongoObservedAt':source.get('observedAt'),'sqlOrigen':DB + '.referencias_mongo','reconstruccion':joined},ensure_ascii=False)

    def additional(self):
        active = self.value('coord', "SELECT GROUP_CONCAT(PLUGIN_NAME ORDER BY PLUGIN_NAME) FROM information_schema.PLUGINS WHERE PLUGIN_NAME IN('SPIDER','FEDERATED','CONNECT') AND PLUGIN_STATUS='ACTIVE';")
        assert active == 'CONNECT,FEDERATED,SPIDER', 'No están activos todos los plugins MariaDB del laboratorio: ' + active
        return 'Arquitectura MariaDB y MongoDB. Plugins activos comprobados: ' + active + '. SQL Server y Durus quedan fuera del alcance de motores elegido; no son pendientes ni bloqueos.'

    def outage(self):
        name = NODES['vps'][0]
        self.ownership('vps')
        # Watchdog remoto restaura solo el contenedor sintético aunque se corte el cliente.
        watchdog = self.remote("nohup sh -c 'sleep 45; docker start moodsitto-lab-shard-vps' >/dev/null 2>&1 </dev/null & echo $!").stdout.strip()
        details = []
        try:
            self.docker(['stop', '--time', '5', name], True)
            for table in ('horizontal_vps', 'horizontal_spider'):
                started = time.monotonic()
                result = self.sql('coord', 'SET SESSION max_statement_time=6; SELECT * FROM ' + table + ';', allow=True, timeout=15)
                assert result.returncode != 0, 'Se devolvió éxito con un fragmento indisponible: ' + table
                details.append(f'{table}: error observado en {round((time.monotonic()-started)*1000)} ms: ' + self.clean(result.stderr)[-600:])
        finally:
            self.docker(['start', name], True)
            self.wait('vps')
            # Cancelar el watchdog ya innecesario evita interferir con una prueba posterior.
            if watchdog.isdigit():
                self.remote(f"if ps -p {watchdog} -o args= | grep -F 'docker start moodsitto-lab-shard-vps' >/dev/null; then kill {watchdog}; fi", allow=True)
        assert self.value('coord','SELECT COUNT(*) FROM horizontal_spider;') == '4'
        details.append('Recuperación verificada: Spider vuelve a leer las cuatro filas. No se detuvo ningún servicio operativo.')
        return '\n'.join(details)

    def transactions(self):
        # Dos participantes físicos InnoDB; protocolo de laboratorio, no gestor 2PC de producción.
        details = []
        for commit in (True, False, None):
            xid = 'moodsitto_lab_' + os.urandom(6).hex()
            prepared = []
            before = self.value('laptop','SELECT valor FROM transacciones WHERE id=1;')
            assert before == self.value('vps','SELECT valor FROM transacciones WHERE id=1;'), 'Los participantes no parten del mismo valor'
            try:
                for node in ('laptop','vps'):
                    self.sql(node, f"XA START '{xid}'; UPDATE transacciones SET valor=valor+1 WHERE id=1; XA END '{xid}'; XA PREPARE '{xid}';")
                    prepared.append(node)
                    recovery = self.value(node, 'XA RECOVER;')
                    assert xid in recovery, 'Transacción preparada no recuperable: ' + node
                    details.append(node + ': XA PREPARE y XA RECOVER confirmados')
                if commit is None:
                    # Recuperación real de un participante reiniciado con XA pendiente.
                    self.ownership('vps')
                    try:
                        self.docker(['restart', '--time', '5', NODES['vps'][0]], True)
                    finally:
                        self.docker(['start', NODES['vps'][0]], True)
                        self.wait('vps')
                    for node in prepared:
                        assert xid in self.value(node, 'XA RECOVER;'), 'La transacción preparada no sobrevivió al reinicio'
                    details.append('Participante VPS reiniciado; XA RECOVER volvió a localizar la transacción preparada antes de decidir ROLLBACK.')
                decision = 'COMMIT' if commit else 'ROLLBACK'
                for node in list(prepared):
                    self.sql(node, f"XA {decision} '{xid}';")
                    prepared.remove(node)
                a = self.value('laptop','SELECT valor FROM transacciones WHERE id=1;')
                b = self.value('vps','SELECT valor FROM transacciones WHERE id=1;')
                assert a == b, 'Decisiones diferentes entre participantes'
                assert int(a) == int(before) + (1 if commit else 0), 'COMMIT/ROLLBACK no produjo el valor esperado'
                details.append(decision + ' coordinado: valor laptop/VPS ' + a + '/' + b)
            finally:
                for node in prepared:
                    self.sql(node, f"XA ROLLBACK '{xid}';", allow=True)
        return '\n'.join(details)

    def restore(self):
        self.ownership('laptop')
        env = {**os.environ, 'MYSQL_PWD': self.password}
        dump = self.command(['docker','exec','--env','MYSQL_PWD',NODES['laptop'][0],'mariadb-dump','-uroot','--skip-lock-tables',DB,'horizontal'], env=env).stdout
        self.sql('vps', 'CREATE DATABASE IF NOT EXISTS moodsitto_dist_restore;', database=None)
        self.sql('vps', dump, database='moodsitto_dist_restore')
        source = self.value('laptop','SELECT * FROM horizontal ORDER BY id;')
        target = self.sql('vps','SELECT * FROM horizontal ORDER BY id;',database='moodsitto_dist_restore').stdout.strip()
        assert source == target, 'La restauración no coincide con el origen'
        return 'Respaldo de tabla sintética en laptop y restauración/migración a VPS. Filas verificadas: 2. SHA256 del dump: ' + hashlib.sha256(dump.encode()).hexdigest()


def main():
    if sys.flags.optimize:
        raise RuntimeError('No ejecutar las comprobaciones con Python -O ni PYTHONOPTIMIZE: se requieren todas las aserciones.')
    payload = json.load(sys.stdin)
    lab = Lab(payload['password'])
    action = payload['action']
    start = datetime.now(timezone.utc).isoformat()
    if action == 'Preparar':
        lab.check('Preparacion','Preparación aislada e inventario',lab.setup)
    elif action == 'Inventario':
        lab.check('Inventario','Versiones, SHOW ENGINES y SHOW PLUGINS',lab.inventory)
    elif action == 'Adicionales':
        lab.check('Adicionales','Plugins de la arquitectura elegida',lab.additional)
    else:
        try:
            with lab.tunnel():
                lab.definitions()
                lab.seed()
                methods = [('Spider',lab.spider),('FederatedX',lab.federated),('Connect',lab.connect),('Heterogeneo',lambda: lab.heterogeneous(payload.get('mongo'))),('Fragmentacion',lab.fragmentation),('Particionamiento',lab.partitioning),('Transacciones',lab.transactions),('Recuperacion',lab.restore)]
                if action in ('Consultas','Comparacion'):
                    methods = [('Spider',lab.spider),('FederatedX',lab.federated),('Fragmentacion',lab.fragmentation)]
                else:
                    methods = [(name,fn) for name,fn in methods if action == 'Todo' or action == name]
                for name, method in methods:
                    lab.check(name,name,method)
                if action == 'Comparacion':
                    passed = all(item['status'] == 'APROBADO' for item in lab.results)
                    timings = '; '.join(f"{item['category']}: {item['milliseconds']} ms" for item in lab.results)
                    lab.results.append({'category':'Comparacion','test':'Comparación funcional de acceso remoto y fragmentación','status':'APROBADO' if passed else 'BLOQUEADO','milliseconds':0,'details':'CRUD Spider y FederatedX y reconstrucción se comparan en los mismos hosts. Duraciones del recorrido, no un benchmark de rendimiento: ' + timings + '. Spider enruta fragmentos; FederatedX referencia tablas remotas sin duplicarlas. GTID mantiene copias de transacciones: se verifica por separado en la categoría de replicación SQL del panel; esta acción no prueba GTID ni failover.'})
                if action in ('Todo','Spider','FederatedX'):
                    # Spider debe existir antes de probar la pérdida de un fragmento.
                    if lab.value('coord', "SELECT COUNT(*) FROM information_schema.TABLES WHERE TABLE_SCHEMA='moodsitto_dist_lab' AND TABLE_NAME='horizontal_spider';") == '1':
                        lab.check('Caida','Pérdida y recuperación del fragmento VPS',lab.outage)
        except Exception as exc:
            lab.results.append({'category':action,'test':'Acceso al laboratorio','status':'BLOQUEADO','milliseconds':0,'details':lab.clean(exc)})
    try:
        identity = lab.remote('hostname', allow=True).stdout.strip()
    except RuntimeError:
        identity = ''  # El reporte debe sobrevivir a una desconexión ocurrida al cerrar.
    report = {'startedAt':start,'endedAt':datetime.now(timezone.utc).isoformat(),'source':socket.gethostname(),'action':action,'physicalHosts':[socket.gethostname() + ' / Docker local', (identity or 'Identidad remota no verificada') + ' / 100.94.145.63'],'transport':'Túnel SSH reverse en loopback sobre Tailscale; sin publicar puertos DB externos','operationalDatabasesModified':False,'results':lab.results}
    evidence = ROOT / 'evidencias'
    evidence.mkdir(exist_ok=True)
    filename = evidence / (datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-' + action + '.json')
    filename.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    report['evidence'] = str(filename)
    # ASCII en stdout evita corrupción entre Python, PowerShell 5.1 y Windows Forms.
    print(json.dumps(report,ensure_ascii=True))


if __name__ == '__main__':
    # Evita carreras entre dos consolas o dos ventanas que comparten el mismo laboratorio.
    private = ROOT / '.privado'
    private.mkdir(exist_ok=True)
    with (private / 'ejecucion.lock').open('a+b') as lock:
        lock.seek(0)
        if os.name == 'nt':
            import msvcrt
            try:
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            except OSError:
                raise SystemExit('Otra prueba distribuida sigue en ejecución; espera su resultado.')
        else:
            import fcntl
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        main()
