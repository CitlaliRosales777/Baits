"""Fronteras de conmutación: nunca continuar una transacción perdida o repetir una clave mala."""
import importlib.util
import os
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import Mock, patch


class DriverError(Exception):
    def __init__(self,errno):self.errno=errno


def load_client():
    connector=ModuleType('mysql.connector');connector.Error=DriverError;connector.pooling=SimpleNamespace()
    mysql=ModuleType('mysql');mysql.connector=connector
    settings=ModuleType('core.settings');settings.settings=SimpleNamespace(DB_HOST='one',DB_PORT=4006)
    exceptions=ModuleType('core.exceptions');exceptions.ServiceUnavailableError=RuntimeError
    modules={'mysql':mysql,'mysql.connector':connector,'core.settings':settings,'core.exceptions':exceptions}
    path=Path(__file__).resolve().parents[1]/'produccion/database.py'
    spec=importlib.util.spec_from_file_location('python_ha_client_test',path)
    module=importlib.util.module_from_spec(spec)
    with patch.dict(sys.modules,modules):spec.loader.exec_module(module)
    return module


class PythonClientSafetyTests(unittest.TestCase):
    def setUp(self):self.client=load_client()

    def test_lost_existing_connection_never_starts_a_replacement_transaction(self):
        database=self.client.Database();database.connection=Mock()
        database.connection.is_connected.return_value=False
        with patch.object(self.client,'_get_pool') as pool:
            with self.assertRaisesRegex(RuntimeError,'connection lost'):database.connect()
            pool.assert_not_called()

    def test_bad_credentials_do_not_try_second_proxy(self):
        with patch.object(self.client,'_endpoints',return_value=[('one',4006),('two',4006)]), \
             patch.object(self.client,'_get_pool',side_effect=DriverError(1045)) as pool:
            with self.assertRaisesRegex(RuntimeError,'authentication'):self.client.Database().connect()
            self.assertEqual(1,pool.call_count)

    def test_readonly_session_is_disconnected_before_alternate_pool_is_used(self):
        readonly=Mock();readonly.cursor.return_value.fetchone.return_value=(1,)
        writable=Mock();writable.cursor.return_value.fetchone.return_value=(0,)
        pools=[SimpleNamespace(get_connection=lambda:readonly),SimpleNamespace(get_connection=lambda:writable)]
        database=self.client.Database()
        with patch.object(self.client,'_endpoints',return_value=[('one',4006),('two',4006)]), \
             patch.object(self.client,'_get_pool',side_effect=pools):
            self.assertIs(writable,database.connect())
            readonly.disconnect.assert_called_once()
        database.close()

    def test_invalid_endpoint_is_rejected_before_connecting(self):
        with patch.dict(os.environ,{'DB_ENDPOINTS':'host;bad:4006'}):
            with self.assertRaisesRegex(RuntimeError,'Invalid'):self.client._endpoints()
