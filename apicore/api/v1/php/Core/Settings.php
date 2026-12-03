<?php
declare(strict_types=1);

namespace Apicore\Core;

use DateTimeZone;
use Exception;
use ValueError;

/**
 * Settings: custom .env reader exposed as a single instance.
 *
 * Layer: core (cross-cutting). Real environment variables override the .env
 * file. It must never import from Controllers, Models or Routers.
 */
final class Settings
{
    private const REQUIRED = ['DB_NAME', 'DB_USER', 'DB_PASSWORD', 'JWT_SECRET'];

    public string $APP_HOST;
    public int $APP_PORT;
    public string $APP_TIMEZONE;
    public string $DB_HOST;
    public int $DB_PORT;
    public string $DB_NAME;
    public string $DB_USER;
    public string $DB_PASSWORD;
    public string $DB_ENDPOINTS;
    public string $MOODSITTO_MONGO_URI;
    public string $MOODSITTO_MONGO_DATABASE;
    public string $JWT_SECRET;
    public string $JWT_ALGORITHM;
    public int $TOKEN_LIFETIME_MINUTES;
    public int $TOKEN_MIN_REMAINING_MINUTES;
    public string $CORS_ALLOW_ORIGIN;
    public bool $GROQ_ENABLED;
    public string $GROQ_API_KEY;
    public string $GROQ_MODEL;
    public string $YOUTUBE_API_KEY;
    public bool $PASSWORD_RESET_ENABLED;
    public string $PASSWORD_RESET_URL;
    public string $PASSWORD_RESET_KEY;

    private static ?self $instance = null;

    public function __construct(?string $envPath = null)
    {
        $values = self::readEnvFile($envPath ?? dirname(__DIR__) . '/.env');

        // Real environment variable first, then the .env file, then the default
        $get = static function (string $key, ?string $default = null) use ($values): ?string {
            $env = getenv($key);
            if ($env !== false) {
                return $env;
            }
            return $values[$key] ?? $default;
        };

        $this->APP_HOST = $get('APP_HOST', 'localhost');
        $this->APP_PORT = (int) $get('APP_PORT', '8000');
        $this->APP_TIMEZONE = $get('APP_TIMEZONE', 'America/Tijuana');
        try {
            new DateTimeZone($this->APP_TIMEZONE);
        } catch (Exception) {
            throw new ValueError('APP_TIMEZONE is not a valid IANA timezone: ' . $this->APP_TIMEZONE);
        }
        $this->DB_HOST = $get('DB_HOST', 'localhost');
        $this->DB_PORT = (int) $get('DB_PORT', '3306');
        $this->DB_NAME = (string) $get('DB_NAME', '');
        $this->DB_USER = (string) $get('DB_USER', '');
        $this->DB_PASSWORD = (string) $get('DB_PASSWORD', '');
        // El despliegue portátil sobrescribe los destinos HA sin editar archivos de producción.
        $this->DB_ENDPOINTS = (string) $get('DB_ENDPOINTS', '');
        $this->MOODSITTO_MONGO_URI = (string) $get('MOODSITTO_MONGO_URI', '');
        $this->MOODSITTO_MONGO_DATABASE = (string) $get('MOODSITTO_MONGO_DATABASE', 'moodsitto');
        if (!preg_match('/^[a-zA-Z0-9_]{1,63}$/D', $this->MOODSITTO_MONGO_DATABASE)) {
            throw new ValueError('Invalid MongoDB database name');
        }
        $this->JWT_SECRET = (string) $get('JWT_SECRET', '');
        $this->JWT_ALGORITHM = $get('JWT_ALGORITHM', 'HS256');
        $this->TOKEN_LIFETIME_MINUTES = (int) $get('TOKEN_LIFETIME_MINUTES', '60');
        $this->TOKEN_MIN_REMAINING_MINUTES = (int) $get('TOKEN_MIN_REMAINING_MINUTES', '10');
        // '*' allows any origin (fine for a classroom API); set a URL to restrict it
        $this->CORS_ALLOW_ORIGIN = $get('CORS_ALLOW_ORIGIN', '*');
        // Opcional: no impide iniciar APIcore cuando el chat no está configurado.
        $this->YOUTUBE_API_KEY = (string) $get('YOUTUBE_API_KEY', '');
        $this->GROQ_ENABLED = $get('GROQ_ENABLED', 'false') === 'true';
        $this->GROQ_API_KEY = (string) $get('GROQ_API_KEY', '');
        $this->GROQ_MODEL = (string) $get('GROQ_MODEL', 'openai/gpt-oss-20b');
        // La clave cifra únicamente la cola de correo; nunca se reutiliza JWT_SECRET.
        $this->PASSWORD_RESET_ENABLED = $get('PASSWORD_RESET_ENABLED', 'false') === 'true';
        $this->PASSWORD_RESET_URL = (string) $get('PASSWORD_RESET_URL', '');
        $this->PASSWORD_RESET_KEY = (string) $get('PASSWORD_RESET_KEY', '');
    }

    public static function instance(): self
    {
        return self::$instance ??= new self();
    }

    /**
     * Raise ValueError listing every required setting that is missing.
     *
     * Called at startup, so a misconfigured server fails immediately instead of
     * on the first request.
     */
    public function validate(): void
    {
        $missing = [];
        foreach (self::REQUIRED as $name) {
            if ($this->{$name} === '') {
                $missing[] = $name;
            }
        }
        if ($missing !== []) {
            throw new ValueError('Missing required setting(s): ' . implode(', ', $missing));
        }
    }

    /**
     * Parse KEY=VALUE lines (ignores blank lines and # comments). Missing file -> [].
     *
     * @return array<string, string>
     */
    private static function readEnvFile(string $path): array
    {
        if (!is_file($path)) {
            return [];
        }
        $values = [];
        foreach (file($path, FILE_IGNORE_NEW_LINES) ?: [] as $line) {
            $line = trim($line);
            if ($line === '' || str_starts_with($line, '#') || !str_contains($line, '=')) {
                continue;
            }
            [$key, $value] = explode('=', $line, 2);
            $values[trim($key)] = trim(trim($value), '"\'');
        }
        return $values;
    }
}
