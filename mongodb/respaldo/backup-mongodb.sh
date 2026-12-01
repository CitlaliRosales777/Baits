#!/usr/bin/env bash
# Genera el archivo de respaldo de MongoDB con oplog y suma SHA-256.
set -euo pipefail
umask 077
set -a
source /root/.moodsitto-secrets.env
set +a
# Database Tools lee la clave de un archivo temporal 0600, nunca de argv.
MOODSITTO_MONGO_CONFIG=$(mktemp /tmp/moodsitto-backup-auth.XXXXXX)
export MOODSITTO_MONGO_CONFIG
trap 'rm -f -- "$MOODSITTO_MONGO_CONFIG"' EXIT
python3 - <<'PY'
import json,os
with open(os.environ['MOODSITTO_MONGO_CONFIG'],'w') as file:
    file.write('password: '+json.dumps(os.environ['MONGO_ADMIN_PASS'])+'\n')
PY
DEST=/var/backups/moodsitto/mongodb
STAMP=$(date -u +%Y%m%dT%H%M%SZ)
FILE="${DEST}/moodsitto-${STAMP}.archive.gz"
install -d -o root -g root -m 0700 "${DEST}"

/usr/bin/mongodump --host 127.0.0.1 --port 27017 \
  --config "$MOODSITTO_MONGO_CONFIG" --username "${MONGO_ADMIN_USER}" \
  --authenticationDatabase admin --readPreference=secondaryPreferred --oplog \
  --archive="${FILE}" --gzip

test -s "${FILE}"
/usr/bin/mongorestore --archive="${FILE}" --gzip --dryRun >/dev/null
sha256sum "${FILE}" > "${FILE}.sha256"
find "${DEST}" -type f -name 'moodsitto-*.archive.gz*' -mtime +7 -delete
echo "Backup MongoDB verificado: ${FILE}"

