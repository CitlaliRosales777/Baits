"""Arranca o detiene exclusivamente el entorno docente de este checkout."""
import argparse
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess

from configurar import PRIVATE, ROOT


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('modo', choices=['docker', 'nativo'])
    parser.add_argument('--php', default='php', help='Ruta de PHP 8.3 o superior para modo nativo')
    parser.add_argument('--detener', action='store_true', help='Detiene Docker conservando sus volúmenes')
    args = parser.parse_args()
    if args.modo == 'docker':
        config = PRIVATE / 'docker.env'
        if not config.exists():
            raise SystemExit('Primero ejecuta: python instalacion/configurar.py docker')
        # Validar aquí evita poner mensajes de error dentro de los campos de contraseña de Compose.
        values = dict(line.split('=', 1) for line in config.read_text(encoding='utf-8').splitlines()
                      if line and not line.startswith('#') and '=' in line)
        required = ['DB_PASSWORD', 'JWT_SECRET', 'INSTALL_ID', 'DOCENTE_PASSWORD', 'MONGO_PASSWORD', 'MARIA_ROOT_PASSWORD']
        if any(not values.get(key) for key in required):
            raise SystemExit('La configuración Docker está incompleta. Revisa el archivo privado generado.')
        docker = shutil.which('docker')
        if not docker:
            raise SystemExit('Instala Docker Desktop o Docker Engine con Compose y abre otra terminal.')
        command = [docker, 'compose', '--project-name', 'moodsitto-docente', '--env-file', str(config),
                   '-f', str(ROOT / 'instalacion' / 'compose.yaml')]
        action = ['down'] if args.detener else ['up', '--build', '--wait', '--wait-timeout', '240']
        subprocess.run(command + action, check=True, cwd=ROOT)
        if not args.detener:
            print('Abre http://localhost:8088 (o WEB_PORT configurado). Acceso privado en .local/docente/acceso-docker.txt')
        return
    if args.detener:
        raise SystemExit('En modo nativo usa Ctrl+C en su terminal.')
    config = PRIVATE / 'nativo.json'
    if not config.exists():
        raise SystemExit('Primero ejecuta: python instalacion/configurar.py nativo')
    php = shutil.which(args.php)
    if not php:
        raise SystemExit('No se encontró PHP. Usa --php con la ruta completa de php.exe o php.')
    # No se pasan claves como argumentos ni se imprimen trazas con los valores privados.
    env = {**os.environ, **json.loads(config.read_text(encoding='utf-8'))}
    check = subprocess.run([php, '-r',
        'exit(PHP_VERSION_ID >= 80300 && extension_loaded("pdo_mysql") && extension_loaded("mongodb") && extension_loaded("mbstring") && extension_loaded("openssl") && extension_loaded("curl") ? 0 : 1);'], env=env)
    if check.returncode:
        raise SystemExit('Se necesita PHP 8.3+ con pdo_mysql, mongodb, mbstring, openssl y curl. Revisa php --ini y php -m.')
    with socket.socket() as probe:
        try:
            probe.bind(('127.0.0.1', int(env['DOCENTE_PORT'])))
        except OSError:
            raise SystemExit('El puerto está ocupado. Cambia DOCENTE_PORT en la configuración privada.')
    child = subprocess.Popen([php, str(ROOT / 'instalacion' / 'servir.php')], cwd=ROOT, env=env)
    try:
        code = child.wait()
    except KeyboardInterrupt:
        child.terminate()
        child.wait(timeout=10)
        code = 0
    raise SystemExit(code)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError):
        raise SystemExit('No se pudo iniciar. Revisa Docker/PHP y la configuración privada; no compartas sus claves.')
