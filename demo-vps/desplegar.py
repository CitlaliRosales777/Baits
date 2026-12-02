"""Instala el origen académico aislado. Las credenciales entran solo por stdin/SSH."""
import hashlib
import json
import os
import secrets
import shlex
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[2]
SSH = ['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=8', 'root@100.94.145.63']


def remote(command, data=None, timeout=40):
    result = subprocess.run(SSH + [command], input=data, capture_output=True, timeout=timeout)
    if result.returncode:
        raise RuntimeError('Operación de despliegue fallida; detalles privados omitidos')
    return result.stdout.decode()


def main(cfg):
    here = Path(__file__).parent
    package = ROOT / 'output/web/moodsitto-demo.tar.gz'
    digest = hashlib.sha256(package.read_bytes()).hexdigest()
    release = '/opt/moodsitto-demo/releases/' + digest[:16]
    remote('id moodsitto-demo >/dev/null 2>&1 || useradd --system --home-dir /nonexistent --no-create-home --shell /usr/sbin/nologin moodsitto-demo')
    remote('install -d -m 0755 /opt/moodsitto-demo/releases; install -d -m 0700 /etc/moodsitto-demo')
    remote('umask 077; cat > /opt/moodsitto-demo/package.tar.gz', package.read_bytes())
    unpack = '''import hashlib,tarfile,sys
from pathlib import Path
cfg=__import__('json').load(sys.stdin)
p=Path('/opt/moodsitto-demo/package.tar.gz')
if hashlib.sha256(p.read_bytes()).hexdigest()!=cfg['digest']:raise SystemExit(2)
target=Path(cfg['release']);target.mkdir(parents=True,exist_ok=True)
with tarfile.open(p) as source:source.extractall(target,filter='data')
link=Path('/opt/moodsitto-demo/current.new');link.unlink(missing_ok=True);link.symlink_to(target)
link.replace('/opt/moodsitto-demo/current')
'''
    remote('python3 -c ' + shlex.quote(unpack), json.dumps({'digest': digest, 'release': release}).encode())
    for name, target in [('router.php', '/opt/moodsitto-demo/router.php'),
                         ('fpm.conf', '/opt/moodsitto-demo/fpm.conf'),
                         ('nginx-isolado.conf', '/opt/moodsitto-demo/nginx-isolado.conf'),
                         ('sincronizar-url.py', '/opt/moodsitto-demo/sincronizar-url.py'),
                         ('moodsitto-demo.service', '/etc/systemd/system/moodsitto-demo.service'),
                         ('moodsitto-demo-web.service', '/etc/systemd/system/moodsitto-demo-web.service'),
                         ('moodsitto-demo-url-sync.service', '/etc/systemd/system/moodsitto-demo-url-sync.service'),
                         ('moodsitto-demo-url-sync.timer', '/etc/systemd/system/moodsitto-demo-url-sync.timer'),
                         ('moodsitto-demo-tunnel.service', '/etc/systemd/system/moodsitto-demo-tunnel.service')]:
        remote('umask 022; cat > ' + shlex.quote(target), (here / name).read_bytes())
    private = json.loads((Path(os.environ['LOCALAPPDATA']) / 'Moodsitto/produccion/correo-vps.json').read_text())
    # Groq permanece privado y solo se habilita si ya estaba configurado en la API local.
    values = {}
    for line in (Path.home() / 'Desktop/Baits-demo/apicore/api/v1/php/.env').read_text().splitlines():
        if '=' in line and not line.lstrip().startswith('#'):
            key, value = line.split('=', 1)
            values[key.strip()] = value.strip().strip('"\'')
    env = {'DB_HOST': '100.94.145.63', 'DB_PORT': '4006', 'DB_NAME': 'apicore',
           'DB_USER': cfg['user'], 'DB_PASSWORD': cfg['password'], 'JWT_SECRET': secrets.token_hex(32),
           'APP_TIMEZONE': 'America/Tijuana', 'CORS_ALLOW_ORIGIN': '*',
           'MOODSITTO_MONGO_URI': 'mongodb://' + quote(cfg['mongo_user'], safe='') + ':' + quote(cfg['mongo_password'], safe='') + '@100.94.145.63:27017,100.89.172.17:27017,100.86.5.50:27017/moodsitto?authSource=moodsitto&replicaSet=rsMoodsitto',
           'GROQ_ENABLED': values.get('GROQ_ENABLED', 'false'), 'GROQ_API_KEY': values.get('GROQ_API_KEY', ''),
           'GROQ_MODEL': values.get('GROQ_MODEL', 'openai/gpt-oss-20b'),
           'PASSWORD_RESET_ENABLED': 'false', 'PASSWORD_RESET_URL': '', 'PASSWORD_RESET_KEY': private['queue_key']}
    # No reemplaza las claves de una instalación existente al repetir un despliegue.
    store = '''import json,os,sys
from pathlib import Path
p=Path('/etc/moodsitto-demo/api.env')
if not p.exists():
 values=json.load(sys.stdin)
 text=''.join(k+'='+json.dumps(v,ensure_ascii=False)+'\\n' for k,v in values.items())
 fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 with os.fdopen(fd,'w') as f:f.write(text)
'''
    remote('python3 -c ' + shlex.quote(store), json.dumps(env).encode())
    # Binario oficial fijado por versión y digest del release de Cloudflare.
    binary = '''import hashlib,urllib.request,os
from pathlib import Path
p=Path('/usr/local/bin/cloudflared-moodsitto')
if not p.exists():
 data=urllib.request.urlopen('https://github.com/cloudflare/cloudflared/releases/download/2026.11.2/cloudflared-linux-amd64',timeout=35).read()
 if hashlib.sha256(data).hexdigest()!='56f13335143ec0e22772963290683a84a04114a35ec64cbc794a4d39ff9bb8cf':raise SystemExit(2)
 p.write_bytes(data);p.chmod(0o755)
'''
    remote('python3 -c ' + shlex.quote(binary), timeout=50)
    remote('php -l /opt/moodsitto-demo/router.php && php-fpm8.3 -t -y /opt/moodsitto-demo/fpm.conf && runuser -u moodsitto-demo -- nginx -t -c /opt/moodsitto-demo/nginx-isolado.conf && systemd-analyze verify /etc/systemd/system/moodsitto-demo.service /etc/systemd/system/moodsitto-demo-web.service /etc/systemd/system/moodsitto-demo-tunnel.service')
    remote('systemctl daemon-reload; systemctl enable moodsitto-demo.service moodsitto-demo-web.service moodsitto-demo-tunnel.service moodsitto-demo-url-sync.timer; systemctl restart moodsitto-demo.service; systemctl start moodsitto-demo-web.service moodsitto-demo-tunnel.service; systemctl start moodsitto-demo-url-sync.service moodsitto-demo-url-sync.timer')
    print(remote('systemctl show moodsitto-demo moodsitto-demo-tunnel -p ActiveState -p MainPID'))


if __name__ == '__main__':
    try:
        main(json.load(sys.stdin))
    except Exception:
        print('El despliegue no terminó; no se imprimen claves ni trazas privadas.', file=sys.stderr)
        sys.exit(1)
