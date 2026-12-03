#!/bin/sh
# Diagnóstico de solo lectura: nunca instala plugins en la instancia operativa.
set -eu
hostname
uname -sr
free -m
df -h /
docker ps --format '{{.Names}} {{.Status}}'
docker exec moodsitto-mariadb-vps sh -c '
  mariadbd --version
  ls /usr/lib/mysql/plugin/ha_spider* /usr/lib/mysql/plugin/ha_federated* /usr/lib/mysql/plugin/ha_connect* 2>/dev/null || true
  MYSQL_PWD="$MARIADB_ROOT_PASSWORD" mariadb -uroot --batch -e "SELECT @@hostname, @@server_id, VERSION(); SHOW ENGINES; SHOW PLUGINS;"
'
