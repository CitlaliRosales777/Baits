<?php
declare(strict_types=1);
namespace Apicore\Tests;
use Apicore\Services\Bienestar;
use ValueError;

/** Límites de datos y semanas locales, especialmente el cambio de horario de Tijuana. */
final class BienestarTest extends TestCase
{
    public function testSemanaConCambioDeHorarioNoEquivaleASieteDiasUTC(): void
    {
        $inicio=Bienestar::inicioSemana('2026-10-26');
        $this->assertSame(169*3600,$inicio->modify('+7 days')->getTimestamp()-$inicio->getTimestamp());
    }
    public function testRechazaFechasImposiblesYNoLunes(): void
    {
        foreach (['2026-02-30','2026-12-02','2026-1-1','2099-01-05'] as $fecha) $this->assertThrows(ValueError::class,static fn()=>Bienestar::inicioSemana($fecha));
    }
    public function testRechazaURLsDuplicadosYSilencioTotal(): void
    {
        $base=['nombre'=>'Mi mezcla','capas'=>[['pista'=>'lluvia','volumen'=>60]],'volumen'=>50,'duracion'=>10];
        $this->assertSame('Mi mezcla',Bienestar::validarFavorito($base)['nombre']);
        foreach ([
            array_replace($base,['capas'=>[['pista'=>'https://otro.example/audio.mp3','volumen'=>50]]]),
            array_replace($base,['capas'=>[['pista'=>'lluvia','volumen'=>40],['pista'=>'lluvia','volumen'=>60]]]),
            array_replace($base,['capas'=>[['pista'=>'lluvia','volumen'=>0]]]),
            array_replace($base,['usuario'=>99]),
            array_replace($base,['volumen'=>101]),
        ] as $dato) $this->assertThrows(ValueError::class,static fn()=>Bienestar::validarFavorito($dato));
    }
}
