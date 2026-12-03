# Los plugins se instalan solo en la imagen aislada, nunca en servidores operativos.
FROM mariadb:11.8.6
RUN apt-get update \
    && version="$(dpkg-query -W -f='${Version}' mariadb-server)" \
    && apt-get install -y --no-install-recommends "mariadb-plugin-spider=$version" "mariadb-plugin-connect=$version" \
    && rm -rf /var/lib/apt/lists/*
