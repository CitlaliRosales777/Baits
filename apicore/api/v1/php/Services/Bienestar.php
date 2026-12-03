<?php
declare(strict_types=1);

namespace Apicore\Services;

use DateTimeImmutable;
use DateTimeZone;
use MongoDB\BSON\UTCDateTime;
use MongoDB\Driver\BulkWrite;
use MongoDB\Driver\Manager;
use MongoDB\Driver\Query;
use MongoDB\Driver\WriteConcern;
use MongoDB\Driver\Exception\Exception as MongoError;
use Apicore\Core\ServiceUnavailableError;
use Apicore\Core\Settings;
use ValueError;

/** Favoritos duraderos y resumen descriptivo; nunca usa notas ni cuentas del cliente. */
final class Bienestar
{
    private const PISTAS = ['musica','lluvia','mar','bosque','rio','fogata','noche','viento'];

    private static function mongo(): Manager
    {
        $uri = Settings::instance()->MOODSITTO_MONGO_URI;
        if (!extension_loaded('mongodb') || !$uri) throw new ServiceUnavailableError('MongoDB no está disponible');
        return new Manager($uri, ['serverSelectionTimeoutMS'=>4000, 'connectTimeoutMS'=>3000]);
    }

    /** Solo guarda una preferencia gramatical elegida; no infiere sexo ni almacena perfil adicional. */
    public static function validarTratamiento(mixed $valor): string
    {
        if (!is_string($valor) || !in_array($valor,['sin_preferencia','femenino','masculino','neutro'],true)) throw new ValueError('Forma de trato inválida');
        return $valor;
    }

    public static function tratamiento(int $usuario): string
    {
        try {
            $cursor=self::mongo()->executeQuery(Settings::instance()->MOODSITTO_MONGO_DATABASE . '.bienestar_preferencias',new Query(['_id'=>$usuario],['projection'=>['_id'=>0,'tratamiento'=>1],'limit'=>1]));
            $cursor->setTypeMap(['root'=>'array','document'=>'array','array'=>'array']);$filas=$cursor->toArray();
            return self::validarTratamiento($filas[0]['tratamiento'] ?? 'sin_preferencia');
        } catch (MongoError) { throw new ServiceUnavailableError('No se pudo consultar tu forma de trato'); }
    }

    public static function guardarTratamiento(int $usuario,string $tratamiento): void
    {
        $tratamiento=self::validarTratamiento($tratamiento);
        try {
            $bulk=new BulkWrite();$bulk->update(['_id'=>$usuario],['$set'=>['tratamiento'=>$tratamiento]],['upsert'=>true]);
            self::mongo()->executeBulkWrite(Settings::instance()->MOODSITTO_MONGO_DATABASE . '.bienestar_preferencias',$bulk,['writeConcern'=>new WriteConcern('majority',5000)]);
        } catch (MongoError) { throw new ServiceUnavailableError('No se confirmó la forma de trato'); }
    }

    public static function validarFavorito(array $dato): array
    {
        // Una lista cerrada evita que se almacenen URLs, identificadores ajenos o texto ilimitado.
        if (array_diff(array_keys($dato), ['nombre','capas','volumen','duracion'])
            || !is_string($dato['nombre'] ?? null) || trim($dato['nombre']) === '' || mb_strlen($dato['nombre']) > 40
            || !is_array($dato['capas'] ?? null) || array_keys($dato['capas']) !== range(0,count($dato['capas'])-1) || count($dato['capas']) < 1 || count($dato['capas']) > 3
            || !is_int($dato['volumen'] ?? null) || $dato['volumen'] < 0 || $dato['volumen'] > 100
            || !in_array($dato['duracion'] ?? null, [5,10,20,30,60], true)) throw new ValueError('Mezcla inválida');
        $ids=[]; $total=0;
        foreach ($dato['capas'] as $capa) {
            if (!is_array($capa) || array_diff(array_keys($capa), ['pista','volumen'])
                || !in_array($capa['pista'] ?? null, self::PISTAS, true) || in_array($capa['pista'], $ids, true)
                || !is_int($capa['volumen'] ?? null) || $capa['volumen'] < 0 || $capa['volumen'] > 100) throw new ValueError('Capa de sonido inválida');
            $ids[]=$capa['pista']; $total+=$capa['volumen'];
        }
        if (!$total) throw new ValueError('Dale volumen al menos a una pista');
        return ['nombre'=>trim($dato['nombre']), 'capas'=>$dato['capas'], 'volumen'=>$dato['volumen'], 'duracion'=>$dato['duracion']];
    }

    public static function favoritos(int $usuario): array
    {
        try {
            $cursor=self::mongo()->executeQuery(Settings::instance()->MOODSITTO_MONGO_DATABASE . '.bienestar_favoritos',new Query(['usuario'=>$usuario],['projection'=>['_id'=>0,'usuario'=>0], 'sort'=>['nombre'=>1], 'limit'=>50]));
            $cursor->setTypeMap(['root'=>'array','document'=>'array','array'=>'array']);
            return $cursor->toArray();
        } catch (MongoError) { throw new ServiceUnavailableError('No se pudieron leer tus favoritos'); }
    }

