"""Instala únicamente el trabajador nuevo; la configuración privada llega por stdin."""
import json
import shlex
import subprocess
import sys
from pathlib import Path

SSH = ['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=10', 'root@100.94.145.63']


def remote(command, data=None):
    result = subprocess.run(SSH + [command], input=data, capture_output=True, timeout=60)
    if result.returncode:
        raise RuntimeError('Instalación del correo fallida; detalles privados omitidos')
    return result.stdout.decode()


def main():
    cfg = json.load(sys.stdin)
    if cfg.get('enabled'):
        raise ValueError('La instalación inicial permanece deshabilitada hasta verificar SMTP y HTTPS.')
    root = Path(__file__).parent
    remote('id moodsitto-mailer >/dev/null 2>&1 || useradd --system --home-dir /nonexistent --no-create-home --shell /usr/sbin/nologin moodsitto-mailer')
    remote('install -d -o moodsitto-mailer -g moodsitto-mailer -m 0700 /etc/moodsitto-mailer; install -d -o root -g root -m 0755 /opt/moodsitto-mailer')
    # No reemplaza una configuración existente ni modifica servicios ajenos.
    private = '''import os,sys
p='/etc/moodsitto-mailer/config.json'
data=sys.stdin.buffer.read()
fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
with os.fdopen(fd,'wb') as f:f.write(data)
'''
    exists = remote('test -f /etc/moodsitto-mailer/config.json && echo exists || echo new').strip()
    if exists == 'new':
        remote('python3 -c ' + shlex.quote(private), json.dumps(cfg).encode())
        remote('chown moodsitto-mailer:moodsitto-mailer /etc/moodsitto-mailer/config.json')
    for name, target in [('worker.py', '/opt/moodsitto-mailer/worker.py'), ('activar.py', '/opt/moodsitto-mailer/activar.py'), ('requirements.txt', '/opt/moodsitto-mailer/requirements.txt'), ('moodsitto-mailer.service', '/etc/systemd/system/moodsitto-mailer.service')]:
        remote('umask 022; cat > ' + shlex.quote(target), (root / name).read_bytes())
    # Requiere python3-venv del sistema. No actualiza paquetes ni servicios ajenos.
    remote('test -x /opt/moodsitto-mailer/venv/bin/python || python3 -m venv /opt/moodsitto-mailer/venv')
    remote('/opt/moodsitto-mailer/venv/bin/pip install --disable-pip-version-check -r /opt/moodsitto-mailer/requirements.txt')
    remote('systemd-analyze verify /etc/systemd/system/moodsitto-mailer.service; systemctl daemon-reload; systemctl enable moodsitto-mailer.service; systemctl restart moodsitto-mailer.service')
    print(remote('systemctl show moodsitto-mailer.service -p ActiveState -p MainPID -p MemoryCurrent'))


if __name__ == '__main__':
    try:
        main()
    except Exception:
        print('No se completó la instalación. No se exportan claves ni trazas privadas.', file=sys.stderr)
        raise SystemExit(1)
