<?php
declare(strict_types=1);

namespace Apicore\Services;

use Apicore\Core\ServiceUnavailableError;
use Apicore\Core\Settings;
use Apicore\Core\UnauthorizedError;

/** Contexto de la cuenta autenticada; nunca acepta un identificador desde el formulario. */
final class ContextoChat
{
    private static function texto($valor, int $limite = 500): string
    {
        if (!is_string($valor)) return '';
        preg_match('/^.{0,' . $limite . '}/us', trim($valor), $coincidencia);
        return $coincidencia[0] ?? '';
    }

    /** Los proveedores inyectables permiten verificar aislamiento sin una base de datos real. */
    public static function cargar(int $usuario, ?callable $emociones = null, ?callable $agenda = null, ?callable $tratamiento = null): array
    {
        if ($usuario < 1) throw new UnauthorizedError();
        $contexto = ['fecha_local' => (new \DateTimeImmutable('now', new \DateTimeZone(Settings::instance()->APP_TIMEZONE)))->format(DATE_ATOM),
            'disponibilidad' => [], 'emociones_recientes' => [], 'agenda' => []];
        foreach (['emociones_recientes' => $emociones ?? [DatosTablero::class, 'emociones'],
                  'agenda' => $agenda ?? [DatosTablero::class, 'recordatorios']] as $campo => $proveedor) {
            try {
                $datos = $proveedor($usuario);
                $contexto['disponibilidad'][$campo] = 'disponible';
                $contexto[$campo] = $campo === 'agenda' ? self::agenda($datos) : self::emociones($datos);
                $contexto['registros_disponibles'][$campo] = count($datos);
            } catch (ServiceUnavailableError $error) {
                // Ausencia de servicio no equivale a ausencia de registros; no se exporta el error.
                $contexto['disponibilidad'][$campo] = 'no_disponible';
            }
        }
        $contexto['limites'] = 'Hasta 20 registros emocionales y 50 recordatorios; las notas largas se resumen por tamaño. No representa todo el historial.';
        try {
            // Se incluye solo el enum que eligió esta cuenta y únicamente con contexto personal consentido.
            $valor=($tratamiento ?? [Bienestar::class,'tratamiento'])($usuario);
            $contexto['forma_trato']=Bienestar::validarTratamiento($valor);
        } catch (ServiceUnavailableError) { $contexto['forma_trato']='sin_preferencia'; }
        return $contexto;
    }

    private static function emociones(array $datos): array
    {
        $resultado = [];
        foreach (array_slice($datos, 0, 20) as $entrada) {
            $grupo = [];
            foreach (array_slice($entrada['group'] ?? [], 0, 5) as $emocion) {
                $grupo[] = ['emocion' => self::texto($emocion['core'] ?? '', 60),
                    'intensidad' => $emocion['intensity'] ?? null,
                    'matices' => array_map(static fn ($v) => self::texto($v, 60), array_slice($emocion['subs'] ?? [], 0, 8)),
                    'detalles' => array_map(static fn ($v) => self::texto($v, 60), array_slice($emocion['fine'] ?? [], 0, 8)),
                    'nota' => self::texto($emocion['note'] ?? '', 500)];
            }
            $candidato = ['fecha_ms' => $entrada['t'] ?? null, 'emociones' => $grupo];
            if (strlen((string) json_encode([...$resultado, $candidato], JSON_UNESCAPED_UNICODE)) > 14000) break;
            $resultado[] = $candidato;
        }
        return $resultado;
    }

    private static function agenda(array $datos): array
    {
        // Prioriza registros vigentes; las reglas de repetición permiten interpretar cada fecha.
        $hoy = (new \DateTimeImmutable('now', new \DateTimeZone(Settings::instance()->APP_TIMEZONE)))->format('Y-m-d');
        $datos = array_values(array_filter($datos, static fn ($r) => ($r['fin'] ?? $r['inicio'] ?? '') >= $hoy));
        usort($datos, static fn ($a, $b) => strcmp(($a['inicio'] ?? '') . ($a['hora'] ?? ''), ($b['inicio'] ?? '') . ($b['hora'] ?? '')));
        return array_map(static fn ($r) => [
            'tipo' => self::texto($r['tipo'] ?? '', 30), 'nombre' => self::texto($r['nombre'] ?? '', 100),
            'hora' => self::texto($r['hora'] ?? '', 5), 'inicio' => self::texto($r['inicio'] ?? '', 10),
            'fin' => self::texto($r['fin'] ?? $r['inicio'] ?? '', 10),
            'repeticion' => self::texto($r['repeticion'] ?? '', 15),
            'dias_semana' => array_slice($r['diasSemana'] ?? [], 0, 7),
            'completados' => array_slice($r['completados'] ?? [], -7),
        ], array_slice($datos, 0, 50));
    }
}
