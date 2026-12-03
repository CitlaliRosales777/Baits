/* Migración aditiva e idempotente: colección propia y permisos mínimos, sin reiniciar nodos. */
const target = db.getSiblingDB('moodsitto');
const name = 'bienestar_favoritos';
const validator = {$jsonSchema:{bsonType:'object',required:['_id','usuario','id','nombre','capas','volumen','duracion'],properties:{
  _id:{bsonType:'string'},usuario:{bsonType:['int','long'],minimum:1},id:{bsonType:'string',pattern:'^[a-f0-9-]{36}$'},
  nombre:{bsonType:'string',minLength:1,maxLength:40},volumen:{bsonType:['int','long'],minimum:0,maximum:100},duracion:{enum:[5,10,20,30,60]},
  capas:{bsonType:'array',minItems:1,maxItems:3,items:{bsonType:'object',required:['pista','volumen'],properties:{pista:{enum:['musica','lluvia','mar','bosque','rio','fogata','noche','viento']},volumen:{bsonType:['int','long'],minimum:0,maximum:100}}}}
}}};
if(!target.getCollectionNames().includes(name))target.createCollection(name,{validator,validationLevel:'strict',writeConcern:{w:'majority',wtimeout:5000}});
else {const result=target.runCommand({collMod:name,validator,validationLevel:'strict',writeConcern:{w:'majority',wtimeout:5000}});if(!result.ok)throw new Error('No se confirmó el validador');}
target.getCollection(name).createIndex({usuario:1,nombre:1},{name:'idx_favoritos_usuario_nombre'});
const result=target.runCommand({grantPrivilegesToRole:'historial_apicore',privileges:[{resource:{db:'moodsitto',collection:name},actions:['find','insert','update','remove']}],writeConcern:{w:'majority',wtimeout:5000}});
if(!result.ok||result.writeConcernError)throw new Error('No se confirmó el permiso de favoritos');
print('FAVORITOS_COLLECTION_AND_MINIMAL_PERMISSIONS_READY');
