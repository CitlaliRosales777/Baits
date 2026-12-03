<?php
declare(strict_types=1);
/** Auxiliar CLI: emite un enlace solo para la cuenta sintética creada por el ensayo. */
try {
    $cfg = json_decode(stream_get_contents(STDIN), true, 12, JSON_THROW_ON_ERROR);
    require $cfg['apiRoot'] . '/Core/Autoloader.php';
    if (!preg_match('/^qar[a-f0-9]{10}$/D', $cfg['username']) || $cfg['email'] !== $cfg['username'] . '@example.invalid') {
        throw new RuntimeException('El ensayo exige su propia cuenta sintética.');
    }
    $pdo = Apicore\Core\PdoFailover::connect($cfg['endpoints'], 'apicore', $cfg['user'], $cfg['password']);
    $statement = $pdo->prepare('SELECT UserId FROM users WHERE Username=? AND Email=?');
    $statement->execute([$cfg['username'], $cfg['email']]);
    if ((int) $statement->fetchColumn() !== $cfg['userId']) throw new RuntimeException('Cuenta no coincide');
    $key = Apicore\Core\PasswordResetCrypto::key($cfg['queueKey']);
    (new Apicore\Models\PasswordReset($pdo))->request($cfg['email'], 'qa:' . $cfg['username'], 'https://example.invalid/restablecer.html', $key);
    $statement = $pdo->prepare("SELECT o.Payload,r.TokenHash FROM password_reset_outbox o JOIN password_resets r ON r.ResetId=o.ResetId WHERE o.UserId=? AND o.State='pending' ORDER BY o.MailId DESC LIMIT 1");
    $statement->execute([$cfg['userId']]);
    $row = $statement->fetch(PDO::FETCH_ASSOC);
    if (!$row) throw new RuntimeException('No se emitió la solicitud sintética');
    $raw = base64_decode($row['Payload'], true);
    $plain = openssl_decrypt(substr($raw, 12, -16), 'aes-256-gcm', $key, OPENSSL_RAW_DATA,
        substr($raw, 0, 12), substr($raw, -16), Apicore\Core\PasswordResetCrypto::AAD);
    $payload = json_decode($plain, true, 8, JSON_THROW_ON_ERROR);
    $token = substr($payload['url'], strpos($payload['url'], '#token=') + 7);
    if (!hash_equals($row['TokenHash'], hash('sha256', $token))) throw new RuntimeException('El hash no coincide');
    // Solo stdout privado del proceso padre; nunca imprimir esta salida en el informe.
    echo json_encode(['Token' => $token, 'EncryptedPayloadVerified' => true]);
} catch (Throwable) {
    fwrite(STDERR, 'No terminó la emisión sintética; detalles privados omitidos.');
    exit(1);
}
