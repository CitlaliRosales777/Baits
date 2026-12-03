<?php
declare(strict_types=1);
// El inicializador verifica propiedad antes de cambiar las bases. Nunca borra datos.
try {
    require __DIR__ . '/inicializar.php';
} catch (Throwable $error) {
    // Ni las URI privadas ni los argumentos PDO aparecen en la terminal o en Docker logs.
    $message = get_class($error) === RuntimeException::class ? $error->getMessage()
        : 'No se pudo inicializar. Revisa conexión, permisos y extensiones de las bases locales.';
    fwrite(STDERR, $message . "\n");
    exit(1);
}
$bind = getenv('DOCENTE_BIND') ?: '127.0.0.1';
$port = (int) (getenv('DOCENTE_PORT') ?: 8088);
if (!in_array($bind, ['127.0.0.1', '0.0.0.0'], true) || $port < 1024 || $port > 65535) {
    throw new RuntimeException('Dirección o puerto de evaluación inválido');
}
$command = [PHP_BINARY, '-S', $bind . ':' . $port, '-t', dirname(__DIR__) . '/fronted/fronted', __DIR__ . '/router.php'];
echo "Moodsitto listo. Abre http://localhost:$port\n";
$child = proc_open($command, [STDIN, STDOUT, STDERR], $pipes, dirname(__DIR__));
if (!is_resource($child)) exit(1);
exit(proc_close($child));
