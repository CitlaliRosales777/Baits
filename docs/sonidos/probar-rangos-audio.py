"""Comprueba bytes reales, MIME, límites y aislamiento de los routers de audio."""
import json
from pathlib import Path
import sys
import urllib.error
import urllib.request

base=sys.argv[1] if len(sys.argv)>1 else 'http://localhost:5500'
source=Path('moodsitto-acceso-fronted/fronted/fronted/audio/lluvia.mp3').read_bytes()
def request(path,headers=None,method='GET'):
    req=urllib.request.Request(base+path,headers=headers or {},method=method)
    try:
        response=urllib.request.urlopen(req,timeout=20)
    except urllib.error.HTTPError as error:
        response=error
    with response:return response.status,dict(response.headers),response.read()
for header,status,expected in [('bytes=0-1',206,source[:2]),('bytes=100-199',206,source[100:200]),('bytes=-16',206,source[-16:]),('bytes='+str(len(source)-6)+'-',206,source[-6:]),('bytes=9999999-',416,b''),('bytes=20-10',416,b''),('bytes=-0',416,b'')]:
    code,headers,data=request('/audio/lluvia.mp3',{'Range':header})
    assert code==status,(header,code)
    if status==206:
        assert data==expected and headers['Content-Type']=='audio/mpeg'
    else:
        assert headers['Content-Range']=='bytes */'+str(len(source))
code,headers,data=request('/audio/lluvia.mp3',method='HEAD')
assert code==200 and not data and int(headers['Content-Length'])==len(source)
assert request('/audio/creditos.json')[0]==200
assert request('/config.json')[0]==404
assert request('/.env')[0]==404
print(json.dumps(dict(base=base,status='APROBADO',byteRangesAndSuffixAndInvalid=True,mimeAndHead=True,onlyCreditsJsonPublic=True)))
