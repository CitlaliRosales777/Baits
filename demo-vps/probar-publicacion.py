"""Recorre la publicación real con datos sintéticos propios; no imprime credenciales."""
import json
import os
import secrets
import subprocess
import sys
import urllib.error
import urllib.request
import uuid
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PRIVATE = Path(os.environ['LOCALAPPDATA']) / 'Moodsitto/produccion/demo-qa.json'


def request(base, method, path, data=None, token=None, expected=200):
    headers = {'Content-Type': 'application/json'}
    if token:
        headers['Authorization'] = 'Bearer ' + token
    req = urllib.request.Request(base + '/api' + path, method=method, headers=headers,
                                 data=None if data is None else json.dumps(data).encode())
    try:
        with urllib.request.urlopen(req, timeout=35) as response:
            status, payload = response.status, json.load(response)
    except urllib.error.HTTPError as response:
        status, payload = response.code, json.load(response)
    if status != expected:
        raise RuntimeError('Estado HTTP inesperado en ' + method + ' ' + path + ': ' + str(status))
    return payload


def create():
    base = json.loads((ROOT / 'output/web/publicacion.json').read_text())['url']
    username = 'qademo' + uuid.uuid4().hex[:8]
    password = 'Moodsitto-' + secrets.token_hex(16)
    data = request(base, 'POST', '/users', {'Username': username, 'Password': password, 'Name': 'Prueba',
                   'PaternalSurname': 'Moodsitto', 'Email': username + '@example.invalid', 'UserStatus': 'Active'}, expected=201)
    fixture = {'url': base, 'username': username, 'password': password, 'uid': int(data['ID']), 'emotionId': str(uuid.uuid4())}
    PRIVATE.write_text(json.dumps(fixture), encoding='utf-8')
    subprocess.run(['icacls', str(PRIVATE), '/inheritance:r', '/grant:r', os.environ['USERNAME'] + ':(F)', 'SYSTEM:(F)'], check=True, capture_output=True)
    token = request(base, 'POST', '/auth/login', {'Username': username, 'Password': password})['data']['token']
    fixture['token'] = token
    PRIVATE.write_text(json.dumps(fixture), encoding='utf-8')
    uid = fixture['uid']
    request(base, 'PATCH', '/users/' + str(uid), {'Name': 'Prueba exposición', 'PaternalSurname': 'Moodsitto'}, token)
    request(base, 'GET', '/users/' + str(uid + 100000), token=token, expected=403)
    catalog = request(base, 'GET', '/tablero/catalogo-emociones', token=token)['data']
    assert catalog
    today = datetime.now().date().isoformat()
    reminder = str(uuid.uuid4())
    datum = {'tipo': 'actividad', 'nombre': 'QA: pausa de exposición', 'dosis': '', 'hora': '12:30',
             'inicio': today, 'fin': today, 'repeticion': 'una', 'diasSemana': [], 'completados': []}
    request(base, 'PUT', '/tablero/recordatorios/' + reminder, datum, token)
    assert any(r['id'] == reminder for r in request(base, 'GET', '/tablero/recordatorios', token=token)['data'])
    request(base, 'PUT', '/tablero/recordatorios/' + reminder, {**datum, 'completados': [today]}, token)
    request(base, 'DELETE', '/tablero/recordatorios/' + reminder, token=token)
    request(base, 'PUT', '/tablero/emociones/' + fixture['emotionId'], {'group': [
        {'core': catalog[0]['nombre'], 'subs': [], 'fine': [], 'note': 'QA exposición pública; eliminar al terminar.', 'intensity': 4}]}, token)
    assert request(base, 'GET', '/tablero/emociones', token=token)['data']
    chat = request(base, 'POST', '/chat', {'consent': 'moodsitto-groq-contexto-v2', 'context': True,
                   'messages': [{'role': 'user', 'content': 'Estoy organizando una presentación. Sugiere una pausa breve para respirar con calma.'}]}, token)
    assert chat['data']['reply'] and chat['data']['contextIncluded']
    print(json.dumps({'Status': 'APROBADO', 'RegistrationLoginProfile': True, 'OwnershipIsolation': True,
                      'MariaDbAgendaCrud': True, 'MongoCatalogAndEmotionWriteRead': True, 'GroqRealReplyWithOwnContext': True}))


def cleanup():
    f = json.loads(PRIVATE.read_text())
    token = request(f['url'], 'POST', '/auth/login', {'Username': f['username'], 'Password': f['password']})['data']['token']
    assert request(f['url'], 'GET', '/users/' + str(f['uid']), token=token)['data']['Username'] == f['username']
    # Mongo no comparte FK con SQL: primero elimina exactamente el documento sintético conocido.
    import importlib.util
    spec = importlib.util.spec_from_file_location('backup', ROOT / 'moodsitto-distribuidos/continuidad/respaldo-externo.py')
    backup = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(backup)
    query = json.dumps({'apicore_user_id': f['uid'], 'registro_id': f['emotionId']})
    result = json.loads(backup.mongo_eval('const outcome=db.historial_emociones_apicore.deleteMany(' + query + ');print(JSON.stringify({deleted:outcome.deletedCount}));'))
    assert result['deleted'] in [0, 1]
    request(f['url'], 'DELETE', '/users/' + str(f['uid']), token=token)
    PRIVATE.unlink()
    print('OWN_SYNTHETIC_DATA_REMOVED')


if __name__ == '__main__':
    try:
        cleanup() if '--cleanup' in sys.argv else create()
    except Exception as error:
        print('PUBLIC_QA_FAILED: ' + type(error).__name__ + '; detalles privados omitidos.', file=sys.stderr)
        sys.exit(1)
