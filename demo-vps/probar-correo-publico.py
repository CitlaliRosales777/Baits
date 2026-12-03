"""Ensayo de enlace público con un alias + de la misma cuenta remitente y fixture propia."""
import json
import os
import secrets
import shlex
import subprocess
import sys
import time
from pathlib import Path

import importlib.util

spec = importlib.util.spec_from_file_location('public_qa', Path(__file__).with_name('probar-publicacion.py'))
qa = importlib.util.module_from_spec(spec)
spec.loader.exec_module(qa)


def remote(code, payload):
    result = subprocess.run(['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=8', 'root@100.94.145.63',
                             'cd /opt/moodsitto-mailer && /opt/moodsitto-mailer/venv/bin/python -c ' + shlex.quote(code)],
                            input=json.dumps(payload).encode(), capture_output=True, timeout=20)
    if result.returncode:
        raise RuntimeError('La comprobación privada del correo no terminó')
    return json.loads(result.stdout)


TOGGLE = '''import json,sys,os,tempfile
from pathlib import Path
p=Path('/etc/moodsitto-mailer/config.json');s=p.stat();cfg=json.loads(p.read_text());cfg['enabled']=json.load(sys.stdin)['enabled']
fd,name=tempfile.mkstemp(prefix='.qa-',dir=p.parent);os.fchmod(fd,0o600);os.fchown(fd,s.st_uid,s.st_gid)
with os.fdopen(fd,'w') as f:json.dump(cfg,f)
os.replace(name,p);print('{}')
'''

READ = '''import json,sys,base64
import worker
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
q=json.load(sys.stdin);cfg=worker.settings();db=worker.connect(cfg)
with db.cursor() as cur:
 cur.execute("SELECT MailId,Payload,State FROM password_reset_outbox WHERE UserId=%s ORDER BY MailId DESC LIMIT 1",(q['uid'],))
 row=cur.fetchone()
db.close()
if not row:raise SystemExit(2)
if q.get('state_only'):print(json.dumps({'state':row['State']}))
else:
 raw=base64.b64decode(row['Payload']);data=json.loads(AESGCM(base64.b64decode(cfg['queue_key'])).decrypt(raw[:12],raw[12:],worker.AAD))
 if data['to']!=q['email'] or not data['url'].startswith(q['url']+'/restablecer.html#token='):raise SystemExit(3)
 print(json.dumps({'token':data['url'].split('#token=')[1]}))
'''


def main():
    fixture = json.loads(qa.PRIVATE.read_text())
    if not fixture['username'].startswith('qademo'):
        raise ValueError('Solo la fixture sintética de exposición')
    sender = json.loads((Path(os.environ['LOCALAPPDATA']) / 'Moodsitto/produccion/correo-vps.json').read_text())['smtp_from']
    local, domain = sender.split('@')
    email = local.split('+')[0] + '+moodsitto-' + secrets.token_hex(3) + '@' + domain
    qa.request(fixture['url'], 'PATCH', '/users/' + str(fixture['uid']), {'Email': email}, fixture['token'])
    # Pausa lógica breve: los mensajes permanecen en la cola; no se detiene el servicio.
    remote(TOGGLE, {'enabled': False})
    try:
        time.sleep(11)
        qa.request(fixture['url'], 'POST', '/auth/forgot-password', {'Email': email})
        issued = remote(READ, {'uid': fixture['uid'], 'email': email, 'url': fixture['url']})
        fixture['resetToken'] = issued['token']
        fixture['newPassword'] = 'Nuevo-' + secrets.token_hex(16)
        qa.PRIVATE.write_text(json.dumps(fixture), encoding='utf-8')
    finally:
        remote(TOGGLE, {'enabled': True})
    print('OWN_RESET_REQUEST_QUEUED', flush=True)
    for _ in range(15):
        state = remote(READ, {'uid': fixture['uid'], 'state_only': True})['state']
        if state == 'sent':
            print('PUBLIC_RESET_LINK_ACCEPTED_BY_GOOGLE')
            return
        if state in ['failed', 'cancelled']:
            raise RuntimeError('El envío no fue confirmado')
        time.sleep(2)
    raise RuntimeError('Se agotó la espera del envío')


if __name__ == '__main__':
    try:
        main()
    except Exception:
        print('PUBLIC_RESET_TEST_FAILED: detalles privados omitidos.', file=sys.stderr)
        sys.exit(1)
