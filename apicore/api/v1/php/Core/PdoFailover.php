<?php
declare(strict_types=1);

namespace Apicore\Core;

use PDO;
use PDOException;
use RuntimeException;

/** Elige un proxy disponible al conectar. Nunca reenvía una consulta o transacción fallida. */
final class PdoFailover
{
    public static function connect(array $endpoints, string $database, string $user, string $password, bool $requireWritable = true): PDO
    {
        foreach ($endpoints as $endpoint) {
            if (!is_string($endpoint) || !preg_match('/^([a-zA-Z0-9._-]+):([0-9]{1,5})$/D', $endpoint, $parts)) {
                throw new RuntimeException('Invalid database endpoint configuration');
            }
            $port = (int) $parts[2];
            if ($port < 1 || $port > 65535) {
                throw new RuntimeException('Invalid database port');
            }
            try {
                $pdo = new PDO(sprintf('mysql:host=%s;port=%d;dbname=%s;charset=utf8mb4', $parts[1], $port, $database), $user, $password, [
                    PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
                    PDO::ATTR_EMULATE_PREPARES => false,
                    PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
                    PDO::ATTR_TIMEOUT => 2,
                ]);
                // Un proxy que solo anuncia una réplica no debe aceptar operaciones de aplicación.
                if ($requireWritable && (int) $pdo->query('SELECT @@read_only')->fetchColumn() !== 0) {
                    continue;
                }
                $pdo->exec("SET time_zone = '+00:00'");
                return $pdo;
            } catch (PDOException $error) {
                // Una contraseña o permiso incorrecto debe corregirse, no provocar reintentos ciegos.
                if (in_array((int) ($error->errorInfo[1] ?? 0), [1044, 1045], true)) {
                    throw new RuntimeException('Database authentication failed');
                }
            }
        }
        throw new RuntimeException('No writable database endpoint available');
    }
}
