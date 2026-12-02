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


def main():
    request = json.load(sys.stdin)
    cfg = settings()
    sender = request['smtp_from']
    url = request['reset_url']
    parts = urlsplit(url)
    if parseaddr(sender)[1] != sender or not re.fullmatch(r'[^\s<>\r\n]+@[^\s<>\r\n]+\.[^\s<>\r\n]+', sender):
        raise ValueError('Remitente inválido')
    if any(c.isspace() for c in url) or parts.scheme != 'https' or parts.username or parts.password or parts.query or parts.fragment or not parts.path.endswith('/restablecer.html'):
        raise ValueError('URL pública inválida')
    # No activa enlaces que apuntan a una página inexistente o a un certificado no válido.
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
    cfg.update(smtp_from=sender, smtp_user=request['smtp_user'], smtp_password=request['smtp_password'])
    if not cfg['smtp_user'] or not cfg['smtp_password']:
        raise ValueError('Credenciales SMTP ausentes')
    msg = EmailMessage()
    msg['From'] = sender
    msg['To'] = sender
    msg['Subject'] = 'Prueba de recuperación de Moodsitto'
    msg.set_content('El VPS de Moodsitto ya puede enviar correo mediante SMTP con TLS.\n'
                    'Este mensaje prueba el envío; no contiene contraseñas ni enlaces de recuperación.\n')
    deliver(cfg, msg)
    cfg['enabled'] = True
    cfg['reset_url'] = url
    target = Path('/etc/moodsitto-mailer/config.json')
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
    print('SMTP_ACCEPTED')


if __name__ == '__main__':
    try:
        main()
    except Exception:
        print('ACTIVATION_FAILED: comprueba migración, página HTTPS y remitente verificado; detalles privados omitidos.', file=sys.stderr)
        sys.exit(1)
