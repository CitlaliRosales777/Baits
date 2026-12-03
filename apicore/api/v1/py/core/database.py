"""Conexiones SQL por dos proxies. Solo conmuta al adquirir una conexión nueva."""
import hashlib
import json
import os
from pathlib import Path
import re
import threading
from mysql.connector import Error, pooling
from core.exceptions import ServiceUnavailableError
from core.settings import settings

POOL_SIZE = 8
ACQUIRE_TIMEOUT_SECONDS = 10
_pools = {}
_pool_lock = threading.Lock()
_slots = threading.BoundedSemaphore(16)


def _endpoints():
    configured = os.environ.get('DB_ENDPOINTS', '')
    path = Path(__file__).with_name('database-endpoints.json')
    try:
        values = configured.split(',') if configured else json.loads(path.read_text()) if path.is_file() else [f'{settings.DB_HOST}:{settings.DB_PORT}']
    except (OSError, ValueError) as error:
        raise ServiceUnavailableError('Invalid database endpoint configuration') from error
    if not isinstance(values, list) or not 1 <= len(values) <= 4:
        raise ServiceUnavailableError('Invalid database endpoints')
    result = []
    for value in values:
        match = re.fullmatch(r'([a-zA-Z0-9._-]+):([0-9]{1,5})', value.strip()) if isinstance(value,str) else None
        if not match or not 1 <= int(match[2]) <= 65535:
            raise ServiceUnavailableError('Invalid database endpoint')
        result.append((match[1], int(match[2])))
    return result


def _get_pool(host, port):
    key = (host, port)
    with _pool_lock:
        if key not in _pools:
            _pools[key] = pooling.MySQLConnectionPool(
                pool_name='ha_' + hashlib.sha256(f'{host}:{port}'.encode()).hexdigest()[:12],
                pool_size=POOL_SIZE, host=host, port=port, user=settings.DB_USER,
                password=settings.DB_PASSWORD, database=settings.DB_NAME,
                connection_timeout=2, time_zone='+00:00')
    return _pools[key]


class Database:
    def __init__(self):
        self.connection = None
        self._slot = False

    def connect(self):
        if self.connection is not None:
            if self.connection.is_connected():
                return self.connection
            # Una conexión perdida durante una solicitud no se sustituye a mitad de transacción.
            self.close()
            raise ServiceUnavailableError('Database connection lost; retry a new request')
        self.close()
        if not _slots.acquire(timeout=ACQUIRE_TIMEOUT_SECONDS):
            raise ServiceUnavailableError('Server busy, try again later')
        self._slot = True
        try:
            for host, port in _endpoints():
                connection = None
                try:
                    connection = _get_pool(host, port).get_connection()
                    cursor = connection.cursor()
                    try:
                        cursor.execute('SELECT @@read_only')
                        writable = cursor.fetchone()[0] == 0
                    finally:
                        cursor.close()
                    if writable:
                        self.connection = connection
                        return connection
                    # Descarta el TCP viejo: devolverlo conectado al pool podría conservar
                    # una sesión vinculada a un servidor que acaba de convertirse en réplica.
                    try: connection.disconnect()
                    except Error: pass
                    try: connection.close()
                    except Error: pass
                    connection = None
                except Error as error:
                    if connection is not None:
                        try: connection.close()
                        except Error: pass
                    # Los fallos de autenticación no se reintentan contra otras cuentas.
                    if error.errno in (1044, 1045):
                        raise ServiceUnavailableError('Database authentication failed') from error
            raise ServiceUnavailableError('Database unavailable')
        except Exception:
            self.close()
            raise

    def close(self):
        try:
            if self.connection is not None:
                try: self.connection.close()
                except Error: pass
        finally:
            self.connection = None
            if self._slot:
                self._slot = False
                _slots.release()
