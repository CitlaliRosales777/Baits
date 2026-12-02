/* Un único enum por cuenta, con validación y permisos limitados a esta colección. */
const base=db.getSiblingDB('moodsitto');
const nombre='bienestar_preferencias';
const validator={$jsonSchema:{bsonType:'object',required:['_id','tratamiento'],additionalProperties:false,properties:{_id:{bsonType:['int','long'],minimum:1},tratamiento:{enum:['sin_preferencia','femenino','masculino','neutro']}}}};
if(!base.getCollectionNames().includes(nombre))base.createCollection(nombre,{validator,validationLevel:'strict',writeConcern:{w:'majority',wtimeout:5000}});
else{const result=base.runCommand({collMod:nombre,validator,validationLevel:'strict',writeConcern:{w:'majority',wtimeout:5000}});if(!result.ok)throw new Error('No se confirmó el validador de preferencias');}
const permiso=base.runCommand({grantPrivilegesToRole:'historial_apicore',privileges:[{resource:{db:'moodsitto',collection:nombre},actions:['find','insert','update']}],writeConcern:{w:'majority',wtimeout:5000}});
if(!permiso.ok||permiso.writeConcernError)throw new Error('No se confirmó el permiso de preferencias');
print('TRATAMIENTO_COLLECTION_AND_PERMISSIONS_READY');
