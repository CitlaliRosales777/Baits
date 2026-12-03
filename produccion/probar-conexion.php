<?php
declare(strict_types=1);
require_once __DIR__ . '/PdoFailover.php';

// La credencial solo entra por stdin. El informe contiene roles y conteos sintéticos.
$request = json_decode((string) stream_get_contents(STDIN), true, 12, JSON_THROW_ON_ERROR);
$started = microtime(true);
$pdo = \Apicore\Core\PdoFailover::connect($request['endpoints'], 'apicore', $request['user'], $request['password'], empty($request['directProbe']));
$identity = $pdo->query('SELECT @@server_id AS server_id, @@read_only AS read_only')->fetch();
if (!empty($request['gtidProbe'])) {
    $identity['gtid'] = $pdo->query('SELECT @@gtid_current_pos')->fetchColumn();
}
if (!empty($request['readOnlyProbe'])) {
    echo json_encode(['Status'=>'APROBADO', 'Node'=>$identity, 'Milliseconds'=>(int) ((microtime(true)-$started)*1000)]);
    exit(0);
}
$marker = 'ha_' . bin2hex(random_bytes(8));
try {
    $pdo->beginTransaction();
    $insert = $pdo->prepare('INSERT INTO example(ExampleName, ExampleCode) VALUES(?, ?)');
    $insert->execute([$marker, 'HA']);
    $read = $pdo->prepare('SELECT COUNT(*) FROM example WHERE ExampleName=?');
    $read->execute([$marker]);
    if ((int) $read->fetchColumn() !== 1) {
        throw new RuntimeException('Synthetic write was not observed');
    }
} finally {
    if ($pdo->inTransaction()) {
        $pdo->rollBack();
    }
}
$read->execute([$marker]);
if ((int) $read->fetchColumn() !== 0) {
    throw new RuntimeException('Synthetic transaction was not rolled back');
}
echo json_encode(['Status'=>'APROBADO', 'Writer'=>$identity, 'WriteReadRollback'=>true, 'Milliseconds'=>(int) ((microtime(true)-$started)*1000)]);
