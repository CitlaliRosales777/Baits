"""Detecta UTF-8 inválido y conversiones dobles antes de empaquetar la web."""
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main():
    errors = []
    checked = 0
    for name, prefix in [('moodsitto-acceso-fronted', 'fronted/fronted'), ('moodsitto-ha-api', 'apicore')]:
        repo = ROOT / name
        tracked = subprocess.check_output(['git', '-C', str(repo), 'ls-files', '-z', '--', prefix])
        for entry in tracked.split(b'\0'):
            if not entry:
                continue
            path = repo / entry.decode()
            if path.suffix not in ['.html', '.css', '.js', '.svg', '.php', '.txt']:
                continue
            checked += 1
            try:
                text = path.read_bytes().decode('utf-8-sig')
            except UnicodeDecodeError:
                errors.append({'file': str(path.relative_to(ROOT)), 'error': 'UTF8_INVALID'})
                continue
            if any(marker in text for marker in ['\u00c3', '\u00c2', '\ufffd', '\u00e2\u20ac']):
                errors.append({'file': str(path.relative_to(ROOT)), 'error': 'MOJIBAKE'})
            if path.suffix == '.html' and not re.search(r'charset=["\']?utf-8', text, re.I):
                errors.append({'file': str(path.relative_to(ROOT)), 'error': 'CHARSET_MISSING'})
    for page in ['recuperar.html', 'restablecer.html']:
        path = ROOT / 'moodsitto-acceso-fronted/fronted/fronted' / page
        text = path.read_text(encoding='utf-8')
        if 'contrase\u00f1a' not in text or 'sesi\u00f3n' not in text:
            errors.append({'file': page, 'error': 'SPANISH_RECOVERY_TEXT'})
    print(json.dumps({'Checked': checked, 'Errors': errors}))
    return bool(errors)


if __name__ == '__main__':
    raise SystemExit(main())
