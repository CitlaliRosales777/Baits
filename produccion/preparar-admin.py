"""Prepara cambios de origen para HA; no ejecuta GRANT ni exporta claves al repositorio."""
import importlib.util
import json
from pathlib import Path
import sys

source = Path(__file__).resolve().parents[1] / 'continuidad' / 'respaldo-externo.py'
spec = importlib.util.spec_from_file_location('backup', source)
backup = importlib.util.module_from_spec(spec)
spec.loader.exec_module(backup)


def prepare(destination):
    statements = ['-- Ejecutar como administrador en el primario Windows fijo (100.89.172.17).',
                  '-- Solo añade orígenes privados a cuentas existentes; no modifica datos de aplicación.',
                  'SELECT @@hostname,@@server_id,@@read_only;']
    changes = []
    for user, origin, targets in [
        ('moodsitto_ha_monitor', '100.94.145.63', ['100.112.196.81']),
        ('moodsitto_ha_router', '100.94.145.63', ['100.112.196.81']),
        ('apicore_app', '100.94.145.63', ['100.112.196.81']),
        ('moodsitto_app', '100.86.5.50', ['100.94.145.63', '100.112.196.81']),
    ]:
        identity = f"'{user}'@'{origin}'"
        create = backup.sql('SHOW CREATE USER ' + identity + ';').decode().strip().split('\t')[-1]
        grants = backup.sql('SHOW GRANTS FOR ' + identity + ';').decode().splitlines()
        identity = f'`{user}`@`{origin}`'
        if identity not in create or any(identity not in grant for grant in grants):
            raise RuntimeError('Formato inesperado de cuentas; no se generó SQL')
        for target in targets:
            new = f"'{user}'@'{target}'"
            statements.append(create.replace('CREATE USER ', 'CREATE USER IF NOT EXISTS ', 1).replace(identity, new) + ';')
            statements.extend(grant.replace(identity, new) + ';' for grant in grants)
            changes.append({'User': user, 'NewOrigin': target})
    path = Path(destination)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('\n'.join(statements) + '\n', encoding='utf-8')
    return {'Status': 'PREPARADO', 'Changes': changes, 'ContainsAuthenticationHashes': True,
            'Executed': False, 'PrivateFile': str(path)}


if __name__ == '__main__':
    print(json.dumps(prepare(sys.argv[1])))
