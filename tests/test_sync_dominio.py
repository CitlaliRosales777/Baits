"""El temporizador conserva el dominio fijo y todos los secretos existentes."""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('sync', Path(__file__).resolve().parents[1] / 'demo-vps/sincronizar-url.py')
sync = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sync)


class DomainSyncTests(unittest.TestCase):
    def test_canonical_domain_preserves_secrets_and_ignores_tunnel(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            paths = {name: root / str(i) for i, name in enumerate([
                '/etc/moodsitto-demo/public-domain.json', '/etc/moodsitto-demo/api.env',
                '/etc/moodsitto-mailer/config.json', '/opt/moodsitto-demo/publicacion.json'])}
            paths['/etc/moodsitto-demo/public-domain.json'].write_text(json.dumps({'enabled': True, 'url': 'https://moodsito.lvltechmx.com'}))
            env = {'JWT_SECRET': 'synthetic-jwt', 'GROQ_API_KEY': 'synthetic-groq', 'PASSWORD_RESET_ENABLED': 'true', 'PASSWORD_RESET_URL': 'old'}
            paths['/etc/moodsitto-demo/api.env'].write_text(''.join(k + '=' + json.dumps(v) + '\n' for k, v in env.items()))
            paths['/etc/moodsitto-mailer/config.json'].write_text(json.dumps({'smtp_password': 'synthetic-mail', 'enabled': True, 'reset_url': 'old'}))
            with patch.object(sync, 'Path', side_effect=lambda p: paths[p]), \
                    patch.object(sync, 'atomic', side_effect=lambda p, value: p.write_text(value)), \
                    patch.object(sync.subprocess, 'check_output') as journal, patch.object(sync.subprocess, 'run') as command:
                sync.main()
                journal.assert_not_called()
                command.assert_called_once_with(['systemctl', 'try-restart', 'moodsitto-demo'], check=True)
            changed = dict((k, json.loads(v)) for line in paths['/etc/moodsitto-demo/api.env'].read_text().splitlines() for k, v in [line.split('=', 1)])
            self.assertEqual(changed['JWT_SECRET'], env['JWT_SECRET'])
            self.assertEqual(changed['GROQ_API_KEY'], env['GROQ_API_KEY'])
            self.assertEqual(changed['PASSWORD_RESET_ENABLED'], 'true')
            self.assertEqual(changed['PASSWORD_RESET_URL'], 'https://moodsito.lvltechmx.com/restablecer.html')
            mail = json.loads(paths['/etc/moodsitto-mailer/config.json'].read_text())
            self.assertEqual(mail['smtp_password'], 'synthetic-mail')
            self.assertTrue(mail['enabled'])
            self.assertEqual(json.loads(paths['/opt/moodsitto-demo/publicacion.json'].read_text())['mode'], 'domain')


if __name__ == '__main__':
    unittest.main()
