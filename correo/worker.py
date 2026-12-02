"""Cola SMTP del VPS: sin puerto entrante, con TLS y mensajes cifrados en MariaDB."""
import base64
import json
import logging
import os
import smtplib
import ssl
import time
import uuid
from email.message import EmailMessage
from email.utils import formatdate, make_msgid, parseaddr
from pathlib import Path
from urllib.parse import urlsplit

import pymysql
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.exceptions import InvalidTag

AAD = b'moodsitto-password-reset-v1'
LOG = logging.getLogger('moodsitto-mailer')


def settings(path='/etc/moodsitto-mailer/config.json'):
    # El archivo pertenece al usuario dedicado y no admite acceso de otros usuarios.
    source = Path(path)
    if source.stat().st_mode & 0o077:
        raise ValueError('Permisos de configuración inseguros')
    return json.loads(source.read_text())


def connect(cfg):
    # Failover solo al conectar. No se repite un commit ni un envío incierto.
    for host, port in cfg['db_endpoints']:
        try:
            db = pymysql.connect(host=host, port=port, user=cfg['db_user'], password=cfg['db_password'],
                                 database='apicore', charset='utf8mb4', connect_timeout=3,
                                 read_timeout=8, write_timeout=8, autocommit=False,
                                 cursorclass=pymysql.cursors.DictCursor)
            with db.cursor() as cur:
                cur.execute('SELECT @@read_only AS ro')
                if cur.fetchone()['ro']:
                    db.close()
                    continue
                cur.execute("SET time_zone='+00:00'")
            db.commit()
            return db
        except pymysql.MySQLError:
            continue
    raise ConnectionError('Sin escritor disponible')


def decrypt(payload, key):
    raw = base64.b64decode(payload, validate=True)
    data = json.loads(AESGCM(base64.b64decode(key, validate=True)).decrypt(raw[:12], raw[12:], AAD))
    address, url = data['to'], data['url']
    parts = urlsplit(url)
    if '\r' in address or '\n' in address or parseaddr(address)[1] != address or '@' not in address:
        raise ValueError('Destinatario inválido')
    if parts.scheme != 'https' or not parts.hostname or not parts.path.endswith('/restablecer.html'):
        raise ValueError('Enlace inválido')
    return address, url


def message(cfg, recipient, url, mail_id):
    msg = EmailMessage()
    msg['From'] = cfg['smtp_from']
    msg['To'] = recipient
    msg['Subject'] = 'Cambia tu contraseña de Moodsitto'
    msg['Date'] = formatdate(localtime=False)
    # ID estable en reintentos: SMTP es al menos una vez, no garantiza entrega exactamente una vez.
    domain = cfg['smtp_from'].rsplit('@', 1)[-1]
    msg['Message-ID'] = f'<moodsitto-reset-{mail_id}@{domain}>'
    msg['Auto-Submitted'] = 'auto-generated'
    msg.set_content('Recibimos una solicitud para cambiar tu contraseña de Moodsitto.\n\n'
                    'Abre este enlace en los próximos 15 minutos:\n' + url + '\n\n'
                    'Solo funciona una vez. Si pediste varios, utiliza el más reciente.\n'
                    'Si no lo solicitaste, puedes ignorar este correo. Tu contraseña seguirá igual.\n'
                    'Moodsitto nunca te pedirá tu contraseña por correo.\n')
    return msg


def deliver(cfg, msg):
    # Validación de certificado y STARTTLS obligatorios; nunca hay caída a SMTP en claro.
    with smtplib.SMTP(cfg.get('smtp_host', 'mail.smtp2go.com'), cfg.get('smtp_port', 587), timeout=20) as client:
        client.ehlo()
        client.starttls(context=ssl.create_default_context())
        client.ehlo()
        client.login(cfg['smtp_user'], cfg['smtp_password'])
        refused = client.send_message(msg)
        if refused:
            raise smtplib.SMTPRecipientsRefused(refused)


