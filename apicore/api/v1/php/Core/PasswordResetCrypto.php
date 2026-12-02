<?php
declare(strict_types=1);

namespace Apicore\Core;

use ValueError;

/** Sobre AES-256-GCM interoperable con el trabajador SMTP del VPS. */
final class PasswordResetCrypto
{
    public const AAD = 'moodsitto-password-reset-v1';

    public static function key(string $encoded): string
    {
        $key = base64_decode($encoded, true);
        if ($key === false || strlen($key) !== 32) {
            throw new ServiceUnavailableError('La recuperación no está disponible temporalmente.');
        }
        return $key;
    }

    public static function url(string $url): string
    {
        $parts = parse_url($url);
        // Solo una dirección HTTPS explícita: nunca Host, Origin ni una URL enviada por el visitante.
        if (preg_match('/\s/', $url) || !$parts || ($parts['scheme'] ?? '') !== 'https' || empty($parts['host']) ||
            isset($parts['user']) || isset($parts['pass']) || isset($parts['query']) || isset($parts['fragment']) ||
            !str_ends_with($parts['path'] ?? '', '/restablecer.html')) {
            throw new ServiceUnavailableError('La recuperación no está disponible temporalmente.');
        }
        return $url;
    }

    public static function seal(array $payload, string $key): string
    {
        $nonce = random_bytes(12);
        $cipher = openssl_encrypt(json_encode($payload, JSON_THROW_ON_ERROR), 'aes-256-gcm', $key,
            OPENSSL_RAW_DATA, $nonce, $tag, self::AAD, 16);
        if ($cipher === false) {
            throw new ServiceUnavailableError('La recuperación no está disponible temporalmente.');
        }
        return base64_encode($nonce . $cipher . $tag);
    }

    public static function validatePassword(mixed $password): string
    {
        if (!is_string($password) || mb_strlen($password) < 8 || mb_strlen($password) > 128 || str_contains($password, "\0")) {
            throw new ValueError('Usa una contraseña de entre 8 y 128 caracteres.');
        }
        return $password;
    }
}
