<?php
declare(strict_types=1);
// La cuenta llega por stdin; ni URI ni errores con credenciales se publican.
$request=json_decode((string)stream_get_contents(STDIN),true,8,JSON_THROW_ON_ERROR);
$manager=new MongoDB\Driver\Manager('mongodb://100.94.145.63:27017,100.89.172.17:27017,100.86.5.50:27017/?replicaSet=rsMoodsitto',[
    'username'=>$request['user'],'password'=>$request['password'],'authSource'=>'moodsitto',
    'serverSelectionTimeoutMS'=>1500,'connectTimeoutMS'=>1000]);
$server=$manager->selectServer(new MongoDB\Driver\ReadPreference(MongoDB\Driver\ReadPreference::PRIMARY));
$result=['Status'=>'APROBADO','PrimaryHost'=>$server->getHost()];
if (!empty($request['write'])) {
    $marker='vps_'.bin2hex(random_bytes(16));
    $concern=new MongoDB\Driver\WriteConcern('majority',5000);
    try {
        $bulk=new MongoDB\Driver\BulkWrite();
        $bulk->insert(['accion'=>'prueba_perdida_vps','recurso'=>'infraestructura','resultado'=>'ok',
            'correlacion_id'=>$marker,'created_at'=>new MongoDB\BSON\UTCDateTime()]);
        $manager->executeBulkWrite('moodsitto.auditoria_documental',$bulk,$concern);
        $cursor=$manager->executeQuery('moodsitto.auditoria_documental',new MongoDB\Driver\Query(['correlacion_id'=>$marker]));
        if(count($cursor->toArray())!==1){throw new RuntimeException('No se leyó el documento sintético');}
        $result['MajorityWriteRead']=true;
    } finally {
        // Borra solo este UUID, incluso si la confirmación de escritura resultó incierta.
        $bulk=new MongoDB\Driver\BulkWrite();$bulk->delete(['correlacion_id'=>$marker],['limit'=>1]);
        $manager->executeBulkWrite('moodsitto.auditoria_documental',$bulk,$concern);
    }
    $cursor=$manager->executeQuery('moodsitto.auditoria_documental',new MongoDB\Driver\Query(['correlacion_id'=>$marker]));
    if(count($cursor->toArray())!==0){throw new RuntimeException('No se limpió el documento sintético');}
    $result['SyntheticDocumentRemoved']=true;
}
echo json_encode($result);
