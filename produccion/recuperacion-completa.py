"""Recuperación desde copias cifradas en servicios nuevos, aislados de la red operativa.

La preparación es la única fase que consulta los originales. Recover usa solo el archivo
guardado, imágenes locales y credenciales incluidas en el paquete autenticado.
"""
import base64
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import time
import configparser
import io
from datetime import datetime, timezone

ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('backup',ROOT.parent/'continuidad/respaldo-externo.py')
backup=importlib.util.module_from_spec(spec);spec.loader.exec_module(backup)
SQL_IMAGE='mariadb@sha256:78a5047d3ba33975f183f183c2464cc7f1eab13ec8667e57cc9a5821d6da7577'
MONGO_IMAGE='mongo@sha256:479e85ced54ffb8a40dade1dcde2da2a9ae858515b9415e9cc54bfb8f0575d01'
PREFIX='moodsitto-dr-full'
LABEL='moodsitto.dr=full-v1'
PROXY_IMAGE='mariadb/maxscale@sha256:166f6e0b95f318cdc82eeddf516557a96b2ed06768f2ff2d49a0874503503020'


def command(args,data=None,env=None,timeout=90):
    result=subprocess.run(args,input=data,capture_output=True,timeout=timeout,env=env)
    if result.returncode:
        codes=re.findall(rb'(?:ERROR|Error) [0-9]+',result.stderr)
        raise RuntimeError('Falló '+args[0]+' en el ensayo aislado (código '+str(result.returncode)+'); '+','.join(x.decode() for x in codes))
    return result.stdout


def docker(args,**kwargs):
    return command(['docker']+args,**kwargs)


def data_dump(database):
    args=['mariadb-dump','-uroot','--no-create-info','--skip-comments','--skip-dump-date','--skip-extended-insert','--skip-add-locks','--order-by-primary','--hex-blob','--skip-triggers',database]
    return backup.remote('docker exec moodsitto-mariadb-vps sh -c '+shlex.quote(backup.SQL_AUTH+'exec '+shlex.join(args)))


def fingerprint_js():
    # Incluye contenido BSON canónico, índices y validadores; solo salen hashes del motor.
    return '''const crypto=require('crypto'); const canon=v=>Array.isArray(v)?v.map(canon):(v&&typeof v==='object'?Object.fromEntries(Object.keys(v).sort().map(k=>[k,canon(v[k])])):v);const hash=v=>crypto.createHash('sha256').update(JSON.stringify(canon(JSON.parse(EJSON.stringify(v,{relaxed:false}))))).digest('hex');const r={};for(const n of db.getCollectionNames().sort()){const c=db.getCollection(n);const info=db.getCollectionInfos({name:n})[0];r[n]={count:c.countDocuments({}),documents:hash(c.find({}).sort({_id:1}).toArray()),indexes:hash(c.getIndexes().sort((a,b)=>a.name.localeCompare(b.name)).map(i=>{delete i.ns;i.key=Object.entries(i.key);return i})),options:hash(info.options)}}print(JSON.stringify(r))'''


