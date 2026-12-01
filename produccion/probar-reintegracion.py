"""Confirma nuevas transacciones GTID desde el escritor promovido en los tres nodos."""
from contextlib import contextmanager
import json
import sys
import time
import uuid
from datetime import datetime, timezone
from mysql.connector import connect


def run(request):
    @contextmanager
    def connection(host,port=3306):
        client=connect(host=host,port=port,user=request['user'],password=request['password'],database='apicore',connection_timeout=2)
        cursor=client.cursor()
        try:yield client,cursor
        finally:cursor.close();client.close()
    marker='rejoin_'+uuid.uuid4().hex
    def observe(expected,position):
        result=[]
        for host in ['100.89.172.17','100.112.196.81','100.94.145.63']:
            with connection(host) as (_,cursor):
                cursor.execute('SELECT COUNT(*) FROM example WHERE ExampleName=%s',(marker,));count=cursor.fetchone()[0]
                cursor.execute('SELECT @@server_id,@@gtid_current_pos');server,gtid=cursor.fetchone()
                if count!=expected or gtid!=position:return None
                result.append({'ServerId':server,'Count':count,'Gtid':gtid})
        return result
    def wait(expected,position):
        for _ in range(30):
            result=observe(expected,position)
            if result:return result
            time.sleep(1)
        raise RuntimeError('No llegó la nueva transacción GTID a los tres nodos')
    try:
        with connection('100.112.196.81',4006) as (client,cursor):
            cursor.execute('SELECT @@server_id,@@read_only');writer,readonly=cursor.fetchone()
            if readonly:raise RuntimeError('El proxy no ofrece escritor')
            cursor.execute('INSERT INTO example(ExampleName,ExampleCode) VALUES(%s,%s)',(marker,'HA'))
            client.commit();cursor.execute('SELECT @@gtid_current_pos');position=cursor.fetchone()[0]
        inserted=wait(1,position)
    finally:
        # Elimina exclusivamente el UUID sintético y confirma su transacción.
        with connection('100.112.196.81',4006) as (client,cursor):
            cursor.execute('DELETE FROM example WHERE ExampleName=%s',(marker,));client.commit()
            cursor.execute('SELECT @@gtid_current_pos');cleanup_position=cursor.fetchone()[0]
    removed=wait(0,cleanup_position)
    return {'ObservedAtUtc':datetime.now(timezone.utc).isoformat(),'Status':'APROBADO','WriterServerId':writer,'CommittedInsertOnAllNodes':inserted,'CommittedCleanupOnAllNodes':removed,'SyntheticDataOnly':True}


if __name__=='__main__':print(json.dumps(run(json.load(sys.stdin)),indent=2))
