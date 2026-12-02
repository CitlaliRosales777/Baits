<?php
declare(strict_types=1);
namespace Apicore\Controllers;

use Apicore\Core\ServiceUnavailableError;
use Apicore\Core\TooManyRequestsError;
use Apicore\Core\Settings;
use ValueError;

/** Búsqueda oficial autenticada; la clave y los errores del proveedor nunca salen al cliente. */
final class YoutubeController extends BaseController
{
    public function status(): array
    {
        return ['searchEnabled' => Settings::instance()->YOUTUBE_API_KEY !== '' && function_exists('curl_init')];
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
        $params = ['part'=>'snippet', 'type'=>'video', 'videoEmbeddable'=>'true', 'videoSyndicated'=>'true', 'safeSearch'=>'strict', 'maxResults'=>5, 'q'=>trim($query), 'key'=>Settings::instance()->YOUTUBE_API_KEY];
        $curl = curl_init('https://www.googleapis.com/youtube/v3/search?' . http_build_query($params));
        $buffer = '';
        curl_setopt_array($curl, [CURLOPT_CONNECTTIMEOUT=>5, CURLOPT_TIMEOUT=>12, CURLOPT_FOLLOWLOCATION=>false, CURLOPT_SSL_VERIFYPEER=>true, CURLOPT_SSL_VERIFYHOST=>2,
            CURLOPT_WRITEFUNCTION=>static function ($handle, string $part) use (&$buffer): int { if (strlen($buffer) + strlen($part) > 131072) return 0; $buffer .= $part; return strlen($part); }]);
        try {
            $ok = curl_exec($curl); $status = (int) curl_getinfo($curl, CURLINFO_RESPONSE_CODE);
            if ($ok === false || $status !== 200) throw new ServiceUnavailableError('No pudimos buscar en YouTube. Prueba con un enlace.');
            $decoded = json_decode($buffer, true); $items = [];
            foreach (($decoded['items'] ?? []) as $item) {
                $id = $item['id']['videoId'] ?? '';
                if (is_string($id) && preg_match('/^[A-Za-z0-9_-]{11}$/D', $id)) $items[] = ['id'=>$id, 'title'=>html_entity_decode((string) ($item['snippet']['title'] ?? 'Video de YouTube'), ENT_QUOTES | ENT_HTML5, 'UTF-8'), 'channel'=>html_entity_decode((string) ($item['snippet']['channelTitle'] ?? ''), ENT_QUOTES | ENT_HTML5, 'UTF-8')];
            }
            return ['items'=>$items];
        } finally { curl_close($curl); }
    }
}
