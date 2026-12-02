<?php
declare(strict_types=1);

namespace Apicore\Models;

use Apicore\Core\Database;
use Apicore\Core\PasswordResetCrypto;
use PDO;
use Throwable;
use ValueError;

/** Tokens, límites y correo se confirman juntos en el escritor MariaDB observado. */
final class PasswordReset
{
    public function __construct(private ?PDO $db = null)
    {
        $this->db ??= Database::connection();
    }

    private function execute(string $sql, array $values = []): \PDOStatement
    {
        $statement = $this->db->prepare($sql);
        $statement->execute($values);
        return $statement;
    }

    /** Los presupuestos también se cobran a cuentas inexistentes, sin revelar su existencia. */
    private function budget(string $key, int $seconds, int $limit): bool
    {
        $bucket = intdiv(time(), $seconds);
        $hash = hash('sha256', $key . ':' . $seconds . ':' . $bucket);
        $this->execute('INSERT INTO password_reset_limits (BucketHash, Attempts, ExpiresAt) VALUES (?,1,DATE_ADD(UTC_TIMESTAMP(), INTERVAL ? SECOND)) ON DUPLICATE KEY UPDATE Attempts=Attempts+1', [$hash, $seconds * 2]);
        return (int) $this->execute('SELECT Attempts FROM password_reset_limits WHERE BucketHash=?', [$hash])->fetchColumn() <= $limit;
    }

    public function request(string $email, string $ip, string $url, string $key): void
    {
        $this->db->beginTransaction();
        try {
            // Orden de bloqueo común para no interbloquear solicitudes concurrentes.
            $globalHour = $this->budget('global', 3600, 20);
            $globalDay = $this->budget('global', 86400, 28);
            $address = $this->budget('email:' . $email, 3600, 3);
            $origin = $this->budget('ip:' . $ip, 3600, 20);
            if ($globalHour && $globalDay && $address && $origin) {
                $user = $this->execute("SELECT UserId,Email,Password FROM users WHERE Email=? AND UserStatus='Active' FOR UPDATE", [$email])->fetch(PDO::FETCH_ASSOC);
                if ($user) {
                    $id = (int) $user['UserId'];
                    // La dirección se toma de la cuenta, jamás de un destinatario arbitrario.
                    $token = bin2hex(random_bytes(32));
                    $this->execute('UPDATE password_resets SET ConsumedAt=UTC_TIMESTAMP() WHERE UserId=? AND ConsumedAt IS NULL', [$id]);
                    $this->execute("UPDATE password_reset_outbox SET State='cancelled',Payload=NULL WHERE UserId=? AND State IN ('pending','sending')", [$id]);
                    $accountHash = hash('sha256', strtolower($user['Email']) . "\0" . $user['Password']);
                    $this->execute('INSERT INTO password_resets (UserId,TokenHash,AccountHash,ExpiresAt) VALUES (?,?,?,DATE_ADD(UTC_TIMESTAMP(), INTERVAL 15 MINUTE))', [$id, hash('sha256', $token), $accountHash]);
                    $resetId = $this->db->lastInsertId();
                    $payload = PasswordResetCrypto::seal(['to' => $user['Email'], 'url' => $url . '#token=' . $token], $key);
                    $this->execute('INSERT INTO password_reset_outbox (ResetId,UserId,Payload,ExpiresAt) VALUES (?,?,?,DATE_ADD(UTC_TIMESTAMP(), INTERVAL 15 MINUTE))', [$resetId, $id, $payload]);
                }
            }
            $this->db->commit();
        } catch (Throwable $error) {
            if ($this->db->inTransaction()) $this->db->rollBack();
            throw $error; // No se reintenta una escritura cuyo commit podría ser incierto.
        }
    }

    public function consume(string $token, string $passwordHash): void
    {
        // Fuera de la transacción: evita crear un snapshot anterior al bloqueo del usuario.
        // MariaDB 11.8 rechaza una lectura FOR UPDATE de una fila cambiada desde ese snapshot (1020).
        $userId = $this->execute('SELECT UserId FROM password_resets WHERE TokenHash=?', [hash('sha256', $token)])->fetchColumn();
        $this->db->beginTransaction();
        try {
            // El usuario siempre se bloquea antes que sus tokens; la validez se relee bajo bloqueo.
            $user = $userId ? $this->execute('SELECT UserId,UserStatus,Email,Password FROM users WHERE UserId=? FOR UPDATE', [$userId])->fetch(PDO::FETCH_ASSOC) : false;
            $reset = $this->execute('SELECT ResetId,AccountHash FROM password_resets WHERE TokenHash=? AND ConsumedAt IS NULL AND ExpiresAt>UTC_TIMESTAMP() FOR UPDATE', [hash('sha256', $token)])->fetch(PDO::FETCH_ASSOC);
            if (!$user || $user['UserStatus'] !== 'Active' || !$reset || !hash_equals($reset['AccountHash'], hash('sha256', strtolower((string) $user['Email']) . "\0" . $user['Password']))) {
                throw new ValueError('El enlace no es válido o ha vencido. Solicita uno nuevo.');
            }
            $this->execute('UPDATE users SET Password=? WHERE UserId=?', [$passwordHash, $userId]);
            $this->execute('DELETE FROM users_tokens WHERE UserId=?', [$userId]);
            $this->execute('UPDATE password_resets SET ConsumedAt=UTC_TIMESTAMP() WHERE UserId=? AND ConsumedAt IS NULL', [$userId]);
            $this->execute("UPDATE password_reset_outbox SET State='cancelled',Payload=NULL WHERE UserId=? AND State IN ('pending','sending')", [$userId]);
            $this->db->commit();
        } catch (Throwable $error) {
            if ($this->db->inTransaction()) $this->db->rollBack();
            throw $error;
        }
    }
}
