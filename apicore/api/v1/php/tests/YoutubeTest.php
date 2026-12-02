<?php
declare(strict_types=1);
namespace Apicore\Tests;
use Apicore\Controllers\YoutubeController;
use Apicore\Core\Router;
use Apicore\Core\Settings;
use Apicore\Core\ServiceUnavailableError;
use Apicore\Routers\YoutubeRouter;

/** Sin red ni credenciales: evita búsquedas públicas y fallos silenciosos sin clave. */
final class YoutubeTest extends TestCase
{
    public function testSearchRequiresAuthentication(): void
    {
        $router = new Router(); YoutubeRouter::register($router);
        $this->assertSame(false, $router->routePublic('GET', '/youtube/status'));
        $this->assertSame(false, $router->routePublic('POST', '/youtube/search'));
    }

    public function testNoKeyIsReportedWithoutContactingGoogle(): void
    {
        $settings = Settings::instance(); $saved = $settings->YOUTUBE_API_KEY;
        try {
            $settings->YOUTUBE_API_KEY = '';
            $controller = new YoutubeController();
            $this->assertSame(['searchEnabled'=>false], $controller->status());
            $this->assertThrows(ServiceUnavailableError::class, fn () => $controller->search(['query'=>'piano']));
            foreach ([[], ['query'=>[]], ['query'=>' '], ['query'=>str_repeat('a', 241)], ['query'=>"\xff"]] as $data) {
                $this->assertThrows(\ValueError::class, fn () => $controller->search($data));
            }
        } finally { $settings->YOUTUBE_API_KEY = $saved; }
    }
}
