# Los plugins se instalan solo en la imagen aislada, nunca en servidores operativos.
FROM mariadb:11.8.6
RUN apt-get update \
    && apt-get install -y --no-install-recommends mariadb-plugin-spider \
    && rm -rf /var/lib/apt/lists/*
