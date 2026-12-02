"""Obtiene bucles CC0 y renderiza música original para reproducción nativa móvil."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import array
import hashlib
import json
import math
import shutil
import subprocess
import urllib.request
import wave

root = Path.cwd()
folder = root / 'moodsitto-acceso-fronted/fronted/fronted/audio'
folder.mkdir(exist_ok=True)
pairs = [('lluvia', 'rain'), ('mar', 'ocean'), ('bosque', 'forest'), ('rio', 'river'), ('fogata', 'campfire'), ('noche', 'night'), ('viento', 'wind')]
def download(pair):
    name, original = pair
    url = 'https://spritepilot.com/free-assets/sound-effects/ambient/' + original + '.mp3'
    data = subprocess.check_output(['curl.exe', '-fsSL', '-A', 'Mozilla/5.0', '--max-time', '40', url])
    assert len(data) > 10000 and not data.startswith(b'<')
    path = folder / (name + '.mp3')
    path.write_bytes(data)
    check = subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'json', str(path)])
    assert float(json.loads(check)['format']['duration']) > 10
    return dict(archivo=path.name, autor='SpritePilot', licencia='CC0 1.0', fuente=url, pagina='https://spritepilot.com/free-game-assets/sound-effects/ambient', sha256=hashlib.sha256(data).hexdigest())
with ThreadPoolExecutor(max_workers=4) as pool:
    sources = list(pool.map(download, pairs))

# Acordes originales con armónicos audibles en altavoces pequeños y unión suave.
sample_rate = 32000
seconds = 64
samples = array.array('h')
chords = [[146.83, 220, 261.63], [130.81, 196, 293.66], [174.61, 220, 261.63], [130.81, 196, 261.63]]
for i in range(sample_rate * seconds):
    t = i / sample_rate
    value = 0
    for step in range(-1, 8):
        relative = t - step * 8
        if 0 <= relative < 16:
            envelope = math.sin(math.pi * relative / 16) ** 2
            for freq in chords[step % 4]:
                value += envelope * (math.sin(2 * math.pi * freq * t) + .3 * math.sin(4 * math.pi * freq * t)) * .075
    value *= min(1, t / .08, (seconds - t) / .08)
    samples.append(int(max(-1, min(1, value)) * 32767))
wav = root / 'output/web/musica-original.wav'
with wave.open(str(wav), 'wb') as out:
    out.setnchannels(1)
    out.setsampwidth(2)
    out.setframerate(sample_rate)
    out.writeframes(samples.tobytes())
music = folder / 'musica.mp3'
subprocess.run(['ffmpeg', '-y', '-hide_banner', '-loglevel', 'error', '-i', str(wav), '-af', 'loudnorm=I=-20:TP=-2:LRA=7', '-codec:a', 'libmp3lame', '-b:a', '128k', str(music)], check=True)
sources.append(dict(archivo='musica.mp3', autor='Moodsitto', licencia='Original del proyecto', fuente='Acordes renderizados por preparar-sonidos.py; sin grabaciones de terceros', sha256=hashlib.sha256(music.read_bytes()).hexdigest()))
# Unifica la sonoridad y conserva trazabilidad del archivo de origen, sin cambiar su licencia.
for entry in sources:
    source=folder/entry['archivo'];target=source.with_name(source.stem+'-nivel.mp3')
    subprocess.run(['ffmpeg','-y','-hide_banner','-loglevel','error','-i',str(source),'-af','loudnorm=I=-18:TP=-2:LRA=7','-codec:a','libmp3lame','-b:a','128k',str(target)],check=True)
    entry['sha256Original']=entry['sha256'];target.replace(source)
    entry['sha256']=hashlib.sha256(source.read_bytes()).hexdigest()
    entry['edicion']='Normalización de sonoridad a -18 LUFS, pico verdadero máximo -2 dBTP; MP3 128 kbps.'
(folder / 'creditos.json').write_text(json.dumps(dict(fecha='2026-12-02', sonidos=sources), ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print('OCHO_MP3_VERIFICADOS', sum(p.stat().st_size for p in folder.glob('*.mp3')))
