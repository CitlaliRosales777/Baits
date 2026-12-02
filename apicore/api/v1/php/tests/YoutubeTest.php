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

    public function testCatalogDoesNotRequireASecretOrAnExternalSearch(): void
    {
        $settings=Settings::instance();$saved=$settings->YOUTUBE_API_KEY;
        try{$settings->YOUTUBE_API_KEY='';$controller=new YoutubeController();$status=$controller->status();
            $this->assertSame(true,$status['searchEnabled']);$this->assertSame(true,$status['restrictedCatalog']);$this->assertSame(6,count($status['items']));
            foreach([[],['query'=>[]],['query'=>' '],['query'=>str_repeat('a',241)],['query'=>"\xff"]] as $data)$this->assertThrows(\ValueError::class,fn()=>$controller->search($data));
        }finally{$settings->YOUTUBE_API_KEY=$saved;}
    }
    public function testSearchNeverReturnsUnapprovedMusic(): void
    {
        $ids=array_column(\Apicore\Services\YoutubeCatalog::items(),'id');
        foreach(['piano','lofi','descanso','River Flows in You','Nuvole Bianche','musica alegre positiva'] as $query){
            $items=\Apicore\Services\YoutubeCatalog::search($query);$this->assertTrue(count($items)>0);
            foreach($items as $item)$this->assertTrue(in_array($item['id'],$ids,true));
        }
        foreach(['Bad Bunny','bad bunny piano','reggaeton','video desconocido','https://youtu.be/M7lc1UVf-VE'] as $query)$this->assertThrows(\ValueError::class,fn()=>\Apicore\Services\YoutubeCatalog::search($query));
    }
}
