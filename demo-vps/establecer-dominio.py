"""Hace canónica la URL verificada, preservando secretos y recuperación habilitada."""
import json
import os
import subprocess
import urllib.request
from pathlib import Path

URL = 'https://moodsito.lvltechmx.com'


def main():
    with urllib.request.urlopen(URL + '/api/health', timeout=15) as response:
        assert response.status == 200 and json.load(response).get('status') == 'ok'
    # Archivo de configuración propio, sin credenciales ni permisos sobre otros dominios.
    config = Path('/etc/moodsitto-demo/public-domain.json')
    temporary = config.with_suffix('.nuevo')
    temporary.write_text(json.dumps({'enabled': True, 'url': URL}))
    temporary.chmod(0o600)
    os.replace(temporary, config)
    subprocess.run(['systemctl', 'start', 'moodsitto-demo-url-sync.service'], check=True)
    publication = json.loads(Path('/opt/moodsitto-demo/publicacion.json').read_text())
    assert publication['url'] == URL and publication['temporary'] is False
    print(json.dumps({'Status': 'DOMINIO_CANONICO_ACTIVO', 'Url': URL,
        'PasswordResetUrl': URL + '/restablecer.html', 'SecretsPrinted': False}))


if __name__ == '__main__':
    main()