def capture(request):
    key=base64.b64decode(request['key'])
    dumps={db:base64.b64encode(backup.sql(None,db,dump=True)).decode() for db in ['moodsitto','apicore']}
    hashes={db:hashlib.sha256(data_dump(db)).hexdigest() for db in dumps}
    mongo_fingerprint=json.loads(backup.mongo_eval(fingerprint_js()))
    archive=backup.remote(backup.MONGO_AUTH+'mongodump '+backup.MONGO_ARGS+' --readPreference=secondaryPreferred --oplog --archive --gzip')
    auth=json.loads(backup.remote("set -a; source /root/.moodsitto-secrets.env; python3 -c 'import os,json; print(json.dumps({\"user\":os.environ[\"MONGO_ADMIN_USER\"],\"password\":os.environ[\"MONGO_ADMIN_PASS\"]}))'").decode())
    mounts=json.loads(backup.remote("docker inspect --format '{{json .Mounts}}' moodsitto-maxscale"))
    config_path=next(m['Source'] for m in mounts if m['Destination']=='/etc/maxscale.cnf' and m['Type']=='bind')
    config=backup.remote('cat '+shlex.quote(config_path)).decode()
    # Los permisos se reconstruyen para los nuevos orígenes, sin reutilizar direcciones operativas.
    users=[]
    for user,origin in [('apicore_app','100.94.145.63'),('moodsitto_app','100.86.5.50')]:
        identity=f"'{user}'@'{origin}'"
        create=backup.sql('SHOW CREATE USER '+identity+';').decode().strip().split('\t')[-1]
        grants=backup.sql('SHOW GRANTS FOR '+identity+';').decode().splitlines()
        old=f'`{user}`@`{origin}`';new=f'`{user}`@`%`'
        users.append(create.replace(old,new)+';\n'+';\n'.join(g.replace(old,new) for g in grants)+';')
    package={'Format':1,'ObservedAtUtc':datetime.now(timezone.utc).isoformat(),'SqlDumps':dumps,'SqlHashes':hashes,
             'SqlUsers':users,'MongoArchive':base64.b64encode(archive).decode(),'MongoAuth':auth,
             'MongoFingerprint':mongo_fingerprint,'MaxScaleConfig':config}
    path=Path(request['folder'])/'recuperacion-completa.aesgcm'
    temp=path.with_suffix('.partial');temp.write_bytes(backup.seal(key,json.dumps(package).encode()));temp.replace(path)
    return {'Status':'APROBADO','Action':'Capture','ObservedAtUtc':package['ObservedAtUtc'],
            'EncryptedBytes':path.stat().st_size,'CiphertextSha256':hashlib.sha256(path.read_bytes()).hexdigest(),
            'Includes':['SQL schemas/data/triggers/routines','SQL application authentication/grants','MongoDB full archive/oplog/users/indexes/validators','MaxScale configuration']}


