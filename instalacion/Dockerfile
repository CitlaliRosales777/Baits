# Imagen de evaluación: el mismo código PHP que se ejecuta en la opción nativa.
FROM php:8.3-cli-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends libonig-dev libssl-dev pkg-config \
    && docker-php-ext-install pdo_mysql mbstring \
    && pecl install mongodb-2.1.11 && docker-php-ext-enable mongodb \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY apicore/api/v1/php /app/apicore/api/v1/php
COPY fronted/fronted /app/fronted/fronted
COPY fronted/router-local.php /app/fronted/router-local.php
COPY mariadb/estructura /app/mariadb/estructura
COPY mongodb/colecciones/cartas-iniciales.json /app/mongodb/colecciones/cartas-iniciales.json
COPY instalacion /app/instalacion
RUN mkdir -p /app/apicore/api/v1/php/logs && chown -R www-data:www-data /app/apicore/api/v1/php/logs
USER www-data
CMD ["php", "instalacion/servir.php"]
