#!/usr/bin/env bash
# Valida la recuperación de las colecciones de moodsitto en el espacio de prueba.
set -euo pipefail
BACKUP=${1:?Uso: probar-restauracion.sh archivo.archive.gz}
umask 077
set -a
source /root/.moodsitto-secrets.env
set +a
MOODSITTO_MONGO_CONFIG=$(mktemp /tmp/moodsitto-restore-auth.XXXXXX)
export MOODSITTO_MONGO_CONFIG
trap 'rm -f -- "$MOODSITTO_MONGO_CONFIG"' EXIT
python3 - <<'PY'
import json,os
with open(os.environ['MOODSITTO_MONGO_CONFIG'],'w') as file:
    file.write('password: '+json.dumps(os.environ['MONGO_ADMIN_PASS'])+'\n')
PY
AUTH=(--config "$MOODSITTO_MONGO_CONFIG" --username "${MONGO_ADMIN_USER}" --authenticationDatabase admin)

[[ -s "${BACKUP}" ]] || { echo "Respaldo inexistente" >&2; exit 1; }
if [[ -f "${BACKUP}.sha256" ]]; then
  sha256sum --check --status "${BACKUP}.sha256"
fi

# Cada ejecución recupera los datos en su propio espacio de prueba.
RESTORE_DB="moodsitto_restore_test_${BASHPID}_${RANDOM}_${RANDOM}"
mongo_test() {
  # mongosh utiliza las variables protegidas del entorno para autenticar.
  local code=${2:?Falta el código de verificación}
  local source_file status=0
  source_file=$(mktemp /tmp/moodsitto-restore-js.XXXXXX)
  cat > "$source_file" <<'JS'
    const c=new Mongo("mongodb://"+encodeURIComponent(process.env.MONGO_ADMIN_USER)+":"+encodeURIComponent(process.env.MONGO_ADMIN_PASS)+"@127.0.0.1:27017/?authSource=admin&directConnection=true");
    const db=c.getDB(process.env.MOODSITTO_RESTORE_DB);
JS
  printf '%s\n' "$code" >> "$source_file"
  MOODSITTO_RESTORE_DB="$RESTORE_DB" /usr/bin/mongosh --quiet --nodb --file "$source_file" || status=$?
  rm -f -- "$source_file"
  return "$status"
}
mongo_test --eval 'if (db.getCollectionNames().length) quit(1)'
cleanup() {
  local previous=$? cleanup_status=0
  set +e
  mongo_test --eval 'if (!db.dropDatabase().ok) quit(1)' >/dev/null
  cleanup_status=$?
  rm -f -- "$MOODSITTO_MONGO_CONFIG"
  if [[ "$previous" -ne 0 ]]; then exit "$previous"; fi
  exit "$cleanup_status"
}
trap cleanup EXIT
/usr/bin/mongorestore --host 127.0.0.1 "${AUTH[@]}" --archive="${BACKUP}" --gzip \
  --nsInclude='moodsitto.*' --nsFrom='moodsitto.*' --nsTo="${RESTORE_DB}.*"

mongo_test --eval '
  const names = db.getCollectionNames();
  const required = ["catalogo_emociones", "registros_emocionales", "resumenes_emocionales", "auditoria_documental"];
  const missing = required.filter(name => !names.includes(name));
  if (missing.length) {
    print("Faltan las colecciones: " + missing.join(", "));
    quit(1);
  }
  print("Restauración MongoDB aislada aprobada: 4 colecciones base.");
  print("Historial APIcore: " + (names.includes("historial_emociones_apicore") ? "presente" : "ausente en esta copia"));
'
