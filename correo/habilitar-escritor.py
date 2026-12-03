"""Corrige el primario en solo lectura con despliegue secuencial y reversión por proxy."""
import configparser
import importlib.util
import io
import json
import shlex
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


ha = module('ha_correo', ROOT / 'produccion/ha-proxy.py')
probe = module('probe_correo', ROOT / 'produccion/probar-proxies.py')


def run(request):
    before = ha.hp_health()
    results = []
    for host, name, address in [(ha.VPS, 'moodsitto-maxscale', '100.94.145.63'), (ha.HP, ha.NAME, '100.112.196.81')]:
        # Antes de tocar un proxy se confirma que ambos aceptan escritura y rollback.
        for endpoint in request['endpoints']:
            probe.probe({**request, 'endpoints': [endpoint]})
        config_path = ha.active_config_path(host, name)
        original = ha.active_config(host, name)
        cfg = configparser.ConfigParser(interpolation=None)
        cfg.read_string(original)
        if cfg['maxscale'].get('admin_enabled') != 'false':
            raise RuntimeError('La administración REST debe permanecer deshabilitada')
        if cfg['MoodsittoGTID'].get('enforce_writable_master') == 'true':
            results.append({'Host': host, 'AlreadyConfigured': True})
            continue
        cfg['MoodsittoGTID']['enforce_writable_master'] = 'true'
        output = io.StringIO()
        cfg.write(output, space_around_delimiters=False)
        new = output.getvalue().encode()
        candidate = config_path + '.correo-' + uuid.uuid4().hex
        backup = config_path + '.antes-correo-' + uuid.uuid4().hex
        ha.remote(host, 'umask 077; cat > ' + shlex.quote(candidate), new)
        if host == ha.VPS:
            ha.remote(host, 'chown root:995 ' + shlex.quote(candidate) + '; chmod 640 ' + shlex.quote(candidate))
        else:
            ha.remote(host, 'chmod 640 ' + shlex.quote(candidate))
        check = ['docker', 'run', '--rm', '--network', 'none', '--user', '997:995', '--group-add', '1000',
                 '--memory', '128m', '--cpus', '.15', '--pids-limit', '48', '--cap-drop', 'ALL',
                 '--security-opt', 'no-new-privileges', '--read-only',
                 '--tmpfs', '/tmp:rw,noexec,nosuid,size=16m',
                 '--tmpfs', '/var/lib/maxscale:rw,noexec,nosuid,uid=997,gid=995,mode=0770,size=16m',
                 '-v', candidate + ':/etc/maxscale.cnf:ro', '--entrypoint', 'maxscale', ha.IMAGE,
                 '--config-check', '--log=stdout']
        try:
            ha.remote(host, shlex.join(check), timeout=30)
            # La copia privada permanece en el servidor para revertir sin exportar credenciales.
            ha.remote(host, 'umask 077; cat > ' + shlex.quote(backup), original.encode())
            ha.remote(host, 'cat > ' + shlex.quote(config_path), new)
            try:
                ha.remote(host, 'docker restart --time 5 ' + name)
                for _ in range(12):
                    try:
                        observed = probe.probe({**request, 'endpoints': [address + ':4006']})
                        break
                    except RuntimeError:
                        time.sleep(2)
                else:
                    raise RuntimeError('El proxy no confirmó escritura tras aplicar la configuración')
            except Exception:
                ha.remote(host, 'cat > ' + shlex.quote(config_path), original.encode())
                ha.remote(host, 'docker restart --time 5 ' + name)
                raise
            after = ha.hp_health()
            if before['RunnerProcesses'] != after['RunnerProcesses']:
                raise RuntimeError('Cambió el estado de un runner: se detienen los cambios restantes')
            results.append({'Host': host, 'EnforceWritableMaster': True, 'ConfigValidated': True,
                            'WriteReadRollback': observed, 'AdministrationApiEnabled': False})
        finally:
            # Archivo candidato propio, absoluto y dentro del directorio de configuración observado.
            ha.remote(host, 'rm -f -- ' + shlex.quote(candidate))
    return {'ObservedAtUtc': datetime.now(timezone.utc).isoformat(), 'Status': 'APROBADO',
            'Proxies': results, 'HpBefore': before, 'HpAfter': ha.hp_health(),
            'DataEnginesRestarted': False, 'RunnersRestarted': False}


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    try:
        print(json.dumps(run(json.load(sys.stdin)), ensure_ascii=False, indent=2))
    except Exception:
        print('No terminó la corrección de los proxies; se omiten detalles privados.', file=sys.stderr)
        sys.exit(1)
