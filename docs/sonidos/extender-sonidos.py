"""Genera versiones de diez minutos con uniones cruzadas y extremos suaves, sin añadir grabaciones ajenas."""
import hashlib
import json
from pathlib import Path
import subprocess
import numpy as np

folder=Path(__file__).resolve().parents[2]/'fronted/fronted/audio'
credits=folder/'creditos.json';data=json.loads(credits.read_text(encoding='utf-8'));rate=32000;total=rate*600
for entry in data['sonidos']:
    if entry.get('duracionSegundos')==600:
        if not entry.get('fundidoPosterior'):
            source=folder/entry['archivo'];target=source.with_name(source.stem+'-fundido.mp3')
            # El fundido se aplica después de normalizar: el control automático de ganancia no puede deshacerlo.
            subprocess.run(['ffmpeg','-y','-hide_banner','-loglevel','error','-i',str(source),'-af','afade=t=in:st=0:d=1,afade=t=out:st=597:d=3','-codec:a','libmp3lame','-b:a','96k',str(target)],check=True)
            target.replace(source);entry['sha256']=hashlib.sha256(source.read_bytes()).hexdigest();entry['fundidoPosterior']=True
            credits.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
            print(entry['archivo']+': fundido final confirmado',flush=True)
        continue
    source=folder/entry['archivo'];old_hash=hashlib.sha256(source.read_bytes()).hexdigest()
    raw=subprocess.check_output(['ffmpeg','-hide_banner','-loglevel','error','-i',str(source),'-ar',str(rate),'-ac','1','-f','f32le','-'])
    samples=np.frombuffer(raw,dtype='<f4');overlap=min(int(rate*1.5),len(samples)//8)
    # La cola se cruza con la cabecera; el siguiente ciclo continúa justo donde acaba la transición.
    phase=np.linspace(0,np.pi/2,overlap,dtype=np.float32)
    seam=samples[-overlap:]*np.cos(phase)+samples[:overlap]*np.sin(phase)
    cycle=np.concatenate([samples[overlap:-overlap],seam])
    target=source.with_name(source.stem+'-largo.mp3')
    process=subprocess.Popen(['ffmpeg','-y','-hide_banner','-loglevel','error','-f','f32le','-ar',str(rate),'-ac','1','-i','pipe:0','-af','loudnorm=I=-18:TP=-2:LRA=7,afade=t=in:st=0:d=1,afade=t=out:st=597:d=3','-codec:a','libmp3lame','-b:a','96k',str(target)],stdin=subprocess.PIPE)
    try:
        position=0
        while position<total:
            length=min(len(cycle),total-position);block=cycle[:length].copy();indices=np.arange(position,position+length,dtype=np.float32)
            # Un segundo de entrada y tres de salida evitan saltos al comenzar o repetir el archivo largo.
            envelope=np.minimum(1,np.minimum(indices/rate,(total-1-indices)/(rate*3)))
            block*=np.clip(envelope,0,1);process.stdin.write(block.astype('<f4').tobytes());position+=length
        process.stdin.close();assert process.wait()==0
    except BaseException:
        process.kill();process.wait();raise
    target.replace(source);entry['sha256VersionAnterior']=old_hash;entry['sha256']=hashlib.sha256(source.read_bytes()).hexdigest();entry['duracionSegundos']=600
    entry['edicion']+=' Extensión a 10 minutos, uniones con cruce de 1,5 s, entrada de 1 s y salida de 3 s; MP3 mono 96 kbps.'
    entry['fundidoPosterior']=True
    credits.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
    print(entry['archivo']+': 10 minutos preparados',flush=True)
