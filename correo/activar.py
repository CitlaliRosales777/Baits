"""Activación explícita: valida DB/HTTPS/SMTP y envía una prueba al propio remitente."""
import json
import os
import re
import sys
import tempfile
import urllib.request
from email.message import EmailMessage
from email.utils import parseaddr
from pathlib import Path
from urllib.parse import urlsplit

from worker import connect, deliver, settings


def prepare_smtp(cfg, request):
    """Solo proveedores explícitos; Google envía con la misma identidad autenticada."""
    provider = request.get('provider', cfg.get('provider', 'smtp2go')).lower()
    hosts = {'smtp2go': 'mail.smtp2go.com', 'google': 'smtp.gmail.com'}
    if provider not in hosts:
        raise ValueError('Proveedor SMTP no admitido')
    user = request['smtp_user'].strip()
    password = request['smtp_password']
    sender = request['smtp_from']
    if provider == 'google':
        if user.casefold() != sender.casefold():
            raise ValueError('Google requiere la misma cuenta autenticada como remitente')
        # Google muestra la clave en grupos: los espacios de presentación no forman parte de ella.
        password = re.sub(r'\s+', '', password)
        if not re.fullmatch(r'[A-Za-z0-9]{16}', password):
            raise ValueError('Se necesita una contraseña de aplicación de Google')
    if not user or not password:
        raise ValueError('Credenciales SMTP ausentes')
    return {**cfg, 'provider': provider, 'smtp_host': hosts[provider], 'smtp_port': 587,
            'smtp_from': sender, 'smtp_user': user, 'smtp_password': password}


def main(config_path='/etc/moodsitto-mailer/config.json'):
    request = json.load(sys.stdin)
    cfg = settings(config_path)
    sender = request['smtp_from']
    url = request.get('reset_url', '')
    test_only = request.get('test_only', False)
    if not isinstance(test_only, bool):
        raise ValueError('Modo de prueba inválido')
    if parseaddr(sender)[1] != sender or not re.fullmatch(r'[^\s<>\r\n]+@[^\s<>\r\n]+\.[^\s<>\r\n]+', sender):
        raise ValueError('Remitente inválido')
    cfg = prepare_smtp(cfg, request)
    if not test_only:
        parts = urlsplit(url)
        if any(c.isspace() for c in url) or parts.scheme != 'https' or parts.username or parts.password or parts.query or parts.fragment or not parts.path.endswith('/restablecer.html'):
            raise ValueError('URL pública inválida')
        # La prueba SMTP aislada no activa enlaces ni omite este requisito para la recuperación.
        with urllib.request.urlopen(url, timeout=15) as response:
            if response.status != 200 or b'restablecer-form' not in response.read(256000):
                raise ValueError('Página de recuperación no publicada')
    db = connect(cfg)
    try:
        with db.cursor() as cur:
            cur.execute('SELECT MailId FROM password_reset_outbox LIMIT 0')
            cur.execute('SELECT ResetId FROM password_resets LIMIT 0')
        db.commit()
    finally:
        db.close()
    msg = EmailMessage()
    msg['From'] = sender
    msg['To'] = sender
    msg['Subject'] = 'Prueba de recuperación de Moodsitto'
    msg.set_content('El VPS de Moodsitto ya puede enviar correo mediante SMTP con TLS.\n'
                    'Este mensaje prueba el envío; no contiene contraseñas ni enlaces de recuperación.\n')
    deliver(cfg, msg)
    if not test_only:
        cfg['enabled'] = True
        cfg['reset_url'] = url
    target = Path(config_path)
    fd, temporary = tempfile.mkstemp(prefix='config-', dir=target.parent)
    try:
        with os.fdopen(fd, 'w') as output:
            json.dump(cfg, output)
        os.chmod(temporary, 0o600)
        # Ejecutar como el usuario dedicado conserva el dueño correcto del archivo final.
        os.replace(temporary, target)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    print('SMTP_TEST_ACCEPTED' if test_only else 'SMTP_ACCEPTED')


if __name__ == '__main__':
    try:
        main()
    except Exception:
        print('ACTIVATION_FAILED: comprueba migración, página HTTPS y remitente verificado; detalles privados omitidos.', file=sys.stderr)
        sys.exit(1)
