"""El despliegue respeta el dominio fijo y no reabre un túnel alternativo."""
import json
import subprocess
from pathlib import Path


def main():
    path = Path('/etc/moodsitto-demo/public-domain.json')
    cfg = json.loads(path.read_text()) if path.exists() else {}
    domain = cfg.get('enabled') is True
    if domain and cfg.get('url') != 'https://moodsito.lvltechmx.com':
        raise ValueError('Dominio no permitido')
    def run(*args):
        subprocess.run(['systemctl', *args], check=True)
    run('daemon-reload')
    run('enable', 'moodsitto-demo.service', 'moodsitto-demo-web.service', 'moodsitto-demo-url-sync.timer')
    if domain:
        run('disable', '--now', 'moodsitto-demo-tunnel.service')
    else:
        run('enable', 'moodsitto-demo-tunnel.service')
    run('restart', 'moodsitto-demo.service')
    run('start', 'moodsitto-demo-web.service')
    # Recarga únicamente el Nginx aislado; conserva el maestro y los sitios del Nginx general.
    run('reload', 'moodsitto-demo-web.service')
    if not domain:
        run('start', 'moodsitto-demo-tunnel.service')
    run('start', 'moodsitto-demo-url-sync.service', 'moodsitto-demo-url-sync.timer')


if __name__ == '__main__':
    main()