    public static function guardar(int $usuario,string $id,array $dato): void
    {
        $dato=self::validarFavorito($dato);
        $existentes=self::favoritos($usuario);
        if (count($existentes)>=50 && !array_filter($existentes,static fn($fila)=>$fila['id']===$id)) throw new ValueError('Máximo 50 favoritos por cuenta');
        try {
            // El _id incluye la cuenta; el mismo UUID de otra persona nunca reemplaza su favorito.
            $bulk=new BulkWrite();
            $bulk->update(['_id'=>$usuario.':'.$id],['$set'=>$dato+['usuario'=>$usuario,'id'=>$id]],['upsert'=>true]);
            self::mongo()->executeBulkWrite(Settings::instance()->MOODSITTO_MONGO_DATABASE . '.bienestar_favoritos',$bulk,['writeConcern'=>new WriteConcern('majority',5000)]);
        } catch (MongoError) { throw new ServiceUnavailableError('No se confirmó el guardado del favorito'); }
    }

    public static function eliminar(int $usuario,string $id): void
    {
        try {
            $bulk=new BulkWrite();$bulk->delete(['_id'=>$usuario.':'.$id],['limit'=>1]);
            self::mongo()->executeBulkWrite(Settings::instance()->MOODSITTO_MONGO_DATABASE . '.bienestar_favoritos',$bulk,['writeConcern'=>new WriteConcern('majority',5000)]);
        } catch (MongoError) { throw new ServiceUnavailableError('No se confirmó la eliminación del favorito'); }
    }

    /** Intervalos locales semiabiertos: respeta cambios de horario y no pierde el último día. */
    public static function inicioSemana(?string $semana): DateTimeImmutable
    {
        $zona=new DateTimeZone('America/Tijuana');
        $actual=(new DateTimeImmutable('today',$zona))->modify('monday this week');
        if ($semana === null) return $actual;
        $fecha=DateTimeImmutable::createFromFormat('!Y-m-d',$semana,$zona);
        if (!$fecha || $fecha->format('Y-m-d') !== $semana || $fecha->format('N') !== '1'
            || $fecha > $actual || $fecha < $actual->modify('-104 weeks')) throw new ValueError('Elige un lunes de las últimas 104 semanas');
        return $fecha;
    }

    public static function resumen(int $usuario,?string $semana): array
    {
        $inicio=self::inicioSemana($semana);$fin=$inicio->modify('+7 days');$previa=$inicio->modify('-7 days');
        $dias=[];for ($i=0;$i<7;$i++) $dias[$inicio->modify('+'.$i.' days')->format('Y-m-d')]=0;
        $emociones=[];$total=0;$anterior=0;
        try {
            // Lee las dos semanas completas, sin el límite de 100 del listado del diario.
            $cursor=self::mongo()->executeQuery(Settings::instance()->MOODSITTO_MONGO_DATABASE . '.historial_emociones_apicore',new Query(
                ['apicore_user_id'=>$usuario,'creado_at'=>['$gte'=>new UTCDateTime($previa),'$lt'=>new UTCDateTime($fin)]],
                ['projection'=>['_id'=>0,'creado_at'=>1,'grupo.core'=>1], 'batchSize'=>200]
            ));
            $cursor->setTypeMap(['root'=>'array','document'=>'array','array'=>'array']);
            foreach ($cursor as $fila) {
                $fecha=$fila['creado_at']->toDateTime()->setTimezone($inicio->getTimezone())->format('Y-m-d');
                if ($fecha < $inicio->format('Y-m-d')) {$anterior++;continue;}
                $total++;$dias[$fecha]++;
                foreach ($fila['grupo'] ?? [] as $entrada) {
                    $core=$entrada['core'] ?? null;
                    if (is_string($core) && mb_strlen($core)<=100) $emociones[$core]=($emociones[$core]??0)+1;
                }
            }
        } catch (MongoError) { throw new ServiceUnavailableError('No se pudo consultar tu semana emocional'); }
        arsort($emociones);
        return ['inicio'=>$inicio->format('Y-m-d'),'fin'=>$fin->modify('-1 day')->format('Y-m-d'),'zona'=>'America/Tijuana',
            'registros'=>$total,'diasActivos'=>count(array_filter($dias)),'semanaAnterior'=>$anterior,
            'dias'=>array_map(static fn($fecha,$cantidad)=>['fecha'=>$fecha,'registros'=>$cantidad],array_keys($dias),array_values($dias)),
            'emociones'=>array_map(static fn($nombre,$cantidad)=>['nombre'=>$nombre,'cantidad'=>$cantidad],array_keys($emociones),array_values($emociones))];
    }
}
