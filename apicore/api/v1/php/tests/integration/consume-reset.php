<?php
declare(strict_types=1);
/** Proceso auxiliar para ensayar dos consumos realmente concurrentes en la DB desechable. */
require dirname(__DIR__, 2) . '/Core/Autoloader.php';
try {
    $cfg = json_decode(stream_get_contents(STDIN), true, 8, JSON_THROW_ON_ERROR);
    $pdo = new PDO('mysql:host=127.0.0.1;port=13368;dbname=apicore;charset=utf8mb4', 'root', $cfg['password'], [PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION, PDO::ATTR_EMULATE_PREPARES => false]);
    $pdo->exec("SET time_zone='+00:00'");
    (new Apicore\Models\PasswordReset($pdo))->consume($cfg['token'], Apicore\Core\Security::hashPassword('Concurrente-2026!'));
    echo 'accepted';
} catch (ValueError) {
    echo 'rejected';
} catch (Throwable $error) {
    echo 'failed:' . get_class($error) . ':' . ($error instanceof PDOException ? ($error->errorInfo[1] ?? 0) : 0); exit(1);
}