class Recovery:
    def __init__(self,request):
        self.request=request
        self.folder=Path(request['folder'])/'dr-runtime'
        self.folder.mkdir(parents=True,exist_ok=True)
        self.package=json.loads(backup.unseal(base64.b64decode(request['key']),(Path(request['folder'])/'recuperacion-completa.aesgcm').read_bytes()))
        self.password=os.urandom(24).hex()
        self.sql_env={**os.environ,'MYSQL_PWD':self.password}
        self.results=[]
        images=request.get('images',{})
        if any(not re.fullmatch(r'sha256:[0-9a-f]{64}',value) for value in images.values()):
            raise ValueError('Identificador de imagen no permitido')
        self.sql_image=images.get('sql',SQL_IMAGE)
        self.mongo_image=images.get('mongo',MONGO_IMAGE)
        self.proxy_image=images.get('proxy',PROXY_IMAGE)
        self.mongo_config={'net':{'bindIp':'0.0.0.0'},'replication':{'replSetName':'rsRecovery'},
                           'storage':{'dbPath':'/data/db','wiredTiger':{'engineConfig':{'cacheSizeGB':0.25}}},
                           'setParameter':{'diagnosticDataCollectionEnabled':False},'security':{'authorization':'disabled'}}

    def sql(self,node,query=None,data=None,dump=False,database=None,headers=False):
        args=['exec','-i','--env','MYSQL_PWD',PREFIX+'-'+node]
        if dump:
            args+=['mariadb-dump','-uroot','--no-create-info','--skip-comments','--skip-dump-date','--skip-extended-insert','--skip-add-locks','--order-by-primary','--hex-blob','--skip-triggers',database]
        else:
            args+=['mariadb','-uroot','--batch','--skip-column-names']
            if headers:args.remove('--skip-column-names')
            if database:args+=[database]
            if query is not None:args+=['-e',query]
        return docker(args,data=data,env=self.sql_env)

    def mongo(self,node,code,database='moodsitto',auth=False,app=False):
        args=['exec','--env','DR_USER','--env','DR_PASS','--env','NODE_OPTIONS',PREFIX+'-'+node,'mongosh','--quiet','--nodb','--eval']
        # La contraseña MongoDB nunca se pasa como argumento al proceso.
        prefix="const c=new Mongo('mongodb://127.0.0.1:27017/?directConnection=true&serverSelectionTimeoutMS=2000&connectTimeoutMS=1500');"
        if auth:prefix+="c.getDB('"+('moodsitto' if app else 'admin')+"').auth(process.env.DR_USER,process.env.DR_PASS);"
        args += [prefix+'const db=c.getDB('+json.dumps(database)+');'+code]
        credential=self.request['mongo'] if app else self.package['MongoAuth']
        return docker(args,env={**os.environ,'DR_USER':credential['user'],'DR_PASS':credential['password'],'NODE_OPTIONS':'--max-old-space-size=64'}).decode().strip()

    def own_remove(self):
        names=docker(['ps','-a','--filter','label='+LABEL,'--format','{{.Names}}']).decode().splitlines()
        for name in names:
            if not re.fullmatch(PREFIX+r'-(sql|mongo|proxy|client)-[abc]',name):
                raise RuntimeError('Etiqueta DR encontrada en un contenedor no esperado')
            docker(['rm','-f','-v',name])
        networks=docker(['network','ls','--filter','label='+LABEL,'--format','{{.Name}}']).decode().splitlines()
        for network in networks:
            if network!=PREFIX:raise RuntimeError('Red de otro ensayo')
            docker(['network','rm',network])

    def boot(self):
        # Solo se crean recursos propios. La red interna no enruta a Tailscale ni a Internet.
        docker(['network','create','--internal','--label',LABEL,PREFIX])
        for letter in 'abc':
            node='sql-'+letter
            docker(['run','-d','--name',PREFIX+'-'+node,'--network',PREFIX,'--network-alias',node,'--label',LABEL,
                    '--memory','192m','--memory-swap','192m','--cpus','.5','--pids-limit','128',
                    '--env','MARIADB_ROOT_PASSWORD',self.sql_image,'--server-id='+str(111+ord(letter)-ord('a')),
                    '--log-bin=mariadb-bin','--binlog-format=ROW','--log-slave-updates=ON','--gtid-strict-mode=ON',
                    '--innodb-buffer-pool-size=32M','--performance-schema=OFF','--max-connections=40'],
                   env={**os.environ,'MARIADB_ROOT_PASSWORD':self.password})
            config=self.folder/('mongo-'+letter+'.json')
            config.write_text(json.dumps(self.mongo_config))
            docker(['run','-d','--name',PREFIX+'-mongo-'+letter,'--network',PREFIX,'--network-alias','mongo-'+letter,
                    '--label',LABEL,'--memory','448m','--memory-swap','448m','--cpus','.5','--pids-limit','128',
                    '--mount','type=bind,source='+str(config)+',target=/etc/mongod-dr.conf,readonly',
                    self.mongo_image,'mongod','--config','/etc/mongod-dr.conf'])
        for letter in 'abc':
            for _ in range(50):
                try:
                    self.sql('sql-'+letter,'SELECT 1;')
                    self.mongo('mongo-'+letter,'print(db.adminCommand({ping:1}).ok)')
                    break
                except RuntimeError:time.sleep(1)
            else:raise RuntimeError('No arrancó un nodo vacío de recuperación')
        blocked=[]
        for host,port in [('100.89.172.17',3306),('100.112.196.81',3306),('100.94.145.63',3306),('100.94.145.63',27017),('100.89.172.17',27017),('100.86.5.50',27017)]:
            attempt=subprocess.run(['docker','exec',PREFIX+'-sql-a','timeout','2','bash','-c',': > /dev/tcp/'+host+'/'+str(port)],capture_output=True,timeout=5)
            if attempt.returncode==0:raise RuntimeError('La red DR tiene acceso a una base operativa; se aborta')
            blocked.append(host+':'+str(port))
        self.results.append({'Test':'Recovery network cannot reach operational database endpoints','Status':'APROBADO','BlockedEndpoints':blocked})

    def restore_sql(self):
        for letter in 'abc':
            node='sql-'+letter
            for db,content in self.package['SqlDumps'].items():
                self.sql(node,'SET SESSION sql_log_bin=0;CREATE DATABASE '+db+';')
                self.sql(node,data=b'SET SESSION sql_log_bin=0;\n'+base64.b64decode(content),database=db)
                restored=hashlib.sha256(self.sql(node,dump=True,database=db)).hexdigest()
                if restored!=self.package['SqlHashes'][db]:raise RuntimeError('Diferencia de contenido SQL tras recuperación')
            users='\n'.join(self.package['SqlUsers'])
            monitor="CREATE USER 'dr_monitor'@'%' IDENTIFIED BY '"+self.password+"'; GRANT SHOW DATABASES,RELOAD,PROCESS,SET USER,CONNECTION ADMIN,READ_ONLY ADMIN,REPLICATION SLAVE ADMIN,REPLICATION MASTER ADMIN,BINLOG ADMIN,SLAVE MONITOR ON *.* TO 'dr_monitor'@'%'; GRANT SELECT ON mysql.* TO 'dr_monitor'@'%'; CREATE USER 'dr_repl'@'%' IDENTIFIED BY '"+self.password+"'; GRANT REPLICATION SLAVE ON *.* TO 'dr_repl'@'%';"
            self.sql(node,data=('SET SESSION sql_log_bin=0;\n'+users+'\n'+monitor).encode())
        # Estado base idéntico, GTID vacío: las nuevas escrituras del primario se replican desde cero.
        for node in ['sql-b','sql-c']:
            self.sql(node,"SET GLOBAL read_only=1; CHANGE MASTER TO MASTER_HOST='sql-a',MASTER_USER='dr_repl',MASTER_PASSWORD='"+self.password+"',MASTER_USE_GTID=slave_pos; START SLAVE;")
        # Crea un checkpoint GTID comprometido y lo limpia: las réplicas deben alcanzarlo.
        self.sql('sql-a',"INSERT INTO apicore.example(ExampleName,ExampleCode) VALUES('dr_checkpoint','DR'); DELETE FROM apicore.example WHERE ExampleName='dr_checkpoint';")
        position=self.sql('sql-a','SELECT @@gtid_current_pos;').decode().strip()
        for node in ['sql-b','sql-c']:
            for _ in range(30):
                if self.sql(node,'SELECT @@gtid_slave_pos;').decode().strip()==position:break
                time.sleep(1)
            else:raise RuntimeError('Una réplica nueva no alcanzó el checkpoint GTID')
        self.results.append({'Test':'SQL fresh nodes / content and grants','Status':'APROBADO','Nodes':3,'ExactDataHashes':True})

    def restore_mongo(self):
        self.mongo('mongo-a',"print(db.adminCommand({replSetInitiate:{_id:'rsRecovery',members:[{_id:0,host:'mongo-a:27017',priority:2},{_id:1,host:'mongo-b:27017',priority:1},{_id:2,host:'mongo-c:27017',priority:1}]}}).ok)")
        for _ in range(40):
            if self.mongo('mongo-a','print(db.hello().isWritablePrimary)')=='true':break
            time.sleep(1)
        archive=base64.b64decode(self.package['MongoArchive'])
        docker(['exec','-i',PREFIX+'-mongo-a','mongorestore','--archive','--gzip','--oplogReplay'],data=archive)
        actual=json.loads(self.mongo('mongo-a',fingerprint_js()))
        if actual!=self.package['MongoFingerprint']:
            (self.folder/'mongo-diff.json').write_text(json.dumps({'expected':self.package['MongoFingerprint'],'actual':actual},indent=2))
            raise RuntimeError('Diferencia de BSON, índices o validadores MongoDB; diagnóstico solo con hashes guardado')
        # Autenticación real de la cuenta restaurada desde el archivo, no una cuenta inventada.
        if self.mongo('mongo-a',"print(db.getSiblingDB('admin').runCommand({connectionStatus:1}).authInfo.authenticatedUsers.length)",auth=True)!='1':
            raise RuntimeError('No se restauró la autenticación MongoDB')
        self.results.append({'Test':'MongoDB full archive / oplog / BSON / indexes / validators / auth','Status':'APROBADO','CanonicalBsonHashesMatch':True})

    def secure_mongo(self):
        key=self.folder/'mongo-internal.key';key.write_text(base64.b64encode(os.urandom(600)).decode())
        for letter in 'abc':
            # Espera que la cuenta restaurada llegue a todos los nodos antes de exigir autenticación.
            for _ in range(30):
                try:
                    self.mongo('mongo-'+letter,'print(db.adminCommand({ping:1}).ok)',auth=True);break
                except RuntimeError:time.sleep(1)
            else:raise RuntimeError('No se replicó la cuenta administrativa restaurada')
            name=PREFIX+'-mongo-'+letter
            docker(['cp',str(key),name+':/data/configdb/recovery.key'])
            docker(['exec','--user','0',name,'sh','-c','chown 999:999 /data/configdb/recovery.key && chmod 400 /data/configdb/recovery.key'])
            config=dict(self.mongo_config);config['security']={'authorization':'enabled','keyFile':'/data/configdb/recovery.key'}
            (self.folder/('mongo-'+letter+'.json')).write_text(json.dumps(config))
        for letter in 'abc':docker(['restart','--time','5',PREFIX+'-mongo-'+letter])
        for _ in range(45):
            try:
                primary=self.mongo('mongo-a','print(db.hello().primary)',auth=True)
                if primary in ['mongo-a:27017','mongo-b:27017','mongo-c:27017']:break
            except RuntimeError:pass
            time.sleep(1)
        else:raise RuntimeError('La topología autenticada no se recuperó')
        denied=self.mongo('mongo-a',"try{db.getCollectionNames();print('OPEN')}catch(e){print(e.code)}")
        if denied!='13':raise RuntimeError('MongoDB permitió una lectura sin autenticar')
        self.results.append({'Test':'MongoDB authentication enforced / keyfile / three members','Status':'APROBADO','UnauthenticatedReadRejected':True})

    def start_proxies(self):
        # Las imágenes oficiales asignan distintos UID/GID según su distribución base.
        ids=docker(['run','--rm','--name',PREFIX+'-client-c','--network','none','--label',LABEL,
                    '--memory','64m','--cpus','.25','--entrypoint','sh',self.proxy_image,
                    '-c','id -u maxscale; id -g maxscale']).decode().split()
        if len(ids)!=2 or any(not value.isdigit() or not 0<int(value)<65536 for value in ids):
            raise RuntimeError('No se identificó la cuenta de servicio del proxy')
        uid,gid=ids
        for letter in 'ab':
            cfg=configparser.ConfigParser(interpolation=None)
            cfg['maxscale']={'threads':'1','admin_enabled':'false',**{k:'/var/lib/maxscale' for k in ['logdir','cachedir','datadir','piddir','persistdir']}}
            for node in 'abc':cfg['sql-'+node]={'type':'server','address':'sql-'+node,'port':'3306','protocol':'MariaDBBackend'}
            servers='sql-a,sql-b,sql-c'
            cfg['cluster']={'type':'monitor','module':'mariadbmon','servers':servers,'user':'dr_monitor','password':self.password,
                            'replication_user':'dr_repl','replication_password':self.password,'monitor_interval':'1000ms',
                            'auto_failover':'true','auto_rejoin':'true','enforce_read_only_slaves':'true','cooperative_monitoring_locks':'majority_of_all'}
            cfg['writer']={'type':'service','router':'readconnroute','router_options':'master','servers':servers,'user':'dr_monitor','password':self.password}
            cfg['listener']={'type':'listener','service':'writer','protocol':'MariaDBClient','port':'4006','address':'0.0.0.0'}
            text=io.StringIO();cfg.write(text,space_around_delimiters=False)
            path=self.folder/('proxy-'+letter+'.cnf');path.write_text(text.getvalue())
            docker(['run','-d','--name',PREFIX+'-proxy-'+letter,'--network',PREFIX,'--network-alias','proxy-'+letter,'--label',LABEL,
                    '--user',uid+':'+gid,'--entrypoint','maxscale',
                    '--memory','128m','--memory-swap','128m','--cpus','.25','--pids-limit','96','--cap-drop','ALL',
                    '--security-opt','no-new-privileges','--read-only','--tmpfs','/tmp:rw,nosuid,size=16m',
                    '--tmpfs',f'/var/lib/maxscale:rw,uid={uid},gid={gid},mode=0750,size=32m',
                    '--mount','type=bind,source='+str(path)+',target=/etc/maxscale.cnf,readonly',self.proxy_image,'--nodaemon','--log=stdout'])

    def app_sql(self,proxy):
        credential=self.request['app']
        marker='dr_'+os.urandom(10).hex()
        query="START TRANSACTION; INSERT INTO example(ExampleName,ExampleCode) VALUES('"+marker+"','DR'); SELECT @@server_id,@@read_only,COUNT(*) FROM example WHERE ExampleName='"+marker+"'; ROLLBACK;"
        args=['run','--rm','--name',PREFIX+'-client-a','--network',PREFIX,'--label',LABEL,'--memory','96m','--cpus','.25',
              '--env','MYSQL_PWD',self.sql_image,'mariadb','--connect-timeout=3','--batch','--skip-column-names','-h',proxy,'-P','4006','-u',credential['user'],'apicore','-e',query]
        result=docker(args,env={**os.environ,'MYSQL_PWD':credential['password']}).decode().strip()
        if not re.fullmatch(r'11[123]\t0\t1',result):raise RuntimeError('El cliente recuperado no confirmó lectura y escritura')
        return int(result.split('\t')[0])

    def test_cluster(self):
        self.start_proxies()
        for _ in range(35):
            try:
                writer=self.app_sql('proxy-a');break
            except RuntimeError as error:
                if any(code in str(error) for code in ['ERROR 1044','ERROR 1045','ERROR 1049']):raise
                time.sleep(1)
        else:raise RuntimeError('No se recuperó la ruta SQL autenticada')
        if writer!=111:raise RuntimeError('Primario inicial inesperado')
        before=time.monotonic()
        # Simula perder juntos los servicios del primer host, solo dentro del entorno nuevo.
        docker(['stop','--time','5',PREFIX+'-proxy-a',PREFIX+'-sql-a',PREFIX+'-mongo-a'])
        try:
            for _ in range(45):
                try:
                    writer=self.app_sql('proxy-b')
                    if writer!=111:break
                except RuntimeError:pass
                time.sleep(1)
            else:raise RuntimeError('No hubo promoción SQL por el segundo proxy')
            for _ in range(35):
                role=self.mongo('mongo-b','print(db.hello().primary)',auth=True)
                if role in ['mongo-b:27017','mongo-c:27017']:break
                time.sleep(1)
            else:raise RuntimeError('MongoDB no eligió otro primario')
            primary=role.split(':')[0]
            marker=os.urandom(16).hex()
            code="const r=db.auditoria_documental.insertOne({actor_id_user:null,accion:'prueba_recuperacion',recurso:'produccion',recurso_id:null,resultado:'ok',correlacion_id:'"+marker+"',metadata_segura:{datos:'sinteticos'},created_at:new Date()},{writeConcern:{w:'majority',wtimeout:10000}});print(r.acknowledged);db.auditoria_documental.deleteOne({correlacion_id:'"+marker+"'},{writeConcern:{w:'majority',wtimeout:10000}})"
            if self.mongo(primary,code,auth=True,app=True).splitlines()[0]!='true':raise RuntimeError('No se confirmó mayoría MongoDB con la cuenta de aplicación durante la caída')
            self.results.append({'Test':'Recovered host failure / SQL promotion / MongoDB election / authenticated synthetic writes','Status':'APROBADO','SqlWriter':writer,'MongoWriter':primary,'Seconds':round(time.monotonic()-before,3)})
        finally:
            docker(['start',PREFIX+'-sql-a',PREFIX+'-mongo-a',PREFIX+'-proxy-a'])
        for _ in range(45):
            try:
                state=self.sql('sql-a','SHOW ALL SLAVES STATUS\\G',headers=True).decode()
                roles=json.loads(self.mongo(primary,"print(JSON.stringify(db.adminCommand({replSetGetStatus:1}).members.map(x=>({state:x.stateStr,health:x.health}))))",auth=True))
                healthy=all(re.search(r'^\s*'+key+r':\s*'+value+r'\s*$',state,re.M) for key,value in [('Slave_IO_Running','Yes'),('Slave_SQL_Running','Yes'),('Last_IO_Errno','0'),('Last_SQL_Errno','0')])
                if healthy and len(roles)==3 and all(x['health']==1 and x['state'] in ['PRIMARY','SECONDARY'] for x in roles):break
            except RuntimeError:pass
            time.sleep(1)
        else:raise RuntimeError('No se verificó la reintegración completa del nodo recuperado')
        self.results.append({'Test':'Recovered nodes rejoined SQL GTID and MongoDB replica set','Status':'APROBADO'})

    def run(self):
        started=time.monotonic()
        existing=docker(['ps','-a','--filter','name='+PREFIX,'--format','{{.Names}}']).decode().strip()
        if existing:raise RuntimeError('Existen recursos DR: revisa y limpia solo los recursos propios antes de repetir')
        try:
            self.boot();self.restore_sql();self.restore_mongo();self.secure_mongo();self.test_cluster()
            return {'ObservedAtUtc':datetime.now(timezone.utc).isoformat(),'Status':'APROBADO',
                    'Images':{'sql':self.sql_image,'mongo':self.mongo_image,'proxy':self.proxy_image},
                    'OriginalSourcesUsedDuringRecovery':False,'FreshSqlNodes':3,'FreshMongoNodes':3,
                    'InternalDockerNetwork':True,'Seconds':round(time.monotonic()-started,3),'Results':self.results}
        except Exception as error:
            diagnostic={'Status':'BLOQUEADO','Error':str(error),'Completed':self.results,'ProxyLogs':{}}
            for letter in 'ab':
                logs=subprocess.run(['docker','logs','--tail','25',PREFIX+'-proxy-'+letter],capture_output=True)
                text=(logs.stdout+logs.stderr).decode(errors='replace').replace(self.password,'[OCULTO]')
                diagnostic['ProxyLogs'][letter]=text
            diagnostic['MongoLogs']={}
            for letter in 'abc':
                logs=subprocess.run(['docker','logs','--tail','30',PREFIX+'-mongo-'+letter],capture_output=True)
                messages=[]
                for line in (logs.stdout+logs.stderr).decode(errors='replace').splitlines():
                    try:
                        item=json.loads(line);messages.append({k:item.get(k) for k in ['s','c','id','msg']})
                    except ValueError:pass
                diagnostic['MongoLogs'][letter]=messages
                state=subprocess.run(['docker','inspect','--format','{{json .State}}',PREFIX+'-mongo-'+letter],capture_output=True)
                try:diagnostic['MongoLogs'][letter].append({'ContainerState':json.loads(state.stdout)})
                except ValueError:pass
            (self.folder/'ultimo-fallo.json').write_text(json.dumps(diagnostic,indent=2))
            raise
        finally:
            self.own_remove()


if __name__=='__main__':
    request=json.load(sys.stdin)
    # Coordina consolas, ventana y tarea diaria que compartan el paquete cifrado.
    with (Path(request['folder'])/'recuperacion-full.lock').open('a+b') as lock:
        lock.seek(0)
        if os.name=='nt':
            import msvcrt
            msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        else:
            import fcntl
            fcntl.flock(lock.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
        if request['action']=='Capture':
            result=capture(request)
        elif request['action']=='Recover':
            def deny_original_access(*args,**kwargs):
                raise RuntimeError('La recuperación no puede consultar los servidores originales')
            backup.remote=deny_original_access
            result=Recovery(request).run()
        else:
            raise ValueError('Acción no permitida')
    print(json.dumps(result,indent=2))
