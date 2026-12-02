<?php
declare(strict_types=1);
namespace Apicore\Routers;
use Apicore\Controllers\YoutubeController;
use Apicore\Core\Response;
use Apicore\Core\Router;

/** Ambas rutas requieren sesión; la búsqueda nunca recibe una URL arbitraria. */
final class YoutubeRouter
{
    public static function register(Router $router): void
    {
        $router->addRoute('GET', '/youtube/status', YoutubeController::class,
            static fn (YoutubeController $c): Response => new Response(200, ['data'=>$c->status()], ['Cache-Control'=>'no-store']));
        $router->addRoute('POST', '/youtube/search', YoutubeController::class,
            static fn (YoutubeController $c, array $params, string $body): Response => new Response(200, ['data'=>$c->search(Router::jsonObject($body))], ['Cache-Control'=>'no-store']));
    }
}
