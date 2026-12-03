// Lectura autenticada de catálogo, sin consultar diarios ni modificar MongoDB operativo.
try {
  const user = encodeURIComponent(process.env.MOODSITTO_MONGO_USER || '');
  const password = encodeURIComponent(process.env.MOODSITTO_MONGO_PASSWORD || '');
  if (!user || !password) throw new Error('CredencialNoDisponible');
  const hosts = '100.94.145.63:27017,100.89.172.17:27017,100.86.5.50:27017';
  const connection = new Mongo(`mongodb://${user}:${password}@${hosts}/moodsitto?replicaSet=rsMoodsitto&authSource=moodsitto&serverSelectionTimeoutMS=7000`);
  const catalog = connection.getDB('moodsitto');
  const hello = catalog.runCommand({ hello: 1 });
  const cartas = catalog.catalogo_emociones.find({ activo: true, nivel: 'central' }, { _id: 0, codigo: 1, nombre: 1 }).sort({ codigo: 1 }).limit(6).toArray();
  print(JSON.stringify({ motor: 'MongoDB', origen: 'moodsitto.catalogo_emociones', observedAt: new Date().toISOString(), primary: hello.primary, replicaSet: hello.setName, cartas }));
  connection.close();
} catch (error) {
  // La URI autenticada nunca forma parte de la salida ni de las evidencias.
  print(JSON.stringify({ status: 'BLOQUEADO', error: error.name, code: error.code || null }));
  quit(1);
}
