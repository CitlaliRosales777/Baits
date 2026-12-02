"""Mantiene el dominio fijo o la URL temporal y los enlaces de recuperación coherentes."""
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path


def atomic(path, content):
    old = path.stat() if path.exists() else None
    fd, name = tempfile.mkstemp(prefix='.url-', dir=path.parent)
    try:
        os.fchmod(fd, old.st_mode & 0o777 if old else 0o644)
        if old:
            os.fchown(fd, old.st_uid, old.st_gid)
        with os.fdopen(fd, 'w') as stream:
            stream.write(content)
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def main():
    domain = Path('/etc/moodsitto-demo/public-domain.json')
    settings = json.loads(domain.read_text()) if domain.exists() else {}
    fixed = settings.get('enabled') is True
    if fixed:
        # Un dominio activado no vuelve al hostname temporal aunque siga su temporizador.
        url = settings.get('url')
        if url != 'https://moodsito.lvltechmx.com':
            raise ValueError('Dominio canónico no permitido')
    else:
        logs = subprocess.check_output(['journalctl', '-u', 'moodsitto-demo-tunnel', '-n', '200', '--no-pager', '-o', 'cat'], text=True)
        matches = re.findall(r'^\S+ INF \|\s*(https://[a-z0-9-]+\.trycloudflare\.com)\s*\|\s*$', logs, re.M)
        if not matches:
            return
        url = matches[-1]
    path = Path('/etc/moodsitto-demo/api.env')
    lines = path.read_text().splitlines()
    values = {k: json.loads(v) for line in lines if '=' in line for k, v in [line.split('=', 1)]}
    reset_url = url + '/restablecer.html'
    changed = values.get('CORS_ALLOW_ORIGIN') != url or values.get('PASSWORD_RESET_URL') != reset_url
    if changed:
        values['CORS_ALLOW_ORIGIN'] = url
        values['PASSWORD_RESET_URL'] = reset_url
        atomic(path, ''.join(k + '=' + json.dumps(v, ensure_ascii=False) + '\n' for k, v in values.items()))
        # Reinicia únicamente el origen de Moodsitto; el túnel conserva su proceso y hostname.
        subprocess.run(['systemctl', 'try-restart', 'moodsitto-demo'], check=True)
    mail = Path('/etc/moodsitto-mailer/config.json')
    cfg = json.loads(mail.read_text())
    if cfg.get('reset_url') != reset_url:
        cfg['reset_url'] = reset_url
        atomic(mail, json.dumps(cfg))
    public = Path('/opt/moodsitto-demo/publicacion.json')
    publication = {'url': url, 'temporary': not fixed, 'mode': 'domain' if fixed else 'tunnel'}
    if not public.exists() or json.loads(public.read_text()) != publication:
        atomic(public, json.dumps(publication))
    if changed:
        print('URL pública sincronizada; se conservan las claves y el estado de activación.')


if __name__ == '__main__':
    main()
