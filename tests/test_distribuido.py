"""Pruebas de seguridad del ejecutor; no requieren red, Docker ni credenciales reales."""
import importlib.util
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

SOURCE = Path(__file__).resolve().parents[1] / 'laboratorio' / 'distribuido' / 'runner.py'
spec = importlib.util.spec_from_file_location('distributed_runner', SOURCE)
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


class DistributedSafetyTests(unittest.TestCase):
    def setUp(self):
        self.lab = runner.Lab('a' * 64)

    def test_refuses_shell_characters_in_secret(self):
        with self.assertRaises(ValueError):
            runner.Lab("'; echo peligro")

    def test_rejects_existing_container_without_lab_label(self):
        self.lab.docker = lambda *a, **kw: SimpleNamespace(returncode=0, stdout='otro-proyecto\n')
        with self.assertRaisesRegex(RuntimeError, 'sin la etiqueta'):
            self.lab.ownership('coord')

    def test_failure_never_becomes_approved_and_hides_secret(self):
        def fail():
            raise RuntimeError('credencial: ' + self.lab.password)
        self.lab.check('prueba', 'fallo intencional', fail)
        result = self.lab.results[0]
        self.assertEqual(result['status'], 'BLOQUEADO')
        self.assertNotIn(self.lab.password, result['details'])

    def test_local_password_is_environment_not_argv(self):
        self.lab.ownership = lambda node: None
        received = {}
        def command(args, **kwargs):
            received.update(args=args, **kwargs)
            return SimpleNamespace(returncode=0, stdout='1')
        self.lab.command = command
        self.lab.sql('laptop', 'SELECT 1;')
        self.assertNotIn(self.lab.password, ' '.join(received['args']))
        self.assertEqual(received['env']['MYSQL_PWD'], self.lab.password)
        self.assertIn('--protocol=TCP', received['args'])

    def test_ssh_stdin_preserves_linux_line_endings(self):
        completed = SimpleNamespace(returncode=0, stdout=b'ok\n', stderr=b'')
        with patch.object(runner.subprocess, 'run', return_value=completed) as execute:
            self.lab.remote('set -eu\nprintf ok\n')
        sent = execute.call_args.kwargs['input']
        self.assertIsInstance(sent, bytes)
        self.assertEqual(sent, b'set -eu\nprintf ok\n')
        self.assertNotIn(b'\r', sent)

    def test_mongo_reference_must_be_valid_before_any_sql(self):
        calls = []
        self.lab.sql = lambda *args, **kwargs: calls.append(args)
        with self.assertRaises(RuntimeError):
            self.lab.heterogeneous({'motor':'MongoDB','replicaSet':'rsMoodsitto','cartas':[{'codigo':"x'; DROP TABLE",'nombre':'X'},{'codigo':'paz','nombre':'Paz'}]})
        self.assertEqual(calls, [])

    def test_failure_trial_always_restarts_only_owned_shard(self):
        calls = []
        self.lab.ownership = lambda node: calls.append(('ownership', node))
        self.lab.remote = lambda *a, **kw: SimpleNamespace(returncode=0, stdout='')
        self.lab.docker = lambda args, *a, **kw: calls.append(tuple(args))
        self.lab.wait = lambda node: calls.append(('wait', node))
        # Simula un resultado inesperado: la consulta no falla durante la caída.
        self.lab.sql = lambda *a, **kw: SimpleNamespace(returncode=0, stderr='')
        with self.assertRaises(AssertionError):
            self.lab.outage()
        self.assertIn(('start', 'moodsitto-lab-shard-vps'), calls)
        self.assertIn(('wait', 'vps'), calls)
        self.assertFalse(any('moodsitto-mariadb-vps' in str(call) for call in calls))


if __name__ == '__main__':
    unittest.main()
