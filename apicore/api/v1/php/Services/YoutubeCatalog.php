<?php
declare(strict_types=1);
namespace Apicore\Services;
use ValueError;

/** Catálogo editorial cerrado. Nunca se busca contenido arbitrario ni se aceptan IDs del modelo. */
final class YoutubeCatalog
{
    private const TRACKS = [
        ['id'=>'7maJOI3QMu0','title'=>'River Flows in You · Yiruma','channel'=>'YirumaVEVO','moods'=>['calma','compania','descanso']],
        ['id'=>'sR2W2scFS4Y','title'=>'Nuvole Bianche · Ludovico Einaudi','channel'=>'LudovicoEinaudiVEVO','moods'=>['calma','compania','descanso']],
        ['id'=>'-RQe1kGs-V0','title'=>'Distant Worlds · Purrple Cat','channel'=>'Purrple Cat','moods'=>['concentracion','alegria','compania']],
        ['id'=>'ZF7-JqMM21A','title'=>'Distant Worlds III · Purrple Cat','channel'=>'Purrple Cat','moods'=>['concentracion','alegria','descanso']],
        ['id'=>'3G3vzexbf64','title'=>'Peaceful piano · Lofi Girl','channel'=>'Lofi Girl','moods'=>['calma','concentracion','descanso']],
        ['id'=>'VUCI-1vIbUo','title'=>'Nuvole Bianche · Piano en directo','channel'=>'LudovicoEinaudiVEVO','moods'=>['calma','compania','alegria']],
    ];
    public static function items(): array { return self::TRACKS; }
    private static function normal(string $value): string
    {
        $value=strtr(mb_strtolower($value,'UTF-8'),['á'=>'a','é'=>'e','í'=>'i','ó'=>'o','ú'=>'u','ñ'=>'n']);
        return trim((string) preg_replace('/[^a-z0-9]+/u',' ',$value));
    }
    public static function search(string $query): array
    {
        $needle=self::normal($query);
        $styles=[
            'piano instrumental relajante'=>'calma','musica alegre positiva'=>'alegria','musica ambiental suave para descansar'=>'descanso',
            'lofi instrumental para estudiar'=>'concentracion','piano suave acustico'=>'compania',
            'piano'=>'calma','instrumental'=>'calma','calma'=>'calma','relajacion'=>'calma','musica relajante'=>'calma',
            'descanso'=>'descanso','dormir'=>'descanso','ambiental'=>'descanso','ambient'=>'descanso',
            'lofi'=>'concentracion','lo fi'=>'concentracion','concentracion'=>'concentracion','estudiar'=>'concentracion',
            'alegria'=>'alegria','compania'=>'compania',
        ];
        $mood=$styles[$needle]??null;
        $items=array_values(array_filter(self::TRACKS,static function(array $track)use($mood,$needle):bool{
            if($mood!==null)return in_array($mood,$track['moods'],true);
            return strlen($needle)>=4 && str_contains(self::normal($track['title'].' '.$track['channel']),$needle);
        }));
        if($items===[])throw new ValueError('Ese contenido no está en el catálogo de bienestar de Moodsitto. Elige piano, música instrumental, descanso o concentración.');
        return array_slice($items,0,5);
    }
}
