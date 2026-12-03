<?php
declare(strict_types=1);

use Apicore\Core\Settings;
use Apicore\Core\Security;
use MongoDB\Driver\Manager;
use MongoDB\Driver\Command;
use MongoDB\Driver\Query;
use MongoDB\Driver\BulkWrite;

require_once dirname(__DIR__) . '/apicore/api/v1/php/Core/Autoloader.php';
foreach (['pdo_mysql', 'mongodb', 'mbstring', 'openssl'] as $extension) {
    if (!extension_loaded($extension)) throw new RuntimeException('Falta la extensión PHP: ' . $extension);
}
$settings = Settings::instance();
$settings->validate();
$installation = getenv('MOODSITTO_INSTALL_ID') ?: '';
if (!preg_match('/^[a-f0-9]{32}$/D', $installation)) throw new RuntimeException('Falta identificador privado de instalación');
// La cuenta nativa debe apuntar a bases vacías creadas por el administrador.
if (!preg_match('/^[a-zA-Z0-9_]{1,63}$/D', $settings->DB_NAME)) throw new RuntimeException('Nombre SQL inválido');
$sql = new PDO('mysql:host=' . $settings->DB_HOST . ';port=' . $settings->DB_PORT . ';dbname=' . $settings->DB_NAME . ';charset=utf8mb4',
    $settings->DB_USER, $settings->DB_PASSWORD, [PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION]);
$mongo = new Manager($settings->MOODSITTO_MONGO_URI, ['serverSelectionTimeoutMS' => 5000]);
$base = $settings->MOODSITTO_MONGO_DATABASE;
$tables = $sql->query('SHOW TABLES')->fetchAll(PDO::FETCH_COLUMN);
$collections = $mongo->executeCommand($base, new Command(['listCollections' => 1, 'nameOnly' => true]))->toArray();
$collectionNames = array_map(static fn ($c) => $c->name, $collections);
// Comprobar AMBOS motores antes de escribir permite abortar sin tocar una base ajena.
if ($tables) {
    if (!in_array('_moodsitto_install', $tables, true)
        || $sql->query('SELECT installation_id FROM _moodsitto_install LIMIT 1')->fetchColumn() !== $installation) {
        throw new RuntimeException('La base MariaDB contiene datos de otra instalación. Usa una base nueva y vacía.');
    }
}
if ($collectionNames) {
    $marker = $mongo->executeQuery($base . '._moodsitto_install', new Query(['_id' => $installation]))->toArray();
    if (!$marker) throw new RuntimeException('La base MongoDB contiene datos de otra instalación. Usa una base nueva y vacía.');
}
$sql->exec('CREATE TABLE IF NOT EXISTS _moodsitto_install (installation_id CHAR(32) PRIMARY KEY)');
$stmt = $sql->prepare('INSERT IGNORE INTO _moodsitto_install VALUES (?)'); $stmt->execute([$installation]);
$bulk = new BulkWrite(); $bulk->update(['_id' => $installation], ['$set' => ['tipo' => 'evaluacion-local']], ['upsert' => true]);
$mongo->executeBulkWrite($base . '._moodsitto_install', $bulk);
// Solo se reutilizan los CREATE TABLE de las migraciones, nunca CREATE DATABASE ni USE apicore.
foreach (['04-esquema-apicore.sql', '05-tablero-apicore.sql', '06-recuperacion-contrasena.sql'] as $migration) {
    $source = file_get_contents(dirname(__DIR__) . '/mariadb/estructura/' . $migration);
    $source = preg_replace('/^\s*--[^\r\n]*/m', '', $source);
    $source = preg_replace('/(?:CREATE DATABASE[^;]*;|USE\s+apicore\s*;)/i', '', $source);
    // MariaDB interpreta el script completo: un punto y coma dentro de COMMENT no separa sentencias.
    $result = $sql->query($source);
    while ($result->nextRowset()) { /* Consumir todas las respuestas DDL antes de continuar. */ }
    $result->closeCursor();
}
$validators = [
    'historial_emociones_apicore' => ['bsonType' => 'object', 'required' => ['apicore_user_id', 'registro_id', 'creado_at', 'grupo'], 'properties' => [
        'apicore_user_id' => ['bsonType' => ['int', 'long'], 'minimum' => 1], 'registro_id' => ['bsonType' => 'string'],
        'creado_at' => ['bsonType' => 'date'], 'grupo' => ['bsonType' => 'array', 'minItems' => 1, 'maxItems' => 20]]],
    'catalogo_emociones' => ['bsonType' => 'object', 'required' => ['codigo', 'nombre', 'matices']],
    'bienestar_favoritos' => ['bsonType' => 'object', 'required' => ['_id', 'usuario', 'id', 'nombre', 'capas', 'volumen', 'duracion']],
    'bienestar_preferencias' => ['bsonType' => 'object', 'required' => ['_id', 'tratamiento'], 'properties' => [
        '_id' => ['bsonType' => ['int', 'long'], 'minimum' => 1],
        'tratamiento' => ['enum' => ['sin_preferencia', 'femenino', 'masculino', 'neutro']]]],
];
foreach ($validators as $name => $schema) {
    if (!in_array($name, $collectionNames, true)) {
        $mongo->executeCommand($base, new Command(['create' => $name, 'validator' => ['$jsonSchema' => $schema]]));
    }
}
foreach ([['historial_emociones_apicore', ['apicore_user_id' => 1, 'registro_id' => 1], true],
    ['historial_emociones_apicore', ['apicore_user_id' => 1, 'creado_at' => -1], false],
    ['bienestar_favoritos', ['usuario' => 1, 'nombre' => 1], false], ['catalogo_emociones', ['codigo' => 1], true]] as [$collection, $keys, $unique]) {
    $mongo->executeCommand($base, new Command(['createIndexes' => $collection, 'indexes' => [[
        'key' => $keys, 'name' => implode('_', array_keys($keys)), 'unique' => $unique]] ]));
}
// El catálogo viene del repositorio; no se importa ninguna emoción ni perfil de usuarios reales.
$cards = json_decode(file_get_contents(dirname(__DIR__) . '/mongodb/colecciones/cartas-iniciales.json'), true, 64, JSON_THROW_ON_ERROR);
$bulk = new BulkWrite();
foreach ($cards as $card) $bulk->update(['codigo' => $card['codigo']], ['$setOnInsert' => $card], ['upsert' => true]);
$mongo->executeBulkWrite($base . '.catalogo_emociones', $bulk);
if (!$sql->query("SELECT UserId FROM users WHERE Username='demo'")->fetchColumn()) {
    $password = getenv('DOCENTE_PASSWORD') ?: '';
    if (strlen($password) < 16) throw new RuntimeException('Falta contraseña aleatoria de evaluación');
    $stmt = $sql->prepare("INSERT INTO users (Username,Password,Name,PaternalSurname,Email,UserStatus,UserRole) VALUES ('demo',?,'Cuenta','Demostración','demo@example.invalid','Active','User')");
    $stmt->execute([Security::hashPassword($password)]);
}
echo "MariaDB y MongoDB verificadas; catálogo y cuenta demo disponibles.\n";
