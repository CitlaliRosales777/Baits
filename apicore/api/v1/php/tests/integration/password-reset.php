<?php
declare(strict_types=1);
/** Ensayo explícito sobre un contenedor desechable; nunca usa Settings ni la DB real. */
require dirname(__DIR__, 2) . '/Core/Autoloader.php';
use Apicore\Core\PasswordResetCrypto;
use Apicore\Core\Security;
use Apicore\Models\PasswordReset;

try {
    $cfg = json_decode(stream_get_contents(STDIN), true, 8, JSON_THROW_ON_ERROR);
    $pdo = new PDO('mysql:host=127.0.0.1;port=13368;dbname=apicore;charset=utf8mb4', 'root', $cfg['password'], [PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION, PDO::ATTR_EMULATE_PREPARES => false]);
    $pdo->exec("SET time_zone='+00:00'");
    $assert = static function (bool $ok, string $label): void { if (!$ok) throw new RuntimeException($label); echo 'PASS ' . $label . PHP_EOL; };
    $key = random_bytes(32);
    $url = 'https://example.invalid/restablecer.html';
    $pdo->prepare("INSERT INTO users (Username,Password,Name,PaternalSurname,Email,UserStatus) VALUES (?,?,?,?,?,'Active')")->execute(['resetqa', Security::hashPassword('Anterior-2026!'), 'Prueba', 'Recuperacion', 'resetqa@example.invalid']);
    $user = (int) $pdo->lastInsertId();
    $reset = new PasswordReset($pdo);
    $reset->request('absent@example.invalid', 'test-ip', $url, $key);
    $assert((int) $pdo->query('SELECT COUNT(*) FROM password_reset_outbox')->fetchColumn() === 0, 'cuenta desconocida no genera correo');
    $readToken = static function () use ($pdo, $key): string {
        $raw = base64_decode($pdo->query('SELECT Payload FROM password_reset_outbox ORDER BY MailId DESC LIMIT 1')->fetchColumn());
        $data = json_decode(openssl_decrypt(substr($raw,12,-16), 'aes-256-gcm', $key, OPENSSL_RAW_DATA, substr($raw,0,12), substr($raw,-16), PasswordResetCrypto::AAD), true);
        return substr($data['url'], strpos($data['url'], '#token=') + 7);
    };
    $reset->request('resetqa@example.invalid', 'test-ip', $url, $key);
    $first = $readToken();
    $assert((int) $pdo->query("SELECT COUNT(*) FROM password_resets WHERE TokenHash='" . hash('sha256', $first) . "'")->fetchColumn() === 1, 'solo se almacena el hash del token');
    $pdo->prepare('INSERT INTO users_tokens (UserId,TokenHash,TokenExpiration,TokenCreatedAt) VALUES (?,?,DATE_ADD(UTC_TIMESTAMP(),INTERVAL 1 HOUR),UTC_TIMESTAMP())')->execute([$user, 'old-session']);
    $reset->consume($first, Security::hashPassword('Nueva-frase-2026!'));
    $assert(Security::verifyPassword('Nueva-frase-2026!', $pdo->query('SELECT Password FROM users')->fetchColumn()), 'contraseña nueva verificada');
    $assert((int) $pdo->query('SELECT COUNT(*) FROM users_tokens')->fetchColumn() === 0, 'sesiones anteriores revocadas');
    $assert($pdo->query('SELECT Payload FROM password_reset_outbox LIMIT 1')->fetchColumn() === null, 'cola descarta enlace al consumirse');
    try { $reset->consume($first, Security::hashPassword('No-debe-guardar')); $assert(false, 'reuso rechazado'); } catch (ValueError) { $assert(true, 'reuso rechazado'); }
    $reset->request('resetqa@example.invalid', 'test-ip', $url, $key);
    $second = $readToken();
    $pdo->exec('UPDATE password_resets SET ExpiresAt=DATE_SUB(UTC_TIMESTAMP(),INTERVAL 1 SECOND) WHERE ConsumedAt IS NULL');
    try { $reset->consume($second, 'invalid-hash'); $assert(false, 'vencimiento rechazado'); } catch (ValueError) { $assert(true, 'vencimiento rechazado'); }
    $assert(Security::verifyPassword('Nueva-frase-2026!', $pdo->query('SELECT Password FROM users')->fetchColumn()), 'rechazo revierte toda la transacción');
    $reset->request('resetqa@example.invalid', 'test-ip', $url, $key);
    $third = $readToken();
    $reset->request('resetqa@example.invalid', 'test-ip', $url, $key);
    $assert((int) $pdo->query('SELECT COUNT(*) FROM password_resets')->fetchColumn() === 3, 'límite por cuenta evita un cuarto envío');
    // Una avería a mitad del consumo revierte contraseña, tokens y sesiones juntos.
    $pdo->prepare('INSERT INTO users_tokens (UserId,TokenHash,TokenExpiration,TokenCreatedAt) VALUES (?,?,DATE_ADD(UTC_TIMESTAMP(),INTERVAL 1 HOUR),UTC_TIMESTAMP())')->execute([$user, 'rollback-session']);
    $pdo->exec("CREATE TRIGGER reset_qa_failure BEFORE DELETE ON users_tokens FOR EACH ROW SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='synthetic failure'");
    try { $reset->consume($third, Security::hashPassword('No-debe-quedar-2026!')); $assert(false, 'fallo inyectado revierte'); } catch (PDOException) { $assert(true, 'fallo inyectado revierte'); }
    $pdo->exec('DROP TRIGGER reset_qa_failure');
    $assert(Security::verifyPassword('Nueva-frase-2026!', $pdo->query('SELECT Password FROM users WHERE UserId=' . $user)->fetchColumn()), 'contraseña anterior conservada tras fallo');
    $assert((int) $pdo->query('SELECT COUNT(*) FROM users_tokens')->fetchColumn() === 1, 'sesión conservada tras rollback');
    $pdo->prepare("INSERT INTO users (Username,Password,Name,PaternalSurname,Email,UserStatus) VALUES (?,?,?,?,?,'Active')")->execute(['bindingqa', Security::hashPassword('Original-binding-2026!'), 'Prueba', 'Binding', 'binding@example.invalid']);
    $bindingId = (int) $pdo->lastInsertId();
    $reset->request('binding@example.invalid', 'test-ip', $url, $key);
    $bound = $readToken();
    $pdo->prepare('UPDATE users SET Email=? WHERE UserId=?')->execute(['changed@example.invalid', $bindingId]);
    try { $reset->consume($bound, 'must-not-write'); $assert(false, 'cambio de correo invalida enlace'); } catch (ValueError) { $assert(true, 'cambio de correo invalida enlace'); }
    $pdo->prepare('UPDATE users SET Email=?,Password=? WHERE UserId=?')->execute(['binding@example.invalid', Security::hashPassword('Changed-binding-2026!'), $bindingId]);
    try { $reset->consume($bound, 'must-not-write'); $assert(false, 'cambio de contraseña invalida enlace'); } catch (ValueError) { $assert(true, 'cambio de contraseña invalida enlace'); }
    // Este segundo usuario no debe dejar correo pendiente para el trabajador de la prueba.
    $pdo->prepare('DELETE FROM users WHERE UserId=?')->execute([$bindingId]);
    // Deja una solicitud para el ensayo interoperable Python; solo sale por un archivo privado de prueba.
    file_put_contents($cfg['fixture'], json_encode(['key' => base64_encode($key), 'token' => $third, 'user' => $user]));
    echo "INTEGRATION_OK\n";
} catch (Throwable $error) {
    // No se imprime una traza que pudiera contener contraseñas o argumentos del PDO.
    fwrite(STDERR, "INTEGRATION_FAILED: " . get_class($error) . "\n");
    exit(1);
}
