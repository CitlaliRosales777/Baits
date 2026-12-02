"""Prueba acotada en la infraestructura real, con cuenta desechable y SMTP deshabilitado."""
import json
import os
import secrets
import subprocess
import sys
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timezone
from pathlib import Path


def request(method, path, data=None, token=None):
    headers = {'Content-Type': 'application/json'}
    if token:
        headers['Authorization'] = 'Bearer ' + token
    req = urllib.request.Request('http://localhost:8000' + path,
                                 data=None if data is None else json.dumps(data).encode(),
                                 headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=15) as response:
            return response.status, json.load(response)
    except urllib.error.HTTPError as response:
        return response.code, json.load(response)


def run(cfg):
    # Verificación remota previa: ningún correo del ensayo debe llegar a SMTP.
    code = "import json;print(json.load(open('/etc/moodsitto-mailer/config.json'))['enabled'])"
    import shlex
    check = subprocess.run(['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=8', 'root@100.94.145.63',
                            'python3 -c ' + shlex.quote(code)], capture_output=True, timeout=15)
    if check.returncode or check.stdout.strip() != b'False':
        raise RuntimeError('Este ensayo requiere que la entrega SMTP esté deshabilitada')
    private = Path(os.environ['LOCALAPPDATA']) / 'Moodsitto/produccion/correo-vps.json'
    queue_key = json.loads(private.read_text())['queue_key']
    username = 'qar' + uuid.uuid4().hex[:10]
    email = username + '@example.invalid'
    original = 'Antes-' + secrets.token_hex(16)
    updated = 'Despues-' + secrets.token_hex(16)
    uid = None
    cleanup = False
    report = {}
    try:
        status, data = request('POST', '/users', {'Username': username, 'Email': email, 'Password': original,
                                                'Name': 'Prueba', 'PaternalSurname': 'Recuperacion', 'UserStatus': 'Active'})
        if status != 201:
            raise RuntimeError('No se creó la cuenta sintética')
        uid = int(data['ID'])
        status, data = request('POST', '/auth/login', {'Username': username, 'Password': original})
        if status != 200:
            raise RuntimeError('No inició sesión la cuenta de prueba')
        previous_session = data['data']['token']
        payload = {**cfg, 'queueKey': queue_key, 'username': username, 'email': email, 'userId': uid,
                   'apiRoot': str(Path.home() / 'Desktop/Baits-demo/apicore/api/v1/php')}
        result = subprocess.run(['C:/xampp/php/php.exe', str(Path(__file__).with_name('solicitar-prueba.php'))],
                                input=json.dumps(payload).encode(), capture_output=True, timeout=25)
        if result.returncode:
            raise RuntimeError('No se emitió el enlace cifrado sintético')
        issued = json.loads(result.stdout)
        token = issued['Token']
        if request('POST', '/auth/reset-password', {'Token': token, 'Password': updated})[0] != 200:
            raise RuntimeError('No se completó el cambio de contraseña')
        if request('POST', '/auth/login', {'Username': username, 'Password': original})[0] != 401:
            raise RuntimeError('La contraseña anterior continuó válida')
        if request('POST', '/auth/login', {'Username': username, 'Password': updated})[0] != 200:
            raise RuntimeError('La contraseña nueva no funciona')
        if request('GET', '/users/' + str(uid), token=previous_session)[0] != 401:
            raise RuntimeError('La sesión anterior continuó válida')
        if request('POST', '/auth/reset-password', {'Token': token, 'Password': original})[0] != 400:
            raise RuntimeError('Se permitió reutilizar el enlace')
        report = {'ObservedAtUtc': datetime.now(timezone.utc).isoformat(), 'Status': 'APROBADO',
                  'Environment': 'Infraestructura real; solo cuenta sintética propia',
                  'EncryptedQueueVerified': issued['EncryptedPayloadVerified'], 'PasswordChanged': True,
                  'OldPasswordRejected': True, 'NewPasswordAccepted': True, 'OldSessionRejected': True,
                  'TokenReuseRejected': True, 'RealSmtpDeliveryAttempted': False}
    finally:
        if uid is not None:
            for password in (updated, original):
                status, login = request('POST', '/auth/login', {'Username': username, 'Password': password})
                if status == 200:
                    cleanup = request('DELETE', '/users/' + str(uid), token=login['data']['token'])[0] == 200
                    break
            if not cleanup:
                raise RuntimeError('No se pudo confirmar la limpieza de la cuenta de prueba')
    report['OwnSyntheticAccountRemoved'] = cleanup
    return report


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    try:
        print(json.dumps(run(json.load(sys.stdin)), ensure_ascii=False, indent=2))
    except Exception:
        print('No terminó el ensayo real; se omiten trazas, tokens y contraseñas.', file=sys.stderr)
        sys.exit(1)
