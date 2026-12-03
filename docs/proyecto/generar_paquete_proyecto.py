"""Diez PDF de proyecto basados en fuentes de Moodsitto, sin leer secretos."""
from pathlib import Path
from xml.sax.saxutils import escape
import json,hashlib,subprocess
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,PageBreak,Flowable,Image
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.pagesizes import A4,landscape
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from pypdf import PdfReader
FILE=Path(__file__).resolve();ROOT=FILE.parent.parent if FILE.parent.name=='output' else FILE.parents[3];OUT=ROOT/'output/pdf/documentos_proyecto';OUT.mkdir(parents=True,exist_ok=True)
for name,file in [('Mood','segoeui.ttf'),('MoodBold','segoeuib.ttf')]:pdfmetrics.registerFont(TTFont(name,'C:/Windows/Fonts/'+file))
pdfmetrics.registerFontFamily('Mood',normal='Mood',bold='MoodBold',italic='Mood',boldItalic='MoodBold')
W,H=landscape(A4);CW=W-72;PLUM=colors.HexColor('#514660');PALE=colors.HexColor('#eee7f1');INK=colors.HexColor('#302a39');GRAY=colors.HexColor('#655b6b')
ST={k:ParagraphStyle(k,fontName='MoodBold'if k in ['title','h2','head']else'Mood',fontSize=size,leading=lead,textColor=colors.white if k=='head'else PLUM if k=='h2'else INK,spaceAfter=gap)for k,size,lead,gap in [('title',21,27,10),('h2',12,16,8),('body',10,14,9),('small',8,11,7),('cell',9.4,13,0),('head',9.4,13,0)]}
REFS={x:subprocess.check_output(['git','-C',str(ROOT/y),'rev-parse','--short','HEAD']).decode().strip()for x,y in [('interfaz','moodsitto-acceso-fronted'),('api','moodsitto-ha-api'),('infra','moodsitto-distribuidos')]}
def P(t,s='body'):return Paragraph(t,ST[s])
def T(headers,rows):
 n=len(headers);widths=[CW/n]*n
 if n==2:widths=[190,CW-190]
 if n==3:widths=[150,280,CW-430]
 data=[[P(escape(str(x)),'head')for x in headers]]+[[P(escape(str(x)),'cell')for x in row]for row in rows]
 t=Table(data,colWidths=widths,repeatRows=1,hAlign='LEFT');t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),PLUM),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#f8f5f9')]),('VALIGN',(0,0),(-1,-1),'TOP'),('TOPPADDING',(0,0),(-1,-1),8),('BOTTOMPADDING',(0,0),(-1,-1),8),('LEFTPADDING',(0,0),(-1,-1),10),('RIGHTPADDING',(0,0),(-1,-1),10),('LINEBELOW',(0,0),(-1,-1),.35,colors.HexColor('#ded5e3'))]));return t
class Flow(Flowable):
 def __init__(self,nodes,links=True):Flowable.__init__(self);self.nodes=nodes;self.links=links;self.width=CW;self.height=112
 def draw(self):
  c=self.canv;gap=20;width=(CW-gap*(len(self.nodes)-1))/len(self.nodes)
  for i,(title,text)in enumerate(self.nodes):
   x=i*(width+gap);c.setFillColor(PALE);c.setStrokeColor(colors.HexColor('#ddcfe4'));c.roundRect(x,5,width,98,10,fill=1,stroke=1)
   for value,top,sty in [(title,91,'h2'),(text,65,'cell')]:
    p=P(escape(value),sty);_,h=p.wrap(width-20,80);p.drawOn(c,x+10,top-h)
   if self.links and i<len(self.nodes)-1:c.setStrokeColor(PLUM);c.line(x+width,54,x+width+gap-3,54);c.line(x+width+gap-3,54,x+width+gap-7,58);c.line(x+width+gap-3,54,x+width+gap-7,50)
DOCS=[]
def add(code,name,intro,flow,sections,sources):DOCS.append(dict(id=code,name=name,intro=intro,flow=flow,sections=sections,sources=sources))

