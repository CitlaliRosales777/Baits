<?php
declare(strict_types=1);
// Un solo origen evita CORS y puertos diferentes entre frontend y API.
$path = parse_url($_SERVER['REQUEST_URI'] ?? '/', PHP_URL_PATH);
if ($path === '/api' || str_starts_with((string) $path, '/api/')) {
    $_SERVER['REQUEST_URI'] = substr($_SERVER['REQUEST_URI'], 4) ?: '/';
    require dirname(__DIR__) . '/apicore/api/v1/php/index.php';
    return;
}
$root = realpath(dirname(__DIR__) . '/fronted/fronted');
$relative = $path === '/' ? 'index.html' : ltrim(rawurldecode((string) $path), '/');
$file = str_contains($relative, "\0") ? false : realpath($root . '/' . $relative);
if ($file && str_starts_with($file, $root . DIRECTORY_SEPARATOR) && is_file($file)
    && strtolower(pathinfo($file, PATHINFO_EXTENSION)) === 'html') {
    if (!in_array($_SERVER['REQUEST_METHOD'], ['GET', 'HEAD'], true)) {
        http_response_code(405); return;
    }
    header('Content-Type: text/html; charset=UTF-8');
    header('Cache-Control: no-store');
    header('X-Content-Type-Options: nosniff');
    if ($_SERVER['REQUEST_METHOD'] !== 'HEAD') {
        echo preg_replace('/<head\b[^>]*>/i', '$0<meta name="moodsitto-api" content="/api">', file_get_contents($file), 1);
    }
    return;
}
// Conserva MIME, caché y solicitudes Range del audio; nunca sirve PHP ni archivos privados.
require dirname(__DIR__) . '/fronted/router-local.php';
