"""Genera únicamente secretos locales; nunca descarga ni reutiliza credenciales del proyecto."""
import argparse
import getpass
import json
import os
from pathlib import Path
import secrets

ROOT = Path(__file__).resolve().parents[1]
PRIVATE = ROOT / '.local' / 'docente'


def save(path, content):
    # O_EXCL impide reemplazar claves que ya protegen volúmenes existentes.
    PRIVATE.mkdir(parents=True, exist_ok=True, mode=0o700)
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, 'w', encoding='utf-8', newline='\n') as output:
        output.write(content)


def configure(mode):
    target = PRIVATE / ('docker.env' if mode == 'docker' else 'nativo.json')
    if target.exists():
        print(f'Configuración conservada: {target}')
        return
    password = secrets.token_hex(16)
    common = {'JWT_SECRET': secrets.token_hex(32), 'DOCENTE_PASSWORD': password,
              'GROQ_ENABLED': 'false', 'GROQ_API_KEY': '', 'GROQ_MODEL': 'openai/gpt-oss-20b'}
    installation = secrets.token_hex(16)
    if mode == 'docker':
        config = {**common, 'INSTALL_ID': installation, 'WEB_PORT': '8088',
                  'DB_PASSWORD': secrets.token_hex(24), 'MARIA_ROOT_PASSWORD': secrets.token_hex(24),
                  'MONGO_PASSWORD': secrets.token_hex(24)}
        save(target, ''.join(f'{key}={value}\n' for key, value in config.items()))
    else:
        print('Usa bases nuevas y vacías, creadas para esta evaluación; no indiques las de producción.')
        host = input('Host MariaDB [127.0.0.1]: ').strip() or '127.0.0.1'
        port = int(input('Puerto MariaDB [3306]: ').strip() or '3306')
        if not 1 <= port <= 65535:
            raise ValueError('Puerto inválido')
        database = input('Base MariaDB [moodsitto_docente]: ').strip() or 'moodsitto_docente'
        user = input('Usuario MariaDB [moodsitto]: ').strip() or 'moodsitto'
        db_password = getpass.getpass('Contraseña MariaDB (no se muestra): ')
        mongo_uri = getpass.getpass('URI MongoDB privada (mongodb://...): ')
        mongo_database = input('Base MongoDB [moodsitto_docente]: ').strip() or 'moodsitto_docente'
        config = {**common, 'MOODSITTO_INSTALL_ID': installation, 'DB_HOST': host, 'DB_PORT': str(port),
                  'DB_ENDPOINTS': f'{host}:{port}', 'DB_NAME': database, 'DB_USER': user,
                  'DB_PASSWORD': db_password, 'MOODSITTO_MONGO_URI': mongo_uri,
                  'MOODSITTO_MONGO_DATABASE': mongo_database, 'PASSWORD_RESET_ENABLED': 'false',
                  'PASSWORD_RESET_URL': '', 'PASSWORD_RESET_KEY': '', 'YOUTUBE_API_KEY': '',
                  'CORS_ALLOW_ORIGIN': 'http://localhost:8088', 'DOCENTE_BIND': '127.0.0.1', 'DOCENTE_PORT': '8088'}
        save(target, json.dumps(config, ensure_ascii=False, indent=2) + '\n')
    save(PRIVATE / f'acceso-{mode}.txt',
         f'URL: http://localhost:8088\nUsuario: demo\nCorreo: demo@example.invalid\nContraseña: {password}\n')
    print(f'Configuración privada: {target}\nAcceso: {PRIVATE / ("acceso-" + mode + ".txt")}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('modo', choices=['docker', 'nativo'])
    try:
        configure(parser.parse_args().modo)
    except (ValueError, OSError):
        raise SystemExit('No se pudo guardar la configuración. Revisa valores, permisos y archivos existentes.')