add('01','Descripcion_y_alcance',
'Moodsitto reúne diario emocional, agenda y recursos voluntarios de autocuidado. Base del proyecto al 2 de diciembre de 2026; no representa una certificación de producción ni una herramienta clínica.',
[('Problema','Emociones, pendientes y pausas suelen quedar dispersos.'),('Propuesta','Un espacio personal privado, coherente y accesible.'),('Valor','Reflexión y organización, con autonomía del usuario.')],[
('Objetivos y usuarios',['Objetivo','Resultado observable'],[
['Registrar emociones','Elegir emoción, matices, palabra exterior, intensidad y nota; consultar el historial propio.'],
['Organizar el día','Separar el resumen de Inicio de la agenda completa y sus repeticiones.'],
['Acompañar una pausa','Ofrecer respiración, sonidos, recorridos, conversación y música instrumental opcionales.'],
['Dar continuidad','Navegar sin perder conversación, borrador ni reproducción visible.'],
['Usuarios','Visitantes para acceso y legales; cuentas personales para su espacio; equipo técnico para operación.']]),
('Alcance y exclusiones',['Incluido','Límite'],[
['Acceso y recuperación','Cuenta privada, registro, perfil y correo; no identidad corporativa verificada.'],
['Diario y resumen','Emociones e historial propios; días vacíos no equivalen a una emoción.'],
['Agenda','Crear, completar y eliminar recordatorios; no decisiones médicas.'],
['Cuidarme','Herramientas voluntarias y sin registro emocional automático.'],
['IA y música','Contexto consentido; catálogo instrumental cerrado; no terapia ni búsqueda musical libre.'],
['Datos y continuidad','MariaDB/MongoDB, panel, copias y ensayos de recuperación documentados.'],
['Fuera del alcance','Aplicación móvil nativa, historia clínica, pagos y conversaciones recuperables tras recargar.']]),
('Aceptación y decisiones pendientes',['Criterio','Aceptación','Responsabilidad'],[
['Aislamiento','Una cuenta no accede a datos de otra.','Backend y pruebas.'],
['Coherencia','Cada pantalla responde a una tarea distinta.','Diseño y frontend.'],
['Continuidad','Conversar y navegar mantienen el audio visible.','Integración.'],
['Recuperación','Cambio de contraseña y restauración aislada comprobables.','Operación.'],
['Entrega','Código, pruebas y documentos coinciden.','Equipo del proyecto.'],
['Pendientes','Identidad/contacto operativos, conservación, soporte y condiciones de lanzamiento.','Personas y fechas por asignar; no inventadas.']])],
['README de interfaz','docs/CUATRO_MEJORAS_BIENESTAR.md','docs/YOUTUBE.md','privacidad.html'])
add('02','Requisitos_funcionales_y_no_funcionales',
'Los IDs permiten relacionar requisitos, historias y pruebas. Las funciones se describen con criterios observables; las metas aún no acordadas se identifican como pendientes.',
[('Capturar','Cuenta, emoción y recordatorios.'),('Acompañar','Bienestar, conversación y música opcionales.'),('Verificar','Aislamiento, continuidad y operación.')],[
('Requisitos RF01–RF07',['ID / función','Criterio de aceptación'],[
['RF01 · Acceso y registro','Validar campos y sesión; un error conserva el formulario y retira la carga.'],
['RF02 · Recuperación','Correo desde VPS; token de un uso; invalidar credencial y sesiones anteriores tras cambiar.'],
['RF03 · Selector emocional','Seis emociones, seis matices y seis exteriores; varios matices y una palabra exterior.'],
['RF04 · Historial','Guardar con UUID y confirmación de servidor; consultar solo registros propios.'],
['RF05 · Agenda','Una vez, diaria o semanal; completar por fecha válida; editar y eliminar.'],
['RF06 · Inicio','Resumen de hoy, accesos al registro y agenda, y resumen emocional semanal.'],
['RF07 · Perfil y trato','Editar campos permitidos; femenino, masculino, neutro o sin especificar sin inferir sexo.']]),
('Requisitos RF08–RF14',['ID / función','Criterio de aceptación'],[
['RF08 · IA consentida','Aceptar contexto; emociones/agenda propias si se autoriza; errores sin respuesta inventada.'],
['RF09 · Chat persistente','Navegar conserva mensajes y borrador; recargar o cerrar sesión los elimina.'],
['RF10 · Audio y favoritos','Hasta tres pistas, niveles independientes y favoritos de la cuenta.'],
['RF11 · Respiración/recorridos','Guía ajustable sin retención; pausa y salida voluntarias.'],
['RF12 · Semana emocional','Siete días locales; lectura completa sin truncar por el límite del listado.'],
['RF13 · Música del producto','Solo IDs aprobados; rechazar Bad Bunny y enlaces ajenos al catálogo.'],
['RF14 · Conversación con audio','Video visible encima del chat; escribir no pausa; cerrar video sí pausa.']]),
('Requisitos no funcionales',['Área','Requisito','Verificación'],[
['RNF01 · Privacidad','Dueño desde token; claves en backend.','Dos cuentas y revisión de fuentes.'],
['RNF02 · Móvil','Sin desbordamiento; video al menos 200 × 200 px.','360/1440 y ventanas bajas.'],
['RNF03 · Accesibilidad','Etiquetas, foco, teclado, Escape y movimiento reducido.','Revisión manual y automatizada.'],
['RNF04 · Integridad','UUID idempotente, mayoría MongoDB y esquemas de entrada.','Reintento y rechazos de datos inválidos.'],
['RNF05 · Resiliencia','Error explícito y copias restaurables.','Ensayos separados; no prometer SLA.'],
['RNF06 · Operación','No reiniciar runners HP ni servicios de terceros.','Comparar PID y alcance de servicios.'],
['RNF07 · Rendimiento','Definir presupuestos por ruta y concurrencia.','Meta pendiente de medición y acuerdo.']])],
['Schemas/TableroSchema.php','Core/Router.php','js/espacio.js','js/youtube.js','evidencias JSON'])
add('03','Historias_de_usuario_y_flujos',
'Las historias expresan tareas de la persona y resultados verificables. El equipo técnico opera servicios; no se presupone un panel clínico ni acceso general a diarios.',
[('Visitante','Conocer, registrarse y recuperar acceso.'),('Cuenta personal','Registrar, organizar, reflexionar y escuchar.'),('Equipo técnico','Publicar, revisar servicios y recuperar.')],[
('Historias principales',['Historia','Necesidad','Aceptación'],[
['HU01 · Cuenta','Acceder con mis datos.','Validación, sesión y trato opcional.'],
['HU02 · Emoción','Reconocer matices sin perder mi nota.','Volver conserva elecciones y borrador.'],
['HU03 · Agenda','Organizar y completar el día correcto.','La repetición determina fechas vigentes.'],
['HU04 · Contexto','Decidir qué comparte el chat.','Permiso explícito y opción de desactivar contexto.'],
['HU05 · Música','Elegir una canción apropiada.','Tarjeta real y un clic, sin otra confirmación.'],
['HU06 · Continuidad','Hablar mientras escucho.','Mismo video visible y reproducción continua.']]),
('Flujos de diario y agenda',['Dado','Cuando','Entonces'],[
['Estoy en el selector','Elijo emoción y varios matices','Recibo las seis palabras exteriores de la emoción.'],
['Escribí una nota','Regreso un paso','Conservo texto y selección.'],
['La red falló al guardar','Reintento con el mismo UUID','No se duplica la escritura.'],
['Hay una tarea semanal','Completo una fecha válida','Se conserva el avance de ese día.'],
['Abrí un modal de agenda','Cancelo o pulso Escape','Se cierra y vuelve el foco al control de origen.']]),
('Flujos de música y excepciones',['Acción','Resultado esperado'],[
['Pedir música o recibir una sugerencia','La IA elige un ambiente y aparecen canciones aprobadas, sin tutorial.'],
['Pulsar una canción','Se abre video visible; se intenta reproducir según el navegador.'],
['Abrir o minimizar el chat','Continúa el mismo audio; video encima y composición visible.'],
['Pedir silencio','Cancelar sugerencias, desactivar modo automático y pausar si corresponde.'],
['Artista o enlace no aprobado','Rechazarlo sin iniciar ni sustituir un video ajeno.'],
['429 o 503','Conservar texto y permitir reintento; no inventar respuesta.'],
['Cerrar video o sesión','Pausar música; al salir, destruir el reproductor y la conversación temporal.']])],
['trackingmazz0o.html','agenda.html','js/chat.js','js/youtube.js'])

