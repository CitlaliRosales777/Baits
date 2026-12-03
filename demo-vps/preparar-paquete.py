"""Empaqueta exclusivamente fuentes seguidas por Git; jamás .env, claves ni fixtures."""
import hashlib
import io
import json
import subprocess
import tarfile
from pathlib import Path

WORKSPACE = Path(__file__).resolve().parents[2]


def files(repo, prefix):
    raw = subprocess.check_output(['git', '-C', str(repo), 'ls-files', '-z', '--', prefix])
    return [Path(p.decode()) for p in raw.split(b'\0') if p]


def main():
    # La comprobación precede al paquete para no propagar caracteres dañados al VPS.
    subprocess.run([__import__('sys').executable, str(Path(__file__).with_name('verificar-texto.py'))], check=True)
    output = WORKSPACE / 'output/web'
    output.mkdir(parents=True, exist_ok=True)
    target = output / 'moodsitto-demo.tar.gz'
    ui = WORKSPACE / 'moodsitto-acceso-fronted'
    api = WORKSPACE / 'moodsitto-ha-api'
    manifest = []
    with tarfile.open(target, 'w:gz') as archive:
        for repo, prefix, destination in [(ui, 'fronted/fronted', 'web'), (api, 'apicore', 'apicore')]:
            for rel in files(repo, prefix):
                if repo == api and (rel.suffix not in ['.php', '.txt'] or 'tests' in rel.parts):
                    continue
                source = repo / rel
                if not source.resolve().is_relative_to(repo.resolve()) or '.env' in source.name:
                    raise RuntimeError('Archivo fuera del paquete permitido')
                name = Path(destination) / rel.relative_to(prefix)
                data = source.read_bytes()
                info = tarfile.TarInfo(name.as_posix())
                info.size = len(data)
                info.mode = 0o644
                archive.addfile(info, io.BytesIO(data))
                manifest.append({'path': name.as_posix(), 'sha256': hashlib.sha256(data).hexdigest()})
        data = json.dumps(['100.94.145.63:4006', '100.112.196.81:4006']).encode()
        info = tarfile.TarInfo('apicore/api/v1/php/Core/database-endpoints.json')
        info.size, info.mode = len(data), 0o644
        archive.addfile(info, io.BytesIO(data))
    report = {'sha256': hashlib.sha256(target.read_bytes()).hexdigest(), 'files': manifest}
    (output / 'moodsitto-demo.manifest.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps({'Package': str(target), 'Files': len(manifest), 'SecretsIncluded': False}))


if __name__ == '__main__':
    main()
