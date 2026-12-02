"""Emite TLS y activa únicamente el virtual host propio cuando el DNS ya es correcto."""
import json
import socket
import subprocess
import time
import urllib.request
from pathlib import Path

DOMAIN = 'moodsito.lvltechmx.com'
EXPECTED_IP = '82.39.109.204'


def main():
    addresses = {x[4][0] for x in socket.getaddrinfo(DOMAIN, 443, type=socket.SOCK_STREAM)}
    if addresses != {EXPECTED_IP}:
        raise RuntimeError('El DNS todavía no apunta exclusivamente al VPS; no se cambia HTTPS.')
    config = Path('/etc/nginx/conf.d/moodsitto-domain.conf')
    old = config.read_bytes()
    subprocess.run(['certbot', 'certonly', '--webroot', '-w', '/var/lib/moodsitto-acme',
        '-d', DOMAIN, '--cert-name', DOMAIN, '--non-interactive', '--keep-until-expiring'], check=True)
    config.write_bytes(Path('/opt/moodsitto-demo/dominio-https.conf').read_bytes())
    try:
        subprocess.run(['nginx', '-t'], check=True, capture_output=True)
        subprocess.run(['nginx', '-s', 'reload'], check=True, capture_output=True)
        # La validación TLS y del hostname queda activa, también en la comprobación final.
        for attempt in range(10):
            try:
                with urllib.request.urlopen('https://' + DOMAIN + '/api/health', timeout=10) as response:
                    assert response.status == 200 and json.load(response).get('status') == 'ok'
                break
            except (OSError, ValueError):
                if attempt == 9:
                    raise
                time.sleep(1)
    except Exception:
        config.write_bytes(old)
        subprocess.run(['nginx', '-t'], check=True, capture_output=True)
        subprocess.run(['nginx', '-s', 'reload'], check=True, capture_output=True)
        raise
    hook = Path('/etc/letsencrypt/renewal-hooks/deploy/moodsitto-domain.sh')
    hook.parent.mkdir(parents=True, exist_ok=True)
    hook.write_text('#!/bin/sh\n# Solo recarga tras renovar el certificado propio.\n'
        'if [ "$RENEWED_LINEAGE" = "/etc/letsencrypt/live/moodsito.lvltechmx.com" ]; then\n'
        '    /usr/sbin/nginx -t && /usr/sbin/nginx -s reload\nfi\n')
    hook.chmod(0o755)
    print(json.dumps({'Status': 'HTTPS_VALIDADO', 'Url': 'https://' + DOMAIN,
        'CanonicalAppUrlUpdated': False, 'OtherSitesChanged': False}))


if __name__ == '__main__':
    main()