add('04','Diseno_UX_UI_y_accesibilidad',
'Una tarea principal por pantalla, identidad original y estados comprensibles. El diseño conserva logo, cartas, colores suaves, decoraciones y footer de Moodsitto.',
[('Público','Presentación, acceso, registro, recuperación y legales.'),('Mi espacio','Inicio, Emociones, Cuidarme, Agenda y Perfil.'),('Persistente','Chat, sonido y video aprobado al navegar.')],[
('Mapa y jerarquía',['Pantalla','Prioridad visual y recorrido'],[
['Inicio','Cómo llegas hoy → registro; día actual → agenda; semana → resumen.'],
['Mis emociones','Selección progresiva → matices → nota → guardar → historial.'],
['Agenda','Fecha y pendientes → nueva tarea → detalle/edición.'],
['Cuidarme','Respirar, Reflexionar, Sonidos, Recorridos y Conectar por pestañas.'],
['Perfil','Datos permitidos, forma de trato, preferencias y sesión.'],
['Legales y recuperación','Enlaces públicos y textos claros, sin anunciar contacto de ejemplo como operativo.']]),
('Sistema de patrones y estados',['Patrón','Regla de interfaz'],[
['Marca','Logo y nombre originales; © Moodsito 2026 y enlaces legales.'],
['Carga','Logo grande con zoom suave y ocho frases aleatorias; respetar movimiento reducido.'],
['Formulario','Etiquetas visibles, opción mostrar contraseña, campos opcionales y errores junto al contexto.'],
['Confirmación','Separar guardando, guardado, fallo y vacío real.'],
['Chat','Mensajes como contenido; música en tarjetas accionables, sin tutoriales repetidos.'],
['Video y conversación','Video encima del chat; mínimo visible de 200 px; adaptación al visualViewport.'],
['Audio ambiental','Mini compacto recuperable; no reservar una franja blanca.']]),
('Accesibilidad y revisión visual',['Prueba','Criterio de aceptación'],[
['Teclado','Tab alcanza controles; Escape cierra el elemento esperado.'],
['Foco','Al cancelar, volver al origen; no enviar foco a controles cubiertos.'],
['Móvil','360/1440 sin desbordamiento; probar alturas bajas y teclado del dispositivo.'],
['Composición con música','Video y textarea visibles juntos; apertura del chat no pausa.'],
['Lectura','Contraste, texto largo, acentos y mensajes de error comprensibles.'],
['Movimiento','Preferencia del sistema/perfil desactiva animación innecesaria.'],
['Validación pendiente','Lector de pantalla e iPhone físico; automatización no equivale a aprobación universal.']])],
['css/producto.css','css/reproductor.css','css/youtube.css','js/carga-moodsitto.js'])
add('05','Arquitectura_tecnica',
'Frontend HTML/CSS/JavaScript, APIcore PHP y responsabilidades separadas para MariaDB y MongoDB. La interfaz pública usa HTTPS y la API bajo el mismo origen.',
[('Navegador','Marco persistente y vistas internas.'),('APIcore','Router, middleware, controlador y servicios.'),('Datos','MariaDB para cuenta/agenda; MongoDB para diario/bienestar.'),('Servicios','Groq, YouTube y correo SMTP.')],[
('Decisiones de arquitectura',['Decisión','Motivo y consecuencia'],[
['Marco persistente','Cambiar una vista no destruye conversación, borrador, audio o iframe musical.'],
['Frontera de backend','Secretos, dueño autenticado, esquemas y reglas fuera del navegador.'],
['Dos motores','Relaciones en cuentas/agenda; documentos para catálogo emocional, historial y preferencias.'],
['Catálogo musical cerrado','IDs revisados en servidor; sin búsquedas libres ni URLs ejecutables del modelo.'],
['IA estructurada','Reply y mood validado; reglas de negocio no dependen de HTML del modelo.']]),
('Despliegue y confianza',['Componente','Función','Límite'],[
['HTTPS público','moodsito.lvltechmx.com y /api.','Entrada del VPS no es redundancia pública automática.'],
['Servicios propios','Nginx aislado, PHP-FPM y trabajador de correo.','No afectar otros sitios o runners.'],
['SQL','Tres nodos y dos proxies documentados.','Roles activos se consultan; recorridos concretos de failover.'],
['MongoDB','Tres miembros y confirmación de mayoría.','Depende de quorum, nodos y red.'],
['Copias','Cifradas, custodia separada y restauración ensayada.','No garantiza pérdida cero ni un tiempo universal.'],
['Cuatro equipos','VPS, HP, Windows fijo y laptop.','Una función alternativa no elimina todo fallo físico o de red.']]),
('Fallo de dependencias',['Dependencia','Comportamiento esperado','Verificación'],[
['MariaDB','No confirmar acceso o agenda sin ruta utilizable.','Error y nueva conexión por ruta alternativa.'],
['MongoDB','No presentar fallo como historial vacío.','Indicar fuente no disponible; no inventar datos.'],
['Groq','Conservar mensaje ante 429/503 o respuesta inválida.','Reintento y evidencia de error.'],
['YouTube','Avisar si video no insertable o inicio bloqueado.','Control nativo; conservar opciones locales de audio.'],
['SMTP','No confundir encolado con recepción real.','Revisar trabajador y bandeja de prueba.'],
['VPS público','La HA de datos no mantiene por sí sola el sitio.','Comprobar HTTPS; plan de entrada alterna pendiente.'],
['Navegador','Recarga termina estado temporal.','Datos ya guardados permanecen en la cuenta.']])],
['Core/Application.php','js/espacio.js','produccion/README.md','demo-vps/nginx-isolado.conf'])
add('06','Modelo_y_diccionario_de_datos',
'La identidad común es UserId de APIcore. La relación con documentos MongoDB es lógica: no existe una FK distribuida entre ambos motores.',
[('users','Identidad, hash de contraseña y datos permitidos.'),('users_tokens','Hash del token, creación y vencimiento.'),('Agenda / diario','Usuario + UUID en el motor correspondiente.')],[
('Entidades y persistencia',['Entidad','Clave y propósito'],[
['MariaDB · users','UserId; Username y Email únicos; estado y rol.'],
['MariaDB · users_tokens','TokenId; UserId; TokenHash único; fechas de creación y expiración.'],
['MariaDB · tablero_recordatorios','(user_id, recordatorio_id); detalle JSON; FK y borrado en cascada.'],
['MongoDB · historial_emociones_apicore','Cuenta + registro_id; grupo emocional y fecha; escritura con mayoría.'],
['MongoDB · catalogo_emociones','Cartas y etiquetas activas; no modifica el historial al desactivar una carta.'],
['MongoDB · bienestar_favoritos','Cuenta:UUID; mezcla local, volumen y duración.'],
['MongoDB · bienestar_preferencias','Forma de trato por cuenta; no sexo inferido.']]),
('Diccionario de cuenta y sesión',['Campo','Tipo o límite','Regla'],[
['UserId','INT UNSIGNED','Autoincremental; identidad autenticada.'],
['Username','VARCHAR(16)','Obligatorio y único.'],
['Password','VARCHAR(255)','Hash; nunca devolver al cliente.'],
['Name','VARCHAR(45)','Obligatorio.'],
['Apellidos','VARCHAR(25) cada uno','Paterno obligatorio; materno opcional.'],
['Email / teléfonos','100 / 15 caracteres','Opcionales en esquema; formato validado y correo único.'],
['BirthDate','DATE','Fecha real si se especifica.'],
['UserStatus / UserRole','ENUM','Valores permitidos; no elevar privilegios desde registro público.'],
['TokenHash y fechas','VARCHAR(255), DATETIME','Hash único y caducidad; no registrar token plano.']]),
('Diccionario de diario, agenda y bienestar',['Objeto','Límite y significado'],[
['group / intensidad','1–20 entradas por envío; intensidad entera de 1 a 10.'],
['core / subs / fine','Etiquetas de hasta 80 caracteres; listas de hasta 20 etiquetas.'],
['note','Opcional, hasta 4.000 caracteres por entrada; información potencialmente sensible.'],
['Agenda: nombre / dosis','Hasta 100 / 50 caracteres; dosis opcional.'],
['Agenda: hora y fechas','HH:mm, YYYY-MM-DD; fin no anterior al inicio.'],
['Agenda: reglas','Tipo medicamento/cita/actividad/otro; una/diaria/semanal; días 1–7.'],
['Favoritos','Nombre 1–40; 1–3 pistas; niveles 0–100 y UUID propio.'],
['Estado temporal','Chat, recorridos, respiración y video en memoria; no historia persistente de conversación.'],
['Retención','Definir plazos y baja en ambos motores y copias; decisión operativa pendiente.']])],
['04-esquema-apicore.sql','05-tablero-apicore.sql','Schemas/TableroSchema.php','Services/Bienestar.php'])

