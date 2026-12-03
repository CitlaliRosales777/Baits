<?php
declare(strict_types=1);
namespace Apicore\Tests;
use Apicore\Core\Settings;

/** Protege la selección explícita de bases locales y la precedencia sobre archivos heredados. */
final class PortableSettingsTest extends TestCase
{
    public function testPortableSettingsRespectEnvironmentAndDotEnv(): void
    {
        $path = tempnam(sys_get_temp_dir(), 'moodsitto-settings-');
        $keys = ['DB_ENDPOINTS', 'MOODSITTO_MONGO_URI', 'MOODSITTO_MONGO_DATABASE'];
        $saved = array_map('getenv', $keys);
        try {
            foreach ($keys as $key) putenv($key);
            file_put_contents($path, "DB_ENDPOINTS=127.0.0.1:13377\nMOODSITTO_MONGO_URI=mongodb://localhost:27377\nMOODSITTO_MONGO_DATABASE=docente_test\n");
            $settings = new Settings($path);
            $this->assertSame('127.0.0.1:13377', $settings->DB_ENDPOINTS);
            $this->assertSame('mongodb://localhost:27377', $settings->MOODSITTO_MONGO_URI);
            $this->assertSame('docente_test', $settings->MOODSITTO_MONGO_DATABASE);
            putenv('MOODSITTO_MONGO_DATABASE=otra_base');
            $this->assertSame('otra_base', (new Settings($path))->MOODSITTO_MONGO_DATABASE);
            putenv('MOODSITTO_MONGO_DATABASE=base.invalida');
            $this->assertThrows(\ValueError::class, fn () => new Settings($path));
        } finally {
            unlink($path);
            foreach ($keys as $i => $key) putenv($saved[$i] === false ? $key : $key . '=' . $saved[$i]);
        }
    }
}
