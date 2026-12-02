"""Un despliegue futuro no reabre un acceso temporal cuando hay dominio fijo."""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('services', Path(__file__).resolve().parents[1] / 'demo-vps/servicios-despliegue.py')
services = importlib.util.module_from_spec(spec)
spec.loader.exec_module(services)


class DeploymentServicesTests(unittest.TestCase):
    def test_fixed_domain_disables_tunnel_without_touching_shared_nginx(self):
        with tempfile.TemporaryDirectory() as folder:
            config = Path(folder) / 'domain.json'
            config.write_text(json.dumps({'enabled': True, 'url': 'https://moodsito.lvltechmx.com'}))
            with patch.object(services, 'Path', return_value=config), patch.object(services.subprocess, 'run') as command:
                services.main()
                calls = [call.args[0] for call in command.call_args_list]
                self.assertIn(['systemctl', 'disable', '--now', 'moodsitto-demo-tunnel.service'], calls)
                self.assertNotIn(['systemctl', 'start', 'moodsitto-demo-tunnel.service'], calls)
                self.assertFalse(any('nginx' in arg or 'mariadb' in arg or 'runner' in arg for call in calls for arg in call))


if __name__ == '__main__':
    unittest.main()