add('07','Contrato_de_API',
'Base: https://moodsito.lvltechmx.com/api. JSON UTF-8 y Authorization: Bearer TOKEN para rutas privadas. Los ejemplos son sintéticos; nunca contienen credenciales o tokens reales.',
[('Solicitud','Método, ruta, JSON y token cuando corresponde.'),('Validación','Sesión, permiso, dueño y esquema.'),('Respuesta','Datos confirmados o error uniforme.')],[
('Autenticación y convenciones',['Método / ruta','Entrada y resultado'],[
['POST /auth/login','Público. Username y Password; retorna sesión y data.token tras validar estado y hash.'],
['POST /auth/logout','Sesión. Revoca el token presentado; status ok.'],
['POST /users','Registro público validado; rol limitado por servidor; 201.'],
['GET /users/{id}','Cuenta autorizada. Devuelve perfil permitido sin Password.'],
['PATCH /users/{id}','Cuenta autorizada. Actualización parcial de campos permitidos.'],
['Convenciones','Éxitos con data o status según ruta; error uniforme {error: mensaje}. Usar el contrato de cada router.']]),
('Tablero, agenda y bienestar',['Método / ruta','Contrato resumido'],[
['GET /tablero/catalogo-emociones','Catálogo activo para la cuenta autenticada.'],
['GET /tablero/emociones','Listado propio acotado; no equivale a consulta semanal completa.'],
['PUT /tablero/emociones/{uuid}','group: core, subs, fine, note e intensity; dueño desde token.'],
['GET /tablero/recordatorios','Lista propia en MariaDB.'],
['PUT / DELETE /tablero/recordatorios/{uuid}','Detalle validado / eliminación por clave propia.'],
['GET /tablero/resumen-semanal','semana=YYYY-MM-DD, lunes; siete días y comparación.'],
['GET / PUT /tablero/bienestar/tratamiento','Preferencia gramatical validada, por cuenta.'],
['GET / PUT / DELETE /tablero/bienestar/favoritos','Listado; PUT/DELETE requieren /{uuid}; mezcla propia validada.']]),
('IA, música y errores',['Ruta o estado','Contrato','Acción del cliente'],[
['GET /chat/status','enabled, provider, consent, personalContext.','Obtener versión de consentimiento vigente.'],
['POST /chat','consent, context y messages alternados; reply y music.','Máximo 101 mensajes y 60.000 caracteres.'],
['GET /youtube/status','restrictedCatalog e items aprobados.','No iniciar video fuera de esos IDs.'],
['POST /youtube/search','query hasta 240 bytes; coincidencias internas.','Seis/minuto/cuenta; no búsqueda libre.'],
['400','Entrada inválida o música fuera de catálogo.','Corregir; no repetir idéntico indefinidamente.'],
['401 / 403','Sesión o permiso.','Renovar acceso o explicar restricción.'],
['404 / 405','Recurso o método inexistente.','Revisar ruta y contrato.'],
['429 / 503','Frecuencia o dependencia no disponible.','Conservar borrador y permitir reintento.']])],
['Routers/AuthRouter.php','Routers/TableroRouter.php','ChatRouter.php','YoutubeRouter.php','Core/Response.php'])
add('08','Seguridad_y_privacidad',
'Diseño y operación de controles, con pendientes explícitos. Este documento no acredita cumplimiento legal, seguridad exhaustiva ni aptitud clínica.',
[('Minimizar','Datos necesarios y cuenta propia.'),('Separar','Secretos y reglas en servidor.'),('Verificar','Permisos, copias y evidencia sin secretos.')],[
('Activos, amenazas y controles',['Activo / amenaza','Control presente','Pendiente o comprobación'],[
['Cuenta y sesión','Hash de contraseña; caducidad y revocación.','Auditar configuración y resistencia a abuso.'],
['Datos ajenos','Dueño desde token y claves por cuenta.','Pruebas de aislamiento en cada recurso nuevo.'],
['Secretos de servicios','Archivo privado en backend; no frontend ni PDF.','Rotación y custodia de accesos acordadas.'],
['Contenido de IA','Prompt fijo, JSON/enums validados y textContent.','La IA puede equivocarse; no decisiones clínicas.'],
['Contenido musical','Catálogo e IDs revisados; validar cambios de video.','Revisar contenido y disponibilidad antes de nuevas altas.'],
['Pérdida o fallo','Copias cifradas y recuperación ensayada.','Calendario acordado y restauraciones verificadas.']]),
('Consentimiento y proveedores',['Dato','Tratamiento y límite'],[
['Contexto personal','Si se autoriza: hasta 20 registros emocionales y 50 recordatorios vigentes propios.'],
['Forma de trato','Solo enum elegido; no deducir sexo, identidad o capacidades.'],
['Conversación','En memoria; proveedor externo procesa mensajes según sus condiciones.'],
['Recomendación musical','Ambiente cerrado se consulta contra catálogo local; no enviar notas como búsqueda.'],
['YouTube','Al reproducir, recibe datos técnicos del reproductor visible; no consultas musicales libres.'],
['Recuperación','Token de un uso y SMTP autenticado; secretos fuera de repositorios.'],
['Consentimiento actual','moodsitto-groq-musica-v4; contexto personal desactivable y música automática opcional.']]),
('Antes de usuarios reales',['Acción','Resultado exigido','Responsabilidad por asignar'],[
['Identidad y contacto','Responsable y canal operativo; no correo de ejemplo.','Responsable del servicio.'],
['Retención y baja','Plazos, eliminación, ambos motores y efecto sobre copias.','Producto, datos y operación.'],
['Proveedores','Revisar condiciones de Groq, YouTube y correo y comunicar su uso.','Producto y privacidad.'],
['Seguridad','Permisos, dependencias, rate limits y exposición de red.','Backend y revisión de seguridad.'],
['Incidentes','Canal, responsable, revocación, recuperación y registro.','Operación.'],
['Bienestar','Contenido, límites y acceso a ayuda humana revisados.','Producto y revisión competente.']])],
['privacidad.html','Core/Security.php','Services/ContextoChat.php','Services/YoutubeCatalog.php','correo/README.md'])
add('09','Plan_de_pruebas_y_aceptacion',
'Separar unidad, integración, navegador y recuperación. Un ensayo histórico no es un monitor permanente ni una nueva autorización para detener servicios.',
[('Unidad','Esquemas y reglas, sin datos reales.'),('Integración','API y cuentas sintéticas.'),('Navegador','Tarea real, foco, móvil y continuidad.'),('Operación','Restauración aislada y alcance acotado.')],[
('Cobertura y evidencia',['Nivel','Evidencia','Límite'],[
['API PHP','99 pruebas y 957 aserciones en esta revisión.','No mide capacidad o seguridad exhaustiva.'],
['Interfaz','360/1440 y alturas bajas; audio y conversación reales en Chromium.','iPhone físico pendiente.'],
['Catálogo','Rechazo de Bad Bunny y enlaces no aprobados.','Revisión editorial de cada alta futura.'],
['Semana emocional','Ensayo con más de 100 registros y límites de fecha local.','No se repite en cada publicación.'],
['Recuperación','Restauración desde SO nuevo documentada.','Recursos aislados; no apagado completo del host público.']]),
('Matriz de aceptación',['Caso / requisito','Acción','Resultado'],[
['QA01 · RF01','Acceso válido e inválido.','Sesión o error; carga se retira.'],
['QA02 · RF03/04','Matices múltiples y reintento de UUID.','Selección conservada; sin duplicado.'],
['QA03 · RF05','Crear, completar y borrar tarea.','Cuenta y fecha correctas.'],
['QA04 · RF07','Elegir forma de trato al registrar.','Perfil actualizado antes del primer chat.'],
['QA05 · RF08/09','Conversar y navegar.','Hilo y borrador continúan.'],
['QA06 · RF10','Guardar favorito y recargar.','Favorito pertenece a la cuenta.'],
['QA07 · RF12','Más de 100 registros en la semana.','Resumen no truncado.'],
['QA08 · RF13','Artista o ID fuera de catálogo.','Rechazo antes de reproducir.'],
['QA09 · RF14','Abrir chat, escribir y recibir respuesta.','Mismo video visible y audio continuo.'],
['QA10 · Recuperación','Reutilizar token consumido.','Rechazo; sesiones antiguas revocadas.']]),
('Ejecución y salida',['Actividad','Procedimiento'],[
['Suite API','php apicore/api/v1/php/tests/run.php; guardar salida resumida.'],
['Navegador','Tarea principal a 360/1440; teclado, foco, errores y texto largo.'],
['Música y chat','Confirmar PLAYING y mismo ID al abrir/minimizar y recibir respuesta.'],
['Errores','Simular fallo acotado o comprobar 429; preservar borrador.'],
['Restauración','Runbook aislado; verificar objetivo y recursos antes de borrar o detener.'],
['Defectos','Ruta, acción, resultado actual/esperado, impacto, versión y evidencia.'],
['Salida','Sin bloqueantes en recorridos acordados; límites pendientes explícitos.'],
['Pendientes','iPhone físico, lector de pantalla, carga concurrente y revisión de seguridad.']])],
['tests/run.php','docs/youtube-validacion.json','docs/cuatro-mejoras-validacion.json','recuperacion-so-gpl.json'])
add('10','Plan_de_trabajo_despliegue_y_operacion',
'Plan de base para un proyecto implementado. No inventa calendario aprobado, presupuesto, nombres de responsables ni un SLA.',
[('Preparar','Versiones, pruebas y paquete sin secretos.'),('Publicar','Release propio y configuración privada.'),('Verificar','HTTPS, API y tarea de usuario.'),('Aceptar o volver','Registrar resultado o restaurar release previo.')],[
('Fases y entregables',['Fase','Entregable','Estado / siguiente decisión'],[
['Definir','Alcance, requisitos, historias y responsables.','Base creada; validar con el equipo.'],
['Diseñar','Mapa, patrones, prototipos y accesibilidad.','Implementado; revisión con usuarios pendiente.'],
['Construir','Frontend, API, motores y servicios.','Ramas revisables y trazabilidad.'],
['Integrar','Contexto, correo, sonidos y catálogo musical.','Recorridos reales; continuar pruebas físicas.'],
['Verificar','Aceptación, seguridad, recuperación y capacidad.','Evidencias parciales; no certificación.'],
['Operar','Release, reversión, soporte y monitoreo.','Dominio publicado; objetivos y responsables por acordar.']]),
('Procedimiento de publicación',['Momento','Control'],[
['Antes','Revisar árbol de trabajo, pruebas, alcance y configuración privada.'],
['Paquete','Incluir solo fuentes seguidas y recursos permitidos; excluir secretos y fixtures.'],
['Durante','Reiniciar solo servicios propios; no motores, sitios ajenos ni runners HP.'],
['Después','Comparar fuente y recursos publicados; acceso, lectura y acción principal.'],
['Reversión','Volver al release anterior; no deshacer datos de forma ciega.'],
['Ramas','Subir cambios y actualizar PR; no fusionar automáticamente.'],
['Registro','Fecha, commits, resultado, persona operadora y corrección si hubo error.']]),
('Operación propuesta',['Área','Acción','Evidencia'],[
['Disponibilidad','Consultar HTTPS/API y roles activos.','Hora, nodo y respuesta.'],
['Copias','Integridad, custodia y restauración según calendario acordado.','Hash y ensayo documentado.'],
['Seguridad','Dependencias, credenciales y permisos; rotación cuando corresponda.','Registro sin secretos.'],
['Catálogo musical','ID, canal, contenido e inserción antes de cada alta.','Revisión y prueba aprobadas.'],
['Soporte','Canal y responsable; separar ayuda técnica de atención emocional.','Seguimiento y cierre.'],
['Cambios','PR, pruebas proporcionales y documentación.','Commit y versión publicada.'],
['Continuidad','Ensayo aislado sin afectar infraestructura ajena.','Runbook repetible y límites claros.']])],
['demo-vps/desplegar.py','demo-vps/control-publicacion.py','produccion/README.md','CIERRE_RESILIENCIA_2026-12-01.md'])