def tick(cfg, send=deliver):
    if not cfg.get('enabled'):
        return 'disabled'
    db = connect(cfg)
    owner = uuid.uuid4().hex
    row = None
    try:
        with db.cursor() as cur:
            cur.execute("UPDATE password_reset_outbox SET State='cancelled',Payload=NULL,LeaseOwner=NULL WHERE State IN ('pending','sending') AND ExpiresAt<=UTC_TIMESTAMP()")
            # Solo un mensaje en vuelo por proceso; SKIP LOCKED permite un segundo trabajador futuro.
            cur.execute("SELECT * FROM password_reset_outbox WHERE ExpiresAt>DATE_ADD(UTC_TIMESTAMP(), INTERVAL 30 SECOND) AND Attempts<5 AND ((State='pending' AND NextAttemptAt<=UTC_TIMESTAMP()) OR (State='sending' AND LeaseUntil<UTC_TIMESTAMP())) ORDER BY MailId LIMIT 1 FOR UPDATE SKIP LOCKED")
            row = cur.fetchone()
            if row:
                cur.execute("UPDATE password_reset_outbox SET State='sending',LeaseOwner=%s,LeaseUntil=DATE_ADD(UTC_TIMESTAMP(), INTERVAL 120 SECOND),Attempts=Attempts+1 WHERE MailId=%s", (owner, row['MailId']))
            # Retención corta: nunca se conserva el enlace después del envío o vencimiento.
            cur.execute('DELETE FROM password_reset_limits WHERE ExpiresAt<UTC_TIMESTAMP() LIMIT 500')
            cur.execute('DELETE FROM password_resets WHERE ExpiresAt<DATE_SUB(UTC_TIMESTAMP(), INTERVAL 1 DAY) LIMIT 500')
        db.commit()
        if not row:
            return 'idle'
        try:
            recipient, url = decrypt(row['Payload'], cfg['queue_key'])
            # Antes de SMTP se comprueba que el enlace siga activo y pertenezca al correo vigente.
            with db.cursor() as cur:
                cur.execute("SELECT r.ResetId FROM password_resets r JOIN users u ON u.UserId=r.UserId JOIN password_reset_outbox o ON o.ResetId=r.ResetId WHERE o.MailId=%s AND o.LeaseOwner=%s AND o.State='sending' AND r.ConsumedAt IS NULL AND r.ExpiresAt>UTC_TIMESTAMP() AND u.UserStatus='Active' AND u.Email=%s", (row['MailId'], owner, recipient))
                valid = cur.fetchone()
            db.commit()
            if not valid:
                state, code = 'cancelled', None
            else:
                send(cfg, message(cfg, recipient, url, row['MailId']))
                state, code = 'sent', None
        except (ValueError, KeyError, TypeError, InvalidTag):
            state, code = 'failed', 'invalid_payload'
        except smtplib.SMTPAuthenticationError:
            state, code = 'pending', 'smtp_auth'
        except Exception:
            # Ni excepciones SMTP, direcciones ni URLs entran en journald.
            state, code = ('failed' if row['Attempts'] >= 4 else 'pending'), 'smtp_unavailable'
        with db.cursor() as cur:
            cur.execute("UPDATE password_reset_outbox SET State=%s,LastError=%s,Payload=IF(%s='pending',Payload,NULL),SentAt=IF(%s='sent',UTC_TIMESTAMP(),SentAt),NextAttemptAt=DATE_ADD(UTC_TIMESTAMP(),INTERVAL %s SECOND),LeaseOwner=NULL,LeaseUntil=NULL WHERE MailId=%s AND State='sending' AND LeaseOwner=%s", (state, code, state, state, min(300, 30 * 2 ** row['Attempts']), row['MailId'], owner))
        db.commit()
        LOG.info('mail_id=%s state=%s code=%s', row['MailId'], state, code or 'ok')
        return state
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def main():
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(message)s')
    last = None
    while True:
        try:
            result = tick(settings())
            if result == 'disabled' and last != result:
                LOG.info('Envío deshabilitado: falta verificar y configurar el remitente SMTP.')
            last = result
        except Exception:
            LOG.error('Trabajador temporalmente no disponible; detalles privados omitidos.')
        time.sleep(10)


if __name__ == '__main__':
    main()
