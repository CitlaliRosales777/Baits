"""La autenticidad de una copia debe comprobarse antes de intentar restaurarla."""
import importlib.util
from pathlib import Path
import unittest
import base64
import tempfile
from unittest.mock import patch
from cryptography.exceptions import InvalidTag

spec = importlib.util.spec_from_file_location('continuidad', Path(__file__).resolve().parents[1] / 'continuidad' / 'respaldo-externo.py')
backup = importlib.util.module_from_spec(spec)
spec.loader.exec_module(backup)


class BackupIntegrityTests(unittest.TestCase):
    def test_ciphertext_corruption_and_wrong_key_are_rejected(self):
        key = bytes(range(32))
        plain = b'datos sinteticos de una copia'
        encrypted = backup.seal(key, plain)
        self.assertNotIn(plain, encrypted)
        self.assertEqual(plain, backup.unseal(key, encrypted))
        damaged = encrypted[:-1] + bytes([encrypted[-1] ^ 1])
        for blob, secret in [(damaged, key), (encrypted, b'x' * 32)]:
            with self.assertRaises(InvalidTag):
                backup.unseal(secret, blob)

    def test_foreign_format_is_rejected(self):
        with self.assertRaises(ValueError):
            backup.unseal(b'x' * 32, b'otro formato')

    def test_hp_offline_does_not_prevent_vps_backups(self):
        # El HP no debe convertirse en una dependencia obligatoria para copiar el VPS.
        with tempfile.TemporaryDirectory() as folder, \
                patch.object(backup, 'escrow_key', side_effect=RuntimeError('HP no disponible')), \
                patch.object(backup, 'sql_counts', return_value={'tabla': 1}), \
                patch.object(backup, 'mongo_counts', return_value={'tabla': 1}), \
                patch.object(backup, 'mongo_eval', return_value='0'), \
                patch.object(backup, 'sql', return_value=b'dump sintetico'), \
                patch.object(backup, 'remote', return_value=b'dump sintetico'):
            report = backup.run({'key': base64.b64encode(b'x' * 32).decode(), 'folder': folder})
            self.assertEqual('PENDIENTE', report['KeyEscrowStatus'])
            self.assertEqual(['APROBADO'] * 3, [r['Status'] for r in report['Results']])
