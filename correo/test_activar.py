"""Comprueba activación, proveedor autorizado y fallos sin tocar SMTP ni configuración reales."""
import contextlib
import io
import json
import os
import smtplib
import secrets
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import activar


class ActivationTests(unittest.TestCase):
    def setUp(self):
        # Credencial efímera solo para el transporte simulado, sin secretos estáticos.
        self.test_password = secrets.token_hex(8)
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / 'config.json'
        self.original = {'enabled': False, 'smtp_host': 'mail.smtp2go.com', 'smtp_password': '', 'queue_key': 'synthetic'}
        self.path.write_text(json.dumps(self.original))
        self.path.chmod(0o600)
        self.request = {'provider': 'google', 'smtp_from': 'student@example.invalid',
                        'smtp_user': 'student@example.invalid', 'smtp_password': ' '.join(self.test_password[i:i+4] for i in range(0,16,4)), 'test_only': True}
        self.out = io.StringIO()
        self.deliver = self.enter(patch.object(activar, 'deliver'))
        self.connect = self.enter(patch.object(activar, 'connect'))
        self.urlopen = self.enter(patch.object(activar.urllib.request, 'urlopen'))
        response = self.urlopen.return_value.__enter__.return_value
        response.status = 200
        response.read.return_value = b'<form id="restablecer-form">'
        # Las ACL de producción se comprueban en Linux; esta sustitución permite correr también en Windows.
        self.enter(patch.object(activar, 'settings', lambda path: json.loads(Path(path).read_text())))

    def enter(self, patcher):
        self.addCleanup(patcher.stop)
        return patcher.start()

    def tearDown(self):
        self.temp.cleanup()

    def run_request(self):
        with patch('sys.stdin', io.StringIO(json.dumps(self.request))), contextlib.redirect_stdout(self.out):
            activar.main(str(self.path))

    def test_google_test_only_sends_to_self_and_keeps_recovery_disabled(self):
        self.run_request()
        cfg, msg = self.deliver.call_args.args
        self.assertEqual(cfg['smtp_host'], 'smtp.gmail.com')
        self.assertEqual(cfg['smtp_port'], 587)
        self.assertEqual(cfg['smtp_password'], self.test_password)
        self.assertEqual(msg['To'], msg['From'])
        self.assertFalse(json.loads(self.path.read_text())['enabled'])
        self.assertEqual(self.out.getvalue().strip(), 'SMTP_TEST_ACCEPTED')
        self.urlopen.assert_not_called()
        self.assertNotIn(cfg['smtp_password'], self.out.getvalue())

    def test_full_activation_without_https_does_not_send_or_persist(self):
        self.request['test_only'] = False
        with self.assertRaises(ValueError):
            self.run_request()
        self.deliver.assert_not_called()
        self.assertEqual(json.loads(self.path.read_text()), self.original)

    def test_google_auth_failure_does_not_save_password_or_enable(self):
        self.deliver.side_effect = smtplib.SMTPAuthenticationError(535, b'synthetic failure')
        with self.assertRaises(smtplib.SMTPAuthenticationError):
            self.run_request()
        self.assertEqual(json.loads(self.path.read_text()), self.original)
        self.assertEqual(self.out.getvalue(), '')

    def test_full_activation_checks_https_before_enabling(self):
        self.request.update(test_only=False, reset_url='https://example.invalid/restablecer.html')
        self.run_request()
        cfg = json.loads(self.path.read_text())
        self.assertTrue(cfg['enabled'])
        self.assertEqual(cfg['reset_url'], self.request['reset_url'])
        self.urlopen.assert_called_once()
        self.assertEqual(self.out.getvalue().strip(), 'SMTP_ACCEPTED')

    def test_google_rejects_different_sender(self):
        self.request['smtp_from'] = 'other@example.invalid'
        with self.assertRaises(ValueError):
            self.run_request()
        self.connect.assert_not_called()
        self.deliver.assert_not_called()

    def test_unknown_provider_is_rejected(self):
        self.request['provider'] = 'unknown'
        with self.assertRaises(ValueError):
            self.run_request()
        self.deliver.assert_not_called()

    def test_original_smtp2go_flow_remains_available(self):
        self.request.pop('provider')
        self.request.update(test_only=False, smtp_user='synthetic-user', smtp_password=secrets.token_urlsafe(24),
                            reset_url='https://example.invalid/restablecer.html')
        self.run_request()
        cfg, _ = self.deliver.call_args.args
        self.assertEqual(cfg['smtp_host'], 'mail.smtp2go.com')
        self.assertTrue(json.loads(self.path.read_text())['enabled'])

    def test_test_only_flag_requires_boolean(self):
        self.request['test_only'] = 'false'
        with self.assertRaises(ValueError):
            self.run_request()
        self.deliver.assert_not_called()


if __name__ == '__main__':
    unittest.main()
