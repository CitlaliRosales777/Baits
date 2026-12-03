<?php
declare(strict_types=1);

namespace Apicore\Routers;

use Apicore\Controllers\ChatController;
use Apicore\Core\Response;
use Apicore\Core\Router;

/** El registro automático de routers incorpora ambas rutas protegidas. */
final class ChatRouter
{
    public static function register(Router $router): void
    {
        $router->addRoute('GET', '/chat/status', ChatController::class,
            static fn (ChatController $c): Response => new Response(200, ['data' => $c->status()], ['Cache-Control' => 'no-store']));
        $router->addRoute('POST', '/chat', ChatController::class,
            static fn (ChatController $c, array $params, string $body): Response => new Response(200, ['data' => $c->reply(Router::jsonObject($body))], ['Cache-Control' => 'no-store']));
    }
}
