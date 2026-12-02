"""Control acotado de los servicios de la demo; se ejecuta por SSH en el VPS."""
import argparse
import json
import re
import subprocess
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

UNITS = {
    'tunnel': 'moodsitto-demo-tunnel.service',
    'web': 'moodsitto-demo-web.service',
    'api': 'moodsitto-demo.service',
    'mailer': 'moodsitto-mailer.service',
    'sync': 'moodsitto-demo-url-sync.service',
}
ACTIONS = ('Status', 'StartTunnel', 'StopTunnel', 'SyncUrl', 'RestartApi', 'RestartWeb', 'RestartMailer')
DOMAIN_FILE = Path('/etc/moodsitto-demo/public-domain.json')
PAUSED_FILE = Path('/opt/moodsitto-demo/publicacion-pausada')


def fixed_domain():
    if not DOMAIN_FILE.exists():
        return None
    settings = json.loads(DOMAIN_FILE.read_text())
    if settings.get('enabled') is not True:
        return None
    if settings.get('url') != 'https://moodsito.lvltechmx.com':
        raise ValueError('Dominio no permitido')
    return settings['url']


def systemctl(verb, key):
    # Solo estas unidades propias: nunca se aceptan nombres de servicio desde la interfaz.
    if verb not in ('start', 'stop', 'restart') or key not in UNITS:
        raise ValueError('Operación no permitida')
    subprocess.run(['systemctl', verb, UNITS[key]], check=True, capture_output=True, timeout=30)


def unit_state(key):
    raw = subprocess.check_output(['systemctl', 'show', UNITS[key],
        '-p', 'ActiveState', '-p', 'SubState', '-p', 'MainPID', '-p', 'InvocationID'], text=True, timeout=8)
    return dict(line.split('=', 1) for line in raw.splitlines() if '=' in line)


def valid_url(value):
    return value == 'https://moodsito.lvltechmx.com' or (isinstance(value, str) and re.fullmatch(r'https://[a-z0-9-]+\.trycloudflare\.com', value) is not None)


def current_url(tunnel):
    if tunnel.get('ActiveState') != 'active':
        return None
    invocation = tunnel.get('InvocationID', '')
    if not re.fullmatch('[0-9a-f]{32}', invocation):
        return None
    # Lee solo el banner de la ejecución actual; evita abrir un enlace de un túnel anterior.
    logs = subprocess.check_output(['journalctl', '_SYSTEMD_INVOCATION_ID=' + invocation,
        '-n', '300', '--no-pager', '-o', 'cat'], text=True, timeout=8)
    matches = re.findall(r'^\S+ INF \|\s*(https://[a-z0-9-]+\.trycloudflare\.com)\s*\|\s*$', logs, re.M)
    if not matches:
        return None
    value = json.loads(Path('/opt/moodsitto-demo/publicacion.json').read_text())['url']
    return value if valid_url(value) and value == matches[-1] else None


def probe(url, health=False):
    try:
        with urllib.request.urlopen(url, timeout=5) as response:
            if response.status != 200:
                return False
            return json.load(response).get('status') == 'ok' if health else True
    except (OSError, ValueError):
        return False


def snapshot():
    services = {key: unit_state(key) for key in ('tunnel', 'web', 'api', 'mailer')}
    domain = fixed_domain()
    enabled = not PAUSED_FILE.exists() if domain else services['tunnel'].get('ActiveState') == 'active'
    url = (domain if enabled else None) if domain else current_url(services['tunnel'])
    api = probe('http://127.0.0.1:18082/api/health', health=True)
    public = probe(url + '/api/health', health=True) if url else False
    # La salud requiere una respuesta real, no únicamente que systemd diga active.
    return {'ObservedAtUtc': datetime.now(timezone.utc).isoformat(), 'Node': 'VPS · 100.94.145.63',
        'Services': services, 'Url': url, 'Mode': 'domain' if domain else 'tunnel', 'PublicEnabled': enabled,
        'LocalApiHealthy': api, 'PublicApiHealthy': public,
        'Ready': enabled and api and public and all(services[k].get('ActiveState') == 'active' for k in (('web', 'api') if domain else ('web', 'api', 'tunnel')))}


def execute(action):
    if action not in ACTIONS:
        raise ValueError('Acción no permitida')
    domain = fixed_domain()
    if action == 'StartTunnel' and domain:
        # En modo dominio el panel abre el virtual host propio; no necesita Cloudflare.
        systemctl('start', 'api')
        systemctl('start', 'web')
        PAUSED_FILE.unlink(missing_ok=True)
        systemctl('start', 'sync')
    elif action == 'StopTunnel' and domain:
        PAUSED_FILE.touch(mode=0o644)
        # Cierra también cualquier acceso temporal alternativo que siga encendido.
        systemctl('stop', 'tunnel')
    elif action == 'StartTunnel':
        # start es idempotente: conserva el hostname cuando el túnel ya está activo.
        for key in ('api', 'web', 'tunnel'):
            systemctl('start', key)
        for _ in range(20):
            systemctl('start', 'sync')
            if current_url(unit_state('tunnel')):
                break
            time.sleep(1)
    elif action == 'StopTunnel':
        systemctl('stop', 'tunnel')
    elif action == 'SyncUrl':
        systemctl('start', 'sync')
    elif action.startswith('Restart'):
        systemctl('restart', {'RestartApi': 'api', 'RestartWeb': 'web', 'RestartMailer': 'mailer'}[action])
    result = snapshot()
    expected = {'RestartApi': 'api', 'RestartWeb': 'web', 'RestartMailer': 'mailer', 'StartTunnel': 'tunnel'}
    succeeded = True
    if action == 'StopTunnel':
        succeeded = result['Services']['tunnel']['ActiveState'] == 'inactive' and (not result['PublicEnabled'] if domain else True)
    elif action == 'StartTunnel' and domain:
        succeeded = result['PublicEnabled'] and all(result['Services'][k]['ActiveState'] == 'active' for k in ('web', 'api'))
    elif action in expected:
        succeeded = result['Services'][expected[action]]['ActiveState'] == 'active'
    elif action == 'SyncUrl':
        succeeded = bool(result['Url'])
    return {'Action': action, 'Succeeded': succeeded, 'Snapshot': result}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=ACTIONS)
    action = parser.parse_args().action
    try:
        print(json.dumps(execute(action), ensure_ascii=True))
    except Exception:
        # No se devuelven archivos de entorno, contraseñas, registros HTTP ni parámetros privados.
        print(json.dumps({'Action': action, 'Succeeded': False,
            'Error': 'No se completó la operación del VPS. Consulta el estado antes de repetirla.'}))
        raise SystemExit(1)


if __name__ == '__main__':
    main()
