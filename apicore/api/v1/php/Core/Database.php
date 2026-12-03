<?php
declare(strict_types=1);

namespace Apicore\Core;

use PDO;
use RuntimeException;
use JsonException;

require_once __DIR__ . '/PdoFailover.php';

/** Una conexión por solicitud; la conmutación se limita al inicio de una conexión nueva. */
final class Database
{
    private static ?PDO $connection = null;

    public static function connection(): PDO
    {
        if (self::$connection instanceof PDO) {
            return self::$connection;
        }
        $settings = Settings::instance();
        try {
            $path = __DIR__ . '/database-endpoints.json';
            $endpoints = $settings->DB_ENDPOINTS !== ''
                ? explode(',', $settings->DB_ENDPOINTS)
                : (is_file($path)
                ? json_decode((string) file_get_contents($path), true, 8, JSON_THROW_ON_ERROR)
                : [($settings->DB_HOST === 'localhost' ? '127.0.0.1' : $settings->DB_HOST) . ':' . $settings->DB_PORT]);
            if (!is_array($endpoints) || count($endpoints) < 1 || count($endpoints) > 4) {
                throw new RuntimeException('Invalid database endpoints');
            }
            return self::$connection = PdoFailover::connect($endpoints, $settings->DB_NAME, $settings->DB_USER, $settings->DB_PASSWORD);
        } catch (RuntimeException | JsonException) {
            // No devuelve al navegador nombres de servidores ni detalles de autenticación.
            throw new ServiceUnavailableError('Database unavailable');
        }
    }
}
