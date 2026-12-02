<?php
declare(strict_types=1);

namespace Apicore\Controllers;

use Apicore\Core\ServiceUnavailableError;
use Apicore\Core\TooManyRequestsError;
use Apicore\Services\GroqChat;
use Apicore\Services\ContextoChat;
use ValueError;

/** Autenticado por el router; el contexto pertenece exclusivamente al sujeto del token. */
final class ChatController extends BaseController
{
    public function status(): array
    {
        return ['enabled' => GroqChat::enabled(), 'provider' => 'Groq', 'consent' => GroqChat::CONSENT, 'personalContext' => true];
    }

    public function reply(array $data): array
    {
        $messages = GroqChat::messages($data);
        if (isset($data['context']) && !is_bool($data['context'])) throw new ValueError('La opción de contexto debe ser booleana.');
        if (!GroqChat::enabled()) throw new ServiceUnavailableError('El chat aún no está habilitado. Puedes usar las herramientas de Cuidarme.');
        // Contador atómico por cuenta y host: sin mensajes ni datos personales en disco.
        $directory = sys_get_temp_dir() . '/moodsitto_chat_limits';
        if (!is_dir($directory) && !@mkdir($directory, 0700, true) && !is_dir($directory)) throw new ServiceUnavailableError('El chat no está disponible temporalmente.');
        $id = hash('sha256', (string) ($this->authUser['sub'] ?? ''));
        $file = @fopen($directory . '/' . $id . '.json', 'c+');
        if ($file === false) throw new ServiceUnavailableError('El chat no está disponible temporalmente.');
        try {
            if (!flock($file, LOCK_EX)) throw new ServiceUnavailableError('El chat está ocupado. Vuelve a intentar.');
            $times = json_decode((string) stream_get_contents($file), true);
            $times = is_array($times) ? array_values(array_filter($times, static fn ($t): bool => is_numeric($t) && $t > time() - 60)) : [];
            if (count($times) >= 12) throw new TooManyRequestsError('Espera un momento antes de enviar otro mensaje.');
            $times[] = time();
            ftruncate($file, 0); rewind($file);
            fwrite($file, (string) json_encode($times));
        } finally { flock($file, LOCK_UN); fclose($file); }
        $contexto = ($data['context'] ?? false) ? ContextoChat::cargar((int) ($this->authUser['sub'] ?? 0)) : null;
        $answer = GroqChat::reply($messages, $contexto);
        return ['reply' => $answer['reply'], 'music' => $answer['music'], 'provider' => 'Groq', 'contextIncluded' => $contexto !== null];
    }
}
