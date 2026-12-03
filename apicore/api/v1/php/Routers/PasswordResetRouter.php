<?php
declare(strict_types=1);

namespace Apicore\Routers;

use Apicore\Controllers\PasswordResetController;
use Apicore\Core\Response;
use Apicore\Core\Router;

final class PasswordResetRouter
{
    public static function register(Router $router): void
    {
        // No confiamos en X-Forwarded-For enviado por visitantes sin un proxy explícitamente configurado.
        $ip = static fn (): string => (string) ($_SERVER['REMOTE_ADDR'] ?? 'unknown');
        $router->addRoute('POST', '/auth/forgot-password', PasswordResetController::class,
            static function (PasswordResetController $controller, array $params, string $body) use ($ip): Response {
                $controller->request(Router::jsonObject($body), $ip());
                return new Response(200, ['status' => 'ok', 'message' => 'Si existe una cuenta activa con ese correo, recibirás un enlace para cambiar tu contraseña.'], ['Cache-Control' => 'no-store']);
            }, public: true);
        $router->addRoute('POST', '/auth/reset-password', PasswordResetController::class,
            static function (PasswordResetController $controller, array $params, string $body) use ($ip): Response {
                $controller->reset(Router::jsonObject($body), $ip());
                return new Response(200, ['status' => 'ok', 'message' => 'Contraseña actualizada. Inicia sesión de nuevo.'], ['Cache-Control' => 'no-store']);
            }, public: true);
    }
}