DISPLAY={'01':'Descripción y alcance','02':'Requisitos funcionales y no funcionales','03':'Historias de usuario y flujos','04':'Diseño UX/UI y accesibilidad','05':'Arquitectura técnica','06':'Modelo y diccionario de datos','07':'Contrato de API','08':'Seguridad y privacidad','09':'Plan de pruebas y aceptación','10':'Plan de trabajo, despliegue y operación'}
def render(item):
 code=item['id'];name=item['name'];display=DISPLAY[code];path=OUT/(code+'_'+name+'.pdf');story=[]
 for index,(title,heads,rows)in enumerate(item['sections']):
  if index:story.append(PageBreak())
  story.append(P(code+' · '+(display if index==0 else title),'title'))
  if index==0:story.extend([P(item['intro']),Flow(item['flow'],links=code!='06'),Spacer(1,8),P(title,'h2')])
  else:story.append(P('Moodsitto · versión de base del proyecto. Los pendientes y límites se distinguen de los controles implementados.','small'))
  story.append(T(heads,rows));story.append(Spacer(1,9));story.append(P('Fuentes: '+escape(' · '.join(item['sources'])),'small'))
 if code=='04':
  story.extend([PageBreak(),P('Referencia visual · video y conversación','title'),P('Captura real de HTTPS con una cuenta sintética y una pista instrumental aprobada. El mismo iframe permanece visible mientras se utiliza el chat.')])
  image=Image(str(ROOT/'moodsitto-acceso-fronted/docs/tecnica/figuras/video-chat-doc.png'));image._restrictSize(220,350)
  notes=P('<b>Video encima del chat</b><br/>Conservar al menos 200 × 200 px del reproductor, controles nativos y marca de YouTube.<br/><br/><b>Continuidad</b><br/>Abrir, minimizar, escribir y recibir una respuesta no cambia la canción.<br/><br/><b>Pantallas bajas</b><br/>Aprovechar visualViewport; simplificar cabecera y mantener el cierre de música accesible.<br/><br/><b>Límites</b><br/>Cerrar u ocultar el video pausa. Probar el dispositivo físico y ayudas de accesibilidad antes del lanzamiento.')
  block=Table([[image,notes]],colWidths=[250,CW-250]);block.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(1,0),(1,0),20)]));story.append(block)
 if code=='07':
  story.extend([PageBreak(),P('Ejemplos sintéticos de intercambio','title'),P('Los marcadores de credenciales y consentimiento deben sustituirse en un entorno privado. No copiar valores de una sesión real al documento.')])
  examples=[('PUT /tablero/emociones/{uuid}',{'group':[{'core':'Calma','subs':['Tranquilo'],'fine':[],'note':'Nota ficticia','intensity':4}]}),('POST /chat',{'consent':'<valor de GET /chat/status>','context':False,'messages':[{'role':'user','content':'Quiero conversar'}]}),('Respuesta de chat',{'data':{'reply':'Te acompaño en esta pausa.','music':{'mood':'calma'},'provider':'Groq','contextIncluded':False}}),('POST /youtube/search',{'query':'piano'}),('Error de contenido no autorizado',{'error':'Ese contenido no está en el catálogo de bienestar de Moodsitto.'})]
  for label,payload in examples:story.extend([P(label,'h2'),P(escape(json.dumps(payload,ensure_ascii=False)),'body')])
  story.append(T(['Recuperación pública','Entrada y resultado'],[['POST /auth/forgot-password','Email; respuesta genérica 200 sin revelar existencia de cuenta.'],['POST /auth/reset-password','Token hexadecimal de 64 caracteres y Password; consumo de un uso y nueva autenticación.']]))
  story.append(P('Un UUID representa la misma escritura al reintentar. El dueño sale del token; el cuerpo no autoriza acceder a otra cuenta.','small'))
 def frame(c,doc):
  c.setTitle(display);c.setAuthor('Equipo Moodsitto');c.setFillColor(PLUM);c.setFont('MoodBold',9);c.drawString(36,H-27,'MOODSITTO / DOCUMENTOS DEL PROYECTO');c.setFont('Mood',8);c.drawRightString(W-36,H-27,'2 de diciembre de 2026 · v1.0');c.setStrokeColor(colors.HexColor('#ded5e3'));c.line(36,H-36,W-36,H-36);c.setFillColor(GRAY);c.drawString(36,21,code+' · '+display);c.drawRightString(W-36,21,str(doc.page))
 doc=SimpleDocTemplate(str(path),pagesize=(W,H),rightMargin=36,leftMargin=36,topMargin=53,bottomMargin=36);doc.build(story,onFirstPage=frame,onLaterPages=frame)
 reader=PdfReader(path);text='\n'.join(p.extract_text()or''for p in reader.pages);assert len(text)>1600 and all(float(p.mediabox.width)>float(p.mediabox.height)for p in reader.pages)
 return {'id':code,'documento':display,'archivo':path.name,'paginas':len(reader.pages),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'fuentes':item['sources']}
if __name__=='__main__':
 assert len(DOCS)==10
 manifest=[render(item)for item in DOCS]
 (OUT/'manifest.json').write_text(json.dumps({'fecha':'2026-12-02','formato':'A4 horizontal','documentos':manifest,'referencias':REFS,'alcance':'Base documental específica de Moodsitto, con decisiones pendientes y límites explícitos.'},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 print(json.dumps({'documentos':len(manifest),'paginas':sum(x['paginas']for x in manifest),'archivos':[x['archivo']for x in manifest]},ensure_ascii=True))
