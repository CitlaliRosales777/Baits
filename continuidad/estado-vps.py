"""Estado SQL del tercer nodo; exporta solo campos de salud, nunca credenciales."""
import json
import re
from datetime import datetime, timezone
from importlib.util import spec_from_file_location, module_from_spec
from pathlib import Path

spec = spec_from_file_location('backup', Path(__file__).with_name('respaldo-externo.py'))
backup = module_from_spec(spec)
spec.loader.exec_module(backup)

try:
    identity = backup.sql('SELECT @@server_id,@@read_only,VERSION();').decode().strip().split('\t')
    raw = backup.sql('SHOW ALL SLAVES STATUS\\G', headers=True).decode()
    fields = dict(re.findall(r'^\s*(Slave_IO_Running|Slave_SQL_Running|Seconds_Behind_Master|Master_Host|Using_Gtid|Last_IO_Errno|Last_SQL_Errno):\s*(.*?)\s*$', raw, re.M))
    replica_healthy = identity[1] == '1' and all(fields.get(k) == v for k, v in {
        'Slave_IO_Running':'Yes', 'Slave_SQL_Running':'Yes', 'Seconds_Behind_Master':'0',
        'Last_IO_Errno':'0', 'Last_SQL_Errno':'0'}.items())
    good = identity[0] == '3' and (identity[1] == '0' or replica_healthy)
    print(json.dumps({'ObservedAtUtc': datetime.now(timezone.utc).isoformat(),
                      'Status':'APROBADO' if good else 'PENDIENTE', 'Target':'VPS / 100.94.145.63',
                      'ServerId':identity[0], 'ReadOnly':identity[1], 'Role':'Primario' if identity[1]=='0' else 'Replica', 'Version':identity[2], 'Replication':fields}))
except Exception:
    print(json.dumps({'Status':'BLOQUEADO','Summary':'No se pudo consultar la réplica SQL del VPS.'}))
