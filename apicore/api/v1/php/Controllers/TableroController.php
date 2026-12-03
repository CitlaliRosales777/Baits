<?php
declare(strict_types=1);

namespace Apicore\Controllers;

use Apicore\Core\UnauthorizedError;
use Apicore\Services\DatosTablero;
use Apicore\Services\Bienestar;
use ValueError;

final class TableroController extends BaseController
{
    private function usuario(): int
    {
        // El dueño se obtiene del token que validó APIcore, nunca del formulario.
        $id = filter_var($this->authUser['sub'] ?? null, FILTER_VALIDATE_INT, ['options' => ['min_range' => 1]]);
        if ($id === false) {
            throw new UnauthorizedError();
        }
        return $id;
    }

    private function clave(string $id): string
    {
        // La misma clave permite repetir un envío sin crear otro registro.
        if (!preg_match('/^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/D', $id)) {
            throw new ValueError('Identificador de registro inválido');
        }
        return $id;
    }

    public function recordatorios(): array
    {
        return DatosTablero::recordatorios($this->usuario());
    }

    public function guardarRecordatorio(string $id, array $datos): void
    {
        DatosTablero::guardarRecordatorio($this->usuario(), $this->clave($id), $datos);
    }

    public function eliminarRecordatorio(string $id): void
    {
        DatosTablero::eliminarRecordatorio($this->usuario(), $this->clave($id));
    }

    public function emociones(): array
    {
        return DatosTablero::emociones($this->usuario());
    }

    public function catalogoEmociones(): array
    {
        $this->usuario();
        return DatosTablero::catalogoEmociones();
    }

    public function guardarEmocion(string $id, array $datos): void
    {
        DatosTablero::guardarEmocion($this->usuario(), $this->clave($id), $datos);
    }

    public function favoritosBienestar(): array { return Bienestar::favoritos($this->usuario()); }
    public function tratamiento(): array { return ['tratamiento'=>Bienestar::tratamiento($this->usuario())]; }
    public function guardarTratamiento(array $datos): void
    {
        if (array_keys($datos)!==['tratamiento']) throw new ValueError('Incluye únicamente la forma de trato');
        Bienestar::guardarTratamiento($this->usuario(),Bienestar::validarTratamiento($datos['tratamiento']));
    }
    public function guardarFavoritoBienestar(string $id,array $datos): void { Bienestar::guardar($this->usuario(),$this->clave($id),$datos); }
    public function eliminarFavoritoBienestar(string $id): void { Bienestar::eliminar($this->usuario(),$this->clave($id)); }
    public function resumenSemanal(): array
    {
        $semana=$_GET['semana'] ?? null;
        if ($semana !== null && !is_string($semana)) throw new ValueError('Semana inválida');
        return Bienestar::resumen($this->usuario(),$semana);
    }
}
