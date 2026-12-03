"""Prepara exclusivamente el virtual host de Moodsitto; aún no cambia su URL activa."""
import json
import subprocess
from pathlib import Path


def main():
    config = Path('/etc/nginx/conf.d/moodsitto-domain.conf')
    candidate = Path('/opt/moodsitto-demo/dominio-http.conf').read_bytes()
    previous = config.read_bytes() if config.exists() else None
    Path('/var/lib/moodsitto-acme/.well-known/acme-challenge').mkdir(parents=True, exist_ok=True)
    if previous == candidate:
        print(json.dumps({'Status': 'PREPARADO', 'Domain': 'moodsito.lvltechmx.com', 'Changed': False}))
        return
    if previous is not None:
        raise RuntimeError('Ya existe una configuración del dominio; se conserva sin sustituirla.')
    config.write_bytes(candidate)
    try:
        subprocess.run(['nginx', '-t'], check=True, capture_output=True)
        # Recarga gradual: mantiene el proceso principal y las conexiones de los otros sitios.
        subprocess.run(['nginx', '-s', 'reload'], check=True, capture_output=True)
    except Exception:
        config.unlink(missing_ok=True)
        raise
    print(json.dumps({'Status': 'PREPARADO', 'Domain': 'moodsito.lvltechmx.com',
        'DnsRequired': {'type': 'A', 'name': 'moodsito', 'value': '82.39.109.204'},
        'CertificateIssued': False, 'ActivePublicationChanged': False}))


if __name__ == '__main__':
    main()
