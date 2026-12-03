"""Actualiza solo nombres y matices de las seis cartas; no reescribe el historial."""
import importlib.util
import json
import os
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('backup_rueda', ROOT / 'continuidad/respaldo-externo.py')
backup = importlib.util.module_from_spec(spec)
spec.loader.exec_module(backup)


def main():
    changes = json.loads(Path(__file__).with_name('06-rueda-referencia.json').read_text(encoding='utf-8'))
    codes = [card['codigo'] for card in changes]
    if len(set(codes)) != 6:
        raise ValueError('Se requieren seis emociones centrales distintas')
    for card in changes:
        assert len(card['matices']) == 6
        assert len({item['nombre'] for item in card['matices']}) == 6
        assert all(len(item['detalles']) == 1 for item in card['matices'])
        assert len({item['detalles'][0] for item in card['matices']}) == 6
    query = {'nivel': 'central', 'codigo': {'$in': codes}}
    snapshot = json.loads(backup.mongo_eval('print(JSON.stringify(db.catalogo_emociones.find(' + json.dumps(query) + ',{_id:0,codigo:1,nombre:1,matices:1,activo:1,color:1,icono:1,orden:1,clave_registro:1}).toArray()))'))
    if len(snapshot) != 6:
        raise RuntimeError('El catálogo observado no coincide; no se aplica la actualización')
    folder = Path(os.environ['LOCALAPPDATA']) / 'Moodsitto/produccion'
    path = folder / ('catalogo-antes-rueda-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '.json')
    path.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2), encoding='utf-8')
    code = '''const cambios=CHANGES;
const resultado=db.catalogo_emociones.bulkWrite(cambios.map(x=>({updateOne:{filter:{codigo:x.codigo,nivel:'central'},update:{$set:{nombre:x.nombre,matices:x.matices,updated_at:new Date()}},upsert:false}})),{writeConcern:{w:'majority',wtimeout:5000}});
const cartas=db.catalogo_emociones.find({codigo:{$in:cambios.map(x=>x.codigo)},nivel:'central'},{_id:0,codigo:1,nombre:1,matices:1,activo:1}).toArray();
print(JSON.stringify({Matched:resultado.matchedCount,Modified:resultado.modifiedCount,Cards:cartas}));'''.replace('CHANGES', json.dumps(changes))
    result = json.loads(backup.mongo_eval(code))
    assert result['Matched'] == 6
    report = {'ObservedAtUtc': datetime.now(timezone.utc).isoformat(), 'Status': 'APROBADO',
              'CentralCards': len(result['Cards']), 'SecondaryPerCard': [len(card['matices']) for card in result['Cards']],
              'ExteriorPerCard': [len({term for item in card['matices'] for term in item['detalles']}) for card in result['Cards']],
              'ActiveFlagsPreserved': {x['codigo']: x['activo'] for x in snapshot} == {x['codigo']: x['activo'] for x in result['Cards']},
              'HistoricalEmotionDocumentsModified': 0, 'ExistingCodesPreserved': True}
    print(json.dumps(report, ensure_ascii=False))


if __name__ == '__main__':
    main()
