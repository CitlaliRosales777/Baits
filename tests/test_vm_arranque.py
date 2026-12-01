"""Verifica el medio NoCloud real que debe arrancar antes de poder restaurar datos."""
import importlib.util
import io
from pathlib import Path
import tempfile
import unittest
import pycdlib

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('vm_boot_test',ROOT/'produccion/vm-dr.py')
vm=importlib.util.module_from_spec(spec);spec.loader.exec_module(vm)


class VmBootTests(unittest.TestCase):
    def test_nocloud_medium_preserves_network_and_unique_instance_identity(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'seed.iso'
            vm.seed_iso(path,'#cloud-config\nusers: []','{"version":2}','vm-nueva-123')
            iso=pycdlib.PyCdlib();iso.open(str(path))
            try:
                for name,expected in [('user-data',b'#cloud-config\nusers: []'),
                                      ('network-config',b'{"version":2}'),
                                      ('meta-data',b'instance-id: vm-nueva-123\nlocal-hostname: moodsitto-recovery\n')]:
                    content=io.BytesIO();iso.get_file_from_iso_fp(content,rr_path='/'+name)
                    self.assertEqual(expected,content.getvalue())
            finally:iso.close()

    def test_hypervisor_warning_does_not_hide_cleanup_result(self):
        result=vm.json_output('ADVERTENCIA: sin adaptador previo\n{"RemovedOwnDisk":true}')
        self.assertTrue(result['RemovedOwnDisk'])
