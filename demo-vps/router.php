<?php
declare(strict_types=1);

/** Origen privado de la exposición: archivos públicos y API separados físicamente. */
header('X-Content-Type-Options: nosniff');
header('Referrer-Policy: no-referrer');
header('X-Robots-Tag: noindex, nofollow');
$path = parse_url($_SERVER['REQUEST_URI'] ?? '/', PHP_URL_PATH) ?: '/';
if ($path === '/api' || str_starts_with($path, '/api/')) {
    // Solo cloudflared/local pueden alcanzar este listener de loopback.
    $peer = $_SERVER['REMOTE_ADDR'] ?? '';
    $forwarded = $_SERVER['HTTP_CF_CONNECTING_IP'] ?? '';
    if (in_array($peer, ['127.0.0.1', '::1'], true) && filter_var($forwarded, FILTER_VALIDATE_IP)) {
        $_SERVER['REMOTE_ADDR'] = $forwarded;
    }
    $_SERVER['REQUEST_URI'] = substr($_SERVER['REQUEST_URI'], 4) ?: '/';
    require __DIR__ . '/current/apicore/api/v1/php/index.php';
    return;
}

$method = $_SERVER['REQUEST_METHOD'] ?? 'GET';
if (!in_array($method, ['GET', 'HEAD'], true)) {
    http_response_code(405);
    header('Allow: GET, HEAD');
    return;
}
$root = realpath(__DIR__ . '/current/web');
$relative = rawurldecode($path === '/' ? 'index.html' : ltrim($path, '/'));
$types = ['html'=>'text/html; charset=UTF-8','css'=>'text/css; charset=UTF-8',
          'js'=>'application/javascript; charset=UTF-8','svg'=>'image/svg+xml',
          'png'=>'image/png','webp'=>'image/webp','jpg'=>'image/jpeg','jpeg'=>'image/jpeg',
          'ico'=>'image/x-icon','otf'=>'font/otf','woff'=>'font/woff','woff2'=>'font/woff2'];
$file = !str_contains($relative, "\0") && !preg_match('#(^|/)\.#', $relative)
    ? realpath($root . '/' . $relative) : false;
$extension = strtolower(pathinfo($relative, PATHINFO_EXTENSION));
if (!$file || !is_file($file) || !str_starts_with($file, $root . DIRECTORY_SEPARATOR) ||
    !isset($types[$extension]) || $extension !== strtolower(pathinfo($file, PATHINFO_EXTENSION))) {
    http_response_code(404);
    header('Cache-Control: no-store');
    return;
}
header('Content-Type: ' . $types[$extension]);
header('Cache-Control: ' . ($extension === 'html' ? 'no-cache' : 'public, max-age=60, must-revalidate'));
header('Content-Length: ' . filesize($file));
if ($method === 'GET') readfile($file);
