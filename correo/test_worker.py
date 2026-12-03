"""Prueba interoperabilidad PHP/Python y reintento SMTP con MariaDB desechable local."""
import concurrent.futures
import contextlib
import importlib.util
import io
import json
import logging
import os
import smtplib
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch, MagicMock

import pymysql

spec = importlib.util.spec_from_file_location('mailer', Path(__file__).with_name('worker.py'))
worker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(worker)


def run():
    project = Path(__file__).resolve().parents[2]
    folder = Path(os.environ['LOCALAPPDATA']) / 'Moodsitto/produccion'
    private = json.loads((folder / 'reset-test.json').read_text(encoding='utf-8-sig'))
    fixture = json.loads((folder / 'reset-fixture.json').read_text())
    cfg = dict(enabled=True, db_endpoints=[['127.0.0.1', 13368]], db_user=private.get('worker_user', 'root'), db_password=private.get('worker_password', private['password']), queue_key=fixture['key'], smtp_from='qa@example.invalid', smtp_user='synthetic', smtp_password='synthetic')
    db = worker.connect(cfg)
    delivered = []
    logs = io.StringIO()
    handler = logging.StreamHandler(logs)
    worker.LOG.addHandler(handler)
    worker.LOG.setLevel(logging.INFO)
    try:
        def failure(*args):
            raise smtplib.SMTPServerDisconnected('detalle sensible que no debe imprimirse')
        assert worker.tick(cfg, failure) == 'pending'
        with db.cursor() as cur:
            cur.execute("SELECT Payload,LastError FROM password_reset_outbox WHERE State='pending'")
            pending = cur.fetchone()
            assert pending['Payload'] and pending['LastError'] == 'smtp_unavailable'
            cur.execute("UPDATE password_reset_outbox SET NextAttemptAt=UTC_TIMESTAMP() WHERE State='pending'")
        db.commit()
        assert worker.tick(cfg, lambda config, msg: delivered.append(msg)) == 'sent'
        assert len(delivered) == 1 and '#token=' + fixture['token'] in delivered[0].get_content()
        assert worker.tick(cfg, lambda *_: (_ for _ in ()).throw(AssertionError('duplicado'))) == 'idle'
        with db.cursor() as cur:
            cur.execute("SELECT COUNT(*) AS n FROM password_reset_outbox WHERE State='sent' AND Payload IS NULL")
            assert cur.fetchone()['n'] == 1
        db.commit()
        assert 'resetqa@example.invalid' not in logs.getvalue() and fixture['token'] not in logs.getvalue()
        assert 'detalle sensible' not in logs.getvalue()
        # La conexión SMTP real exige STARTTLS con contexto que valida certificados, antes de login.
        with patch.object(worker.smtplib, 'SMTP') as smtp:
            client = smtp.return_value.__enter__.return_value
            client.send_message.return_value = {}
            worker.deliver(cfg, delivered[0])
            names = [call[0] for call in client.method_calls]
            assert names == ['ehlo', 'starttls', 'ehlo', 'login', 'send_message']
            context = client.starttls.call_args.kwargs['context']
            assert context.check_hostname and context.verify_mode == 2
        args = ['C:/xampp/php/php.exe', str(project / 'moodsitto-ha-api/apicore/api/v1/php/tests/integration/consume-reset.php')]
        payload = json.dumps({'password': private['password'], 'token': fixture['token']}).encode()
        def consume(_):
            result = subprocess.run(args, input=payload, capture_output=True, timeout=15)
            return result.stdout.decode().strip()
        with concurrent.futures.ThreadPoolExecutor(2) as pool:
            results = sorted(pool.map(consume, range(2)))
        assert results == ['accepted', 'rejected'], results
        print('PASS cifrado PHP/Python, reintento SMTP, eliminación de payload, sin duplicado normal, logs privados, STARTTLS y consumo concurrente único')
    finally:
        worker.LOG.removeHandler(handler)
        db.close()


if __name__ == '__main__':
    run()
