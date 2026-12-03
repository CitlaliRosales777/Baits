"""Prueba real HTTP con la cuenta sintética de una instalación docente local."""
import argparse
from datetime import date
import json
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
import uuid

from configurar import PRIVATE


def verify(mode, url):
    parts = urlsplit(url)
    # No se permiten pruebas de escritura contra sitios públicos ni contra la infraestructura real.
    if parts.scheme != 'http' or parts.hostname not in ('localhost', '127.0.0.1') or parts.path not in ('', '/'):
        raise ValueError('La verificación requiere una URL HTTP local sin ruta')
    config_path = PRIVATE / ('docker.env' if mode == 'docker' else 'nativo.json')
    text = config_path.read_text(encoding='utf-8')
    cfg = dict(line.split('=', 1) for line in text.splitlines() if line and not line.startswith('#')) if mode == 'docker' else json.loads(text)
    token = None

    def call(path, body=None, method='GET', expected=200, raw=False, headers=None):
        request_headers = {'Content-Type': 'application/json', **(headers or {})}
        if token:
            request_headers['Authorization'] = 'Bearer ' + token
        request = Request(url.rstrip('/') + path, data=json.dumps(body).encode() if body is not None else None,
                          method=method, headers=request_headers)
        try:
            response = urlopen(request, timeout=20)
        except HTTPError as error:
            response = error
        with response:
            assert response.code == expected, f'{method} {path}: HTTP {response.code}, esperado {expected}'
            content = response.read()
            return content if raw else json.loads(content) if content else None

    page = call('/', raw=True)
    assert b'<meta name="moodsitto-api" content="/api">' in page
    for path in ['/instalacion/configurar.py', '/.local/docente/docker.env', '/apicore/api/v1/php/.env']:
        call(path, expected=404, raw=True)
    audio = call('/audio/lluvia.mp3', expected=206, raw=True, headers={'Range': 'bytes=0-1023'})
    assert len(audio) == 1024
    call('/api/tablero/emociones', expected=401)
    login = call('/api/auth/login', {'Username': 'demo', 'Password': cfg['DOCENTE_PASSWORD']}, 'POST')
    token = login['data']['token']
    try:
        cards = call('/api/tablero/catalogo-emociones')['data']
        assert len(cards) == 6 and all(len(card['matices']) == 6 for card in cards)
        original = call('/api/tablero/bienestar/tratamiento')['data']
        call('/api/tablero/bienestar/tratamiento', {'tratamiento': 'neutro'}, 'PUT')
        assert call('/api/tablero/bienestar/tratamiento')['data']['tratamiento'] == 'neutro'
        call('/api/tablero/bienestar/tratamiento', original, 'PUT')
        reminder_id, favorite_id, emotion_id = (str(uuid.uuid4()) for _ in range(3))
        today = date.today().isoformat()
        reminder = {'nombre': 'Prueba instalación docente', 'hora': '12:00', 'tipo': 'actividad',
                    'repeticion': 'una', 'inicio': today, 'fin': today}
        favorite = {'nombre': 'Prueba docente', 'capas': [{'pista': 'lluvia', 'volumen': 50}], 'volumen': 60, 'duracion': 10}
        try:
            call('/api/tablero/recordatorios/' + reminder_id, reminder, 'PUT')
            assert any(row['id'] == reminder_id for row in call('/api/tablero/recordatorios')['data'])
            call('/api/tablero/bienestar/favoritos/' + favorite_id, favorite, 'PUT')
            assert any(row['id'] == favorite_id for row in call('/api/tablero/bienestar/favoritos')['data'])
            call('/api/tablero/emociones/' + emotion_id,
                 {'group': [{'core': 'Calma', 'subs': ['Tranquilo'], 'fine': ['Sereno'], 'intensity': 5,
                             'note': 'Registro sintético de verificación de instalación.'}]}, 'PUT')
            assert any(any(e['note'] == 'Registro sintético de verificación de instalación.' for e in row['group'])
                       for row in call('/api/tablero/emociones')['data'])
            call('/api/tablero/resumen-semanal')
            assert call('/api/youtube/status')['data']['restrictedCatalog'] is True
            chat = call('/api/chat/status')['data']
            if cfg.get('GROQ_ENABLED') != 'true':
                assert chat['enabled'] is False
        finally:
            call('/api/tablero/recordatorios/' + reminder_id, method='DELETE')
            call('/api/tablero/bienestar/favoritos/' + favorite_id, method='DELETE')
    finally:
        call('/api/auth/logout', {}, 'POST')
    call('/api/tablero/emociones', expected=401)
    print('OK: acceso, catálogo 6×6, perfil, agenda MariaDB, emociones/favoritos MongoDB, resumen, audio, rutas privadas y revocación.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('modo', choices=['docker', 'nativo'])
    parser.add_argument('--url', default='http://localhost:8088')
    args = parser.parse_args()
    try:
        verify(args.modo, args.url)
    except (AssertionError, ValueError, OSError, KeyError) as error:
        # Las aserciones contienen solo rutas y estados, nunca cuerpos ni credenciales.
        raise SystemExit(str(error) if isinstance(error, AssertionError) else 'Verificación fallida. Revisa arranque y configuración local.')
