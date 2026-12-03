"""Regresiones de despliegue HA y límites de limpieza del ensayo de recuperación."""
import importlib.util
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]


def load(name,file):
    spec=importlib.util.spec_from_file_location(name,ROOT/'produccion'/file)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


ha=load('ha_test','ha-proxy.py')
dr=load('dr_test','recuperacion-completa.py')


class ProductionSafetyTests(unittest.TestCase):
    def test_repeating_prepare_preserves_active_cooperative_monitor(self):
        calls=[]
        def remote(host,script,*args,**kwargs):
            calls.append(script)
            return b'cooperative_monitoring_locks=majority_of_all\n'
        with patch.object(ha,'hp_health',return_value={'Runners':['active','active'],'AvailableKiB':1000000}), \
             patch.object(ha,'active_config',return_value='cooperative_monitoring_locks=majority_of_all\n'), \
             patch.object(ha,'remote',side_effect=remote), \
             patch.object(ha.subprocess,'run',return_value=SimpleNamespace(returncode=0,stdout=b'v1\n')):
            result=ha.prepare()
        self.assertTrue(result['AlreadyActive'])
        self.assertTrue(all(script.startswith('cat ') for script in calls))

    def test_prepare_rejects_foreign_container_before_writing_config(self):
        with patch.object(ha,'hp_health',return_value={}), \
             patch.object(ha,'remote') as remote, \
             patch.object(ha.subprocess,'run',return_value=SimpleNamespace(returncode=0,stdout=b'otro\n')):
            with self.assertRaises(RuntimeError):ha.prepare()
            remote.assert_not_called()

    def test_secondary_cannot_promote_before_cooperation_is_activated(self):
        config='[maxscale]\nthreads=2\n[APIcoreListener]\naddress=100.94.145.63\n[MoodsittoGTID]\npassword=clave-sintetica\n'
        observer=ha.config_text(config,'100.112.196.81',False)
        cooperative=ha.config_text(config,'100.112.196.81',True)
        self.assertIn('auto_failover=false',observer)
        self.assertIn('auto_rejoin=false',observer)
        self.assertIn('cooperative_monitoring_locks=majority_of_all',cooperative)
        self.assertIn('password=clave-sintetica',cooperative)

    def test_cleanup_refuses_unexpected_container_even_with_dr_label(self):
        recovery=object.__new__(dr.Recovery)
        with patch.object(dr,'docker',return_value=b'base-operativa\n') as docker:
            with self.assertRaises(RuntimeError):recovery.own_remove()
            self.assertEqual(1,docker.call_count)
            self.assertEqual('ps',docker.call_args[0][0][0])

    def test_proxy_image_must_provide_a_non_root_service_account(self):
        recovery=object.__new__(dr.Recovery);recovery.proxy_image='imagen-sintetica'
        with patch.object(dr,'docker',return_value=b'0\n0\n') as docker:
            with self.assertRaises(RuntimeError):recovery.start_proxies()
            self.assertEqual(1,docker.call_count)

    def test_hp_low_memory_prevents_deployment_without_stopping_runners(self):
        with patch.object(ha,'remote',return_value=b'active\nactive\n400000\n') as remote:
            with self.assertRaises(RuntimeError):ha.hp_health()
            self.assertNotIn('stop',remote.call_args[0][1])
