<?php
declare(strict_types=1);
namespace Apicore\Controllers;

use Apicore\Core\ServiceUnavailableError;
use Apicore\Core\TooManyRequestsError;
use Apicore\Services\YoutubeCatalog;
use ValueError;

/** Consulta autenticada de la selección editorial; ninguna búsqueda libre sale a YouTube. */
final class YoutubeController extends BaseController
{
    public function status(): array
    {
        return ['searchEnabled'=>true, 'restrictedCatalog'=>true, 'items'=>YoutubeCatalog::items()];
    }

    public function search(array $data): array
    {
        $query = $data['query'] ?? null;
        if (!is_string($query) || trim($query) === '' || strlen($query) > 240 || !preg_match('//u', $query)) {
            throw new ValueError('Escribe una búsqueda de hasta 240 bytes.');
        }
        if (!$this->status()['searchEnabled']) throw new ServiceUnavailableError('La búsqueda aún no está activada. Puedes pegar un enlace de YouTube.');
        // Cuota por cuenta, sin almacenar búsquedas, emociones ni contenido del chat.
        $directory = sys_get_temp_dir() . '/moodsitto_youtube_limits';
        if (!is_dir($directory) && !@mkdir($directory, 0700, true) && !is_dir($directory)) throw new ServiceUnavailableError('Vuelve a intentar más tarde.');
        $file = @fopen($directory . '/' . hash('sha256', (string) ($this->authUser['sub'] ?? '')) . '.json', 'c+');
        if ($file === false) throw new ServiceUnavailableError('Vuelve a intentar más tarde.');
        try {
            if (!flock($file, LOCK_EX)) throw new ServiceUnavailableError('Vuelve a intentar más tarde.');
            $times = json_decode((string) stream_get_contents($file), true);
            $times = is_array($times) ? array_values(array_filter($times, static fn ($t): bool => is_numeric($t) && $t > time() - 60)) : [];
            if (count($times) >= 6) throw new TooManyRequestsError('Espera un momento antes de volver a buscar.');
            $times[] = time(); ftruncate($file, 0); rewind($file); fwrite($file, (string) json_encode($times));
        } finally { flock($file, LOCK_UN); fclose($file); }
        return ['items'=>YoutubeCatalog::search(trim($query)), 'restrictedCatalog'=>true];
    }
}
