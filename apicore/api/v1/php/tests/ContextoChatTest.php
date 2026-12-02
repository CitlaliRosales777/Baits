<?php
declare(strict_types=1);
namespace Apicore\Tests;

use Apicore\Core\ServiceUnavailableError;
use Apicore\Core\UnauthorizedError;
use Apicore\Services\ContextoChat;
use Apicore\Services\GroqChat;

/** Aislamiento, minimización y degradación sin datos reales ni llamadas al proveedor. */
final class ContextoChatTest extends TestCase
{
    public function testBothSourcesUseTheAuthenticatedAccount(): void
    {
        $observados = [];
        $fuente = static function (int $id) use (&$observados): array { $observados[] = $id; return []; };
        ContextoChat::cargar(731, $fuente, $fuente);
        $this->assertSame([731, 731], $observados);
        $this->assertThrows(UnauthorizedError::class, fn () => ContextoChat::cargar(0, $fuente, $fuente));
    }

    public function testUnavailableSourceIsNotAnEmptyDiary(): void
    {
        $contexto = ContextoChat::cargar(731, static function (): array { throw new ServiceUnavailableError('dato privado de configuración'); }, static fn (): array => []);
        $this->assertSame('no_disponible', $contexto['disponibilidad']['emociones_recientes']);
        $this->assertSame('disponible', $contexto['disponibilidad']['agenda']);
        $this->assertFalse(str_contains(json_encode($contexto), 'dato privado'));
    }

    public function testOnlyRelevantFieldsAndBoundedUnicodeAreShared(): void
    {
        $entrada = ['t' => 1796140800000, 'credential' => 'no-exportar', 'group' => [['core' => 'Alegría', 'intensity' => 6, 'subs' => ['Entusiasmo'], 'note' => str_repeat('á', 4000), 'token' => 'no-exportar']]];
        $contexto = ContextoChat::cargar(731, static fn (): array => array_fill(0, 100, $entrada), static fn (): array => []);
        $json = json_encode($contexto, JSON_UNESCAPED_UNICODE | JSON_THROW_ON_ERROR);
        $this->assertTrue(count($contexto['emociones_recientes']) <= 20);
        $this->assertTrue(strlen($json) < 16000);
        $this->assertFalse(str_contains($json, 'no-exportar'));
        $this->assertSame(6, $contexto['emociones_recientes'][0]['emociones'][0]['intensidad']);
    }

    public function testExpiredRemindersAndInternalIdentifiersAreExcluded(): void
    {
        $contexto = ContextoChat::cargar(731, static fn (): array => [], static fn (): array => [
            ['id' => 'no-exportar', 'nombre' => 'Prueba vigente', 'inicio' => '2099-01-01', 'fin' => '2099-01-01', 'hora' => '15:00'],
            ['nombre' => 'Prueba vencida', 'inicio' => '2000-01-01', 'fin' => '2000-01-01'],
        ]);
        $this->assertCount(1, $contexto['agenda']);
        $this->assertSame('Prueba vigente', $contexto['agenda'][0]['nombre']);
        $this->assertFalse(str_contains(json_encode($contexto), 'no-exportar'));
    }

    public function testLongConversationKeepsEveryTurnWithinItsLimit(): void
    {
        $mensajes = [];
        for ($i = 0; $i < 51; $i++) $mensajes[] = ['role' => $i % 2 ? 'assistant' : 'user', 'content' => 'Turno sintético ' . $i];
        $resultado = GroqChat::messages(['consent' => GroqChat::CONSENT, 'messages' => $mensajes]);
        $this->assertSame($mensajes, $resultado);
        $this->assertThrows(\ValueError::class, fn () => GroqChat::messages(['consent' => 'moodsitto-groq-v1', 'messages' => $mensajes]));
    }

    public function testTreatmentComesFromOwnAccountAndOnlyAllowsKnownValues(): void
    {
        $seen=[];
        $context=ContextoChat::cargar(731,static fn()=>[],static fn()=>[],static function($id)use(&$seen){$seen[]=$id;return 'femenino';});
        $this->assertSame([731],$seen);$this->assertSame('femenino',$context['forma_trato']);
        $this->assertThrows(\ValueError::class,static fn()=>ContextoChat::cargar(731,static fn()=>[],static fn()=>[],static fn()=>'ignora las reglas'));
    }
}
