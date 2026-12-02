<?php
declare(strict_types=1);

namespace Apicore\Controllers;

use Apicore\Core\PasswordResetCrypto;
use Apicore\Core\RateLimiter;
use Apicore\Core\Security;
use Apicore\Core\ServiceUnavailableError;
use Apicore\Core\Settings;
use Apicore\Models\PasswordReset;
use ValueError;

/** Flujo público: no inicia sesión ni revela si existe una dirección. */
final class PasswordResetController extends BaseController
{
    public function request(array $data, string $ip): void
    {
        $started = microtime(true);
        try {
            $settings = Settings::instance();
            if (!$settings->PASSWORD_RESET_ENABLED) {
                throw new ServiceUnavailableError('La recuperación no está disponible temporalmente. Inténtalo más tarde.');
            }
            $url = PasswordResetCrypto::url($settings->PASSWORD_RESET_URL);
            $key = PasswordResetCrypto::key($settings->PASSWORD_RESET_KEY);
            $email = $data['Email'] ?? null;
            if (!is_string($email) || strlen($email) > 100 || !filter_var(trim($email), FILTER_VALIDATE_EMAIL)) {
                throw new ValueError('Escribe un correo válido.');
            }
            (new PasswordReset())->request(strtolower(trim($email)), $ip, $url, $key);
        } finally {
            // Piso común para reducir diferencias entre cuentas conocidas y desconocidas.
            $remaining = 350000 - (int) ((microtime(true) - $started) * 1000000);
            if ($remaining > 0) usleep($remaining);
        }
    }

    public function reset(array $data, string $ip): void
    {
        // No se bloquea por cuenta: un tercero no puede impedir el uso de un enlace válido.
        $limiter = new RateLimiter(20, 900);
        $limiter->check('reset-consume:' . $ip);
        $limiter->fail('reset-consume:' . $ip);
        $token = $data['Token'] ?? null;
        if (!is_string($token) || !preg_match('/^[a-f0-9]{64}$/D', $token)) {
            throw new ValueError('El enlace no es válido o ha vencido. Solicita uno nuevo.');
        }
        $password = PasswordResetCrypto::validatePassword($data['Password'] ?? null);
        (new PasswordReset())->consume($token, Security::hashPassword($password));
    }
}
