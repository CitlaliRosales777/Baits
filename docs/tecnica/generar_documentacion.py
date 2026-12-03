"""Manual técnico visual en A4 horizontal, con fuentes públicas y capturas sintéticas.

Ejecutar con el Python del runtime documental de Codex. No abre archivos .env,
credenciales, volcados de datos ni claves. Las figuras son vectoriales de ReportLab.
"""
from pathlib import Path
import json
import math
import subprocess
import argparse
from xml.sax.saxutils import escape

from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph, Table, TableStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import ImageReader

archivo = Path(__file__).resolve()
raiz_predefinida = archivo.parent.parent if archivo.parent.name == 'output' else archivo.parents[3]
parser = argparse.ArgumentParser(description='Genera el PDF técnico horizontal sin leer secretos')
parser.add_argument('--workspace', type=Path, default=raiz_predefinida)
parser.add_argument('--output', type=Path)
args = parser.parse_args()
ROOT = args.workspace.resolve()
FRONT = ROOT / 'moodsitto-acceso-fronted'
API = ROOT / 'moodsitto-ha-api'
INFRA = ROOT / 'moodsitto-distribuidos'
CAP = archivo.parent / 'figuras' if (archivo.parent / 'figuras').is_dir() else ROOT / 'output/playwright'
OUT = args.output or ROOT / 'output/pdf/Moodsitto_documentacion_tecnica.pdf'
OUT.parent.mkdir(parents=True, exist_ok=True)
for name, filename in [('UI', 'segoeui.ttf'), ('UIB', 'segoeuib.ttf')]:
    pdfmetrics.registerFont(TTFont(name, str(Path('C:/Windows/Fonts') / filename)))
pdfmetrics.registerFontFamily('UI', normal='UI', bold='UIB', italic='UI', boldItalic='UIB')
W, H = landscape(A4)
M, CW = 36, W - 72
INK = colors.HexColor('#26232c')
PLUM = colors.HexColor('#514660')
MUTED = colors.HexColor('#635d6a')
PAPER = colors.HexColor('#f7f5f2')
LILAC = colors.HexColor('#ede5ef')
GREEN = colors.HexColor('#4b6a57')
BORDER = colors.HexColor('#ded8e1')
ROSE = colors.HexColor('#f3e8e5')
C = canvas.Canvas(str(OUT), pagesize=(W, H), pageCompression=1)
C.setTitle('Documentación técnica de Moodsitto')
C.setAuthor('Equipo Moodsitto')
C.setSubject('Arquitectura, interfaz, datos, IA, operación y evidencias verificadas')
PAGE = 0


def ref(folder):
    return subprocess.check_output(['git', 'rev-parse', '--short', 'HEAD'], cwd=folder, text=True).strip()


REFS = {k: ref(v) for k, v in [('frontend', FRONT), ('api', API), ('infra', INFRA)]}
DR = json.loads((INFRA / 'docs/pruebas/recuperacion-so-gpl.json').read_text(encoding='utf-8-sig'))


def p(text, x, top, width, size=10.5, color=INK, bold=False, limit=None, leading=None):
    """Párrafo medido antes de dibujarlo; evita recortes silenciosos en las páginas."""
    style = ParagraphStyle('t', fontName='UIB' if bold else 'UI', fontSize=size,
                           leading=leading or size * 1.45, textColor=color, spaceAfter=0)
    item = Paragraph(text, style)
    _, height = item.wrap(width, H)
    if limit is not None and height > limit + .1:
        raise ValueError(f'Texto fuera de su caja: {text[:70]} ({height}>{limit})')
    if top + height > H - 8:
        raise ValueError(f'Texto fuera de página {PAGE}: {text[:70]}')
    item.drawOn(C, x, H - top - height)
    return height


def rect(x, top, width, height, fill=PAPER, border=None, radius=10):
    C.setFillColor(fill)
    C.setStrokeColor(border or fill)
    C.roundRect(x, H - top - height, width, height, radius, fill=1, stroke=bool(border))


def node(x, top, width, height, title, text='', fill=LILAC):
    rect(x, top, width, height, fill)
    titulo_alto = p(title, x + 13, top + 12, width - 26, 12, bold=True, limit=38)
    if text:
        inicio = max(40, 12 + titulo_alto + 7)
        p(text, x + 13, top + inicio, width - 26, 9.8, limit=height - inicio - 9)


def arrow(x1, t1, x2, t2, label='', dashed=False):
    y1, y2 = H - t1, H - t2
    C.setStrokeColor(PLUM); C.setFillColor(PLUM); C.setLineWidth(1.3)
    if dashed:
        C.setDash(4, 3)
    C.line(x1, y1, x2, y2); C.setDash()
    a = math.atan2(y2 - y1, x2 - x1)
    path = C.beginPath(); path.moveTo(x2, y2)
    for delta in [-.45, .45]:
        path.lineTo(x2 - 6 * math.cos(a + delta), y2 - 6 * math.sin(a + delta))
    path.close(); C.drawPath(path, fill=1, stroke=0)
    if label:
        ancho = min(130, max(42, abs(x2-x1)-8))
        etiqueta = Paragraph(escape(label), ParagraphStyle('etiqueta',fontName='UI',fontSize=7.8,leading=10))
        _, alto = etiqueta.wrap(ancho,H)
        rect((x1+x2)/2-ancho/2-2,(t1+t2)/2-31,ancho+4,alto+4,colors.white,radius=2)
        p(label, (x1+x2)/2 - ancho/2, (t1+t2)/2 - 29, ancho, 7.8, MUTED, leading=10)


def page(title, intro, source=''):
    global PAGE
    PAGE += 1
    C.setFillColor(colors.white); C.rect(0, 0, W, H, fill=1, stroke=0)
    p('MOODSITTO  /  DOCUMENTACIÓN TÉCNICA', M, 22, 560, 8.5, PLUM, True)
    p('2 de diciembre de 2026', W - 180, 22, 145, 8.5, MUTED)
    p(title, M, 48, CW, 23, colors.black, True, 36)
    p(intro, M, 88, CW, 10.5, MUTED, limit=34)
    C.setStrokeColor(BORDER); C.setLineWidth(.5); C.line(M, 37, W-M, 37)
    p('Moodsitto  |  Arquitectura e implementación', M, H-28, 470, 8, MUTED)
    p(f'{PAGE:02d} / 23', W-90, H-28, 55, 8.5, MUTED)
    if source:
        p(source, M, H-52, CW, 7.6, MUTED, limit=20)
    C.bookmarkPage(f'pagina-{PAGE}')
    C.addOutlineEntry(title, f'pagina-{PAGE}', 0)


def end():
    C.showPage()


def note(title, text, x=M, top=435, width=CW, height=87, fill=PAPER):
    rect(x, top, width, height, fill)
    if height <= 70:
        p(f'<b>{title}</b> {text}', x+14, top+9, width-28, 9.2, limit=height-16, leading=12.5)
        return
    p(title, x+14, top+11, width-28, 11, bold=True, limit=20)
    p(text, x+14, top+34, width-28, 10, limit=height-40)


def image(name, x, top, width, height):
    path = CAP / name
    reader = ImageReader(str(path)); iw, ih = reader.getSize()
    factor = min(width/iw, height/ih)
    dw, dh = iw*factor, ih*factor
    C.drawImage(reader, x, H-top-dh, dw, dh, mask='auto')
    return dh


def table(headers, rows, widths, top=137, size=9.4, rowpad=7):
    style = ParagraphStyle('cell', fontName='UI', fontSize=size, leading=size*1.35, textColor=INK)
    head = ParagraphStyle('head', parent=style, fontName='UIB', textColor=colors.white)
    data = [[Paragraph(escape(v), head) for v in headers]]
    data += [[Paragraph(str(v), style) for v in row] for row in rows]
    tab = Table(data, colWidths=widths, hAlign='LEFT')
    tab.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), PLUM), ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('LEFTPADDING', (0,0), (-1,-1), 10), ('RIGHTPADDING', (0,0), (-1,-1), 10),
        ('TOPPADDING', (0,0), (-1,-1), rowpad), ('BOTTOMPADDING', (0,0), (-1,-1), rowpad),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, PAPER]),
        ('LINEBELOW', (0,0), (-1,0), .5, PLUM),
        ('LINEBELOW', (0,1), (-1,-1), .4, BORDER),
    ]))
    _, height = tab.wrap(CW, H)
    if top + height > H-64:
        raise ValueError(f'Tabla excede página {PAGE}: {height}')
    tab.drawOn(C, M, H-top-height)
    return height


# 01 La portada ya explica alcance y estado, sin una página ornamental vacía.
page('Documentación técnica de Moodsitto',
     'Guía visual para desarrollar, revisar y operar el proyecto. Describe la versión implementada, sus contratos y la evidencia disponible; no certifica preparación total para producción.',
     f'Código de referencia: interfaz {REFS["frontend"]} | API {REFS["api"]} | infraestructura {REFS["infra"]}. Capturas con una cuenta sintética.')
node(M, 142, 222, 150, 'Producto', 'Registro emocional con cartas, historial, agenda, perfil, autocuidado y conversación asistida.')
node(M+274, 142, 222, 150, 'APIcore', 'PHP por capas, sesión autenticada, validación y acceso a los dos motores de datos.')
node(M+548, 142, 222, 150, 'Datos y continuidad', 'MariaDB para cuentas y agenda. MongoDB para catálogo e historial. Copias cifradas y recuperación ensayada.')
arrow(M+222, 217, M+274, 217); arrow(M+496, 217, M+548, 217)
p('Cómo leer este documento', M, 320, CW, 14, bold=True)
table(['Producto y experiencia', 'Ingeniería y datos', 'Operación y evidencia'], [
    ['Páginas 2 a 4<br/>Navegación, emociones y perfil.', 'Páginas 5 a 10<br/>Arquitectura, modelo, flujos y API.', 'Páginas 11 a 16<br/>Disponibilidad, recuperación, laboratorio y límites.'],
], [CW/3]*3, top=350, size=10.1, rowpad=12)
note('Estado de entrega', 'Demo académica en https://moodsito.lvltechmx.com con HTTPS de Let’s Encrypt, recuperación por correo y chat Groq. El panel activa o pausa el dominio fijo. Los límites físicos de red y energía siguen documentados. Las páginas 17 a 19 describen la operación actual.', top=459, height=67)
end()

# 02 Mapa de rutas y capacidades observables.
page('Mapa del producto', 'Cinco destinos organizan el espacio de la cuenta con la misma navegación y un chat flotante. Cuidarme requiere sesión; acceso, recuperación y documentos legales son públicos.', 'Fuente: fronted/fronted/js/producto.js, auth.js y las páginas HTML de la rama de interfaz.')
labels = [('Mi inicio', 'dashboard.html'), ('Mis emociones', 'trackingmazz0o.html'), ('Cuidarme', 'bienestar.html'), ('Mi agenda', 'agenda.html'), ('Mi perfil', 'perfil.html')]
gap=12; width=(CW-gap*4)/5
for i,(title,path) in enumerate(labels):
    node(M+i*(width+gap), 145, width, 100, title, path, LILAC if i%2==0 else PAPER)
rect(M, 269, CW, 37, LILAC)
p('Chat persistente  →  conversación de la sesión  +  contexto personal consentido', M+18, 279, CW-36, 10.7, PLUM, True)
table(['Área', 'Tarea principal', 'Persistencia'], [
    ['Emociones', 'Elegir carta, matices, intensidad y nota; filtrar o descargar el historial.', 'MongoDB; selección temporal en memoria.'],
    ['Agenda', 'Ver semana, crear, editar, completar y eliminar recordatorios.', 'MariaDB; clave compuesta por cuenta y UUID.'],
    ['Perfil', 'Consultar y editar campos personales; reducir movimiento; cerrar sesión.', 'APIcore y preferencia local del navegador.'],
    ['Cuidarme y documentos', 'Pausa, reflexión, audio, recursos, privacidad, términos y contacto.', 'Ocho MP3 locales; documentos estáticos.'],
], [135, 375, CW-510], top=326, size=9.6)
end()

# 03 Captura de la tarea real y su contrato de escritura.
page('Mis emociones', 'La selección conserva las cartas originales y su catálogo real. La intensidad describe el registro personal; no se convierte en un diagnóstico ni en una puntuación de bienestar.', 'Fuentes: trackingmazz0o.html; DatosTablero::guardarEmocion; captura propia con datos sintéticos.')
dh=image('emociones-doc.png', M, 140, 520, 346)
p('Vista de registro en escritorio', M, 140+dh+8, 520, 8.5, MUTED)
x=M+545
for top,title,text in [(145,'Elegir', 'Una de seis emociones; catálogo real con nombre, color e icono.'),(255,'Precisar','Uno o varios de seis matices; Continuar abre las seis palabras exteriores.'),(365,'Guardar','Una palabra exterior, intensidad y nota opcional. PUT con UUID y dueño del token.')]:
    node(x,top,225,98,title,text, PAPER)
p('Si falla la red, el borrador de la página se conserva para reintentar.', x, 480, 225, 10, MUTED, limit=44)
end()

# 04 Lectura y edición de cuenta, sin mostrar credenciales ni inventar verificaciones.
page('Mi perfil', 'La cuenta separa datos personales, preferencias y sesión. La edición mantiene correo y nombre de usuario; el formulario actual no ofrece cambio de contraseña ni verificación de correo.', 'Fuentes: perfil.html, js/auth.js y js/producto.js. Toda la información mostrada corresponde a una cuenta de prueba.')
dh=image('perfil-doc.png', M, 140, 520, 300)
p('Lectura de datos personales', M, 140+dh+8, 520, 8.5, MUTED)
x=M+548
node(x,140,222,110,'Edición controlada','PATCH de Name, apellidos, Phone y EmergencyPhone; GET posterior para confirmar.',LILAC)
node(x,268,222,103,'Preferencia local','Reducir animaciones se conserva solo en este navegador; respeta también la preferencia del sistema.',PAPER)
node(x,389,222,103,'Recuperación ante error','El formulario conserva lo escrito. Cancelar devuelve el foco a Editar mis datos.',PAPER)
note('Identidad y sesión', 'El dueño se obtiene del token validado. Cerrar sesión revoca el token y elimina la sesión de la pestaña. No se presenta el contacto provisional como un canal operativo.', top=456, width=520, height=68)
end()

# 05 Diagrama lógico con la frontera del proveedor externo.
page('Arquitectura lógica', 'El navegador utiliza APIcore; las credenciales de los motores y de Groq permanecen en el servidor. El proveedor de IA recibe contexto solo cuando existe aceptación explícita.', 'Fuentes: API_URL en api.js; Application, Routers, Database, DatosTablero, GroqChat y ContextoChat.')
node(M,178,155,126,'Navegador','HTML, CSS y JavaScript.<br/>Sesión de pestaña y borradores en memoria.',PAPER)
node(M+217,178,207,126,'APIcore PHP','Router → middleware → controlador → servicio → modelo o driver.',LILAC)
node(M+489,140,281,91,'MariaDB','Cuentas, hashes de tokens y recordatorios.',PAPER)
node(M+489,252,281,91,'MongoDB','Catálogo emocional e historial por cuenta.',PAPER)
node(M+489,374,281,91,'Groq externo','HTTPS desde el backend, clave privada y mensajes acotados.',ROSE)
arrow(M+155,235,M+217,235,'JSON y Bearer')
arrow(M+424,205,M+489,187,'PDO y proxies')
arrow(M+424,265,M+489,296,'Driver MongoDB')
arrow(M+424,297,M+489,411,'Consentimiento',True)
note('Entorno local y demo pública', 'Localhost:5500 y :8000 conservan el ensayo local. La publicación usa dominio fijo, HTTPS, Nginx exclusivo y PHP-FPM 8.3 en el VPS; las credenciales permanecen fuera de la raíz web. El PHP integrado se reserva al desarrollo local.', top=478, height=54)
end()

# 06 Inventario configurado; los roles se consultan, no se codifican como permanentes.
page('Topología de los cuatro equipos', 'Los roles de escritor y primario pueden cambiar. Esta asignación es la topología configurada y no una lectura nueva de disponibilidad de todos los equipos.', 'Fuentes: estado-ha-produccion.json, ha-proxy.py, dominios-red-energia.json y el cierre de resiliencia del 1 de diciembre.')
hosts=[('Windows fijo',['MariaDB nodo 1','MongoDB miembro','Copia cifrada','Hipervisor de ensayo']),('HP Ubuntu',['MariaDB nodo 2','MaxScale alterno','Custodia de clave','Runners de CI']),('VPS',['MariaDB nodo 3','MongoDB miembro','MaxScale principal','Coordinador de laboratorio']),('Laptop',['MongoDB miembro','Frontend y API local','Copias cifradas','Control de pruebas'])]
hw=(CW-36)/4
for i,(host,items) in enumerate(hosts):
    x=M+i*(hw+12);rect(x,143,hw,239,PAPER,BORDER)
    p(host,x+14,157,hw-28,13,bold=True)
    for j,item in enumerate(items):
        rect(x+12,199+j*40,hw-24,30,LILAC if j==0 else colors.white,radius=6)
        p(item,x+20,207+j*40,hw-40,9.3)
rect(M,405,hw*3+24,44,ROSE);p('HP + Windows fijo + laptop comparten salida de red observada',M+14,419,hw*3-6,10.4,bold=True)
rect(M+3*(hw+12),405,hw,44,LILAC);p('VPS: otra salida',M+3*(hw+12)+14,419,hw-28,10.4,bold=True)
note('Límite físico', 'Replicar no separa una conexión a Internet ni una alimentación compartida. Una tercera ubicación con red y energía independientes sigue siendo una condición para reducir ese fallo común.', top=468, height=62)
end()

# 07 Modelo resumido de la aplicación en uso, separado del esquema académico extendido.
page('Modelo de datos de la aplicación', 'APIcore utiliza su propio esquema de cuentas. Sus claves no deben mezclarse con las del esquema híbrido de Moodsitto. El vínculo de identidad con MongoDB es lógico.', 'Fuentes: 04-esquema-apicore.sql, 05-tablero-apicore.sql y Services/DatosTablero.php.')
node(M,145,235,141,'apicore.users','UserId<br/>Username y Email únicos<br/>Password como hash<br/>Datos personales y UserRole',LILAC)
node(M+297,145,220,141,'apicore.users_tokens','TokenId, UserId<br/>TokenHash único<br/>TokenExpiration<br/>TokenCreatedAt',PAPER)
node(M+577,145,193,141,'tablero_recordatorios','PK (user_id, UUID)<br/>detalle JSON<br/>creado_at<br/>FK a users',PAPER)
arrow(M+235,215,M+297,215,'Relación lógica',True)
C.setStrokeColor(PLUM); C.setLineWidth(1.3)
C.line(M+118,H-145,M+118,H-135);C.line(M+118,H-135,M+673,H-135)
arrow(M+673,135,M+673,145)
p('FK de cuenta',M+570,121,130,8.1,MUTED)
p('La FK real de recordatorios apunta a users.UserId; el diagrama resume el vínculo de la cuenta.',M,303,CW,9.2,MUTED)
node(M,343,365,125,'moodsitto.historial_emociones_apicore','apicore_user_id + registro_id<br/>creado_at y grupo de emociones<br/>core, intensidad, matices y nota',PAPER)
node(M+405,343,365,125,'moodsitto.catalogo_emociones','Código, nombre, color, icono y estado activo<br/>Matices y detalles usados por las cartas',PAPER)
# El vínculo entre motores es lógico; no se dibuja como una FK SQL.
note('Separación de transacciones', 'Una escritura MongoDB no forma una transacción distribuida atómica con MariaDB. El catálogo y el historial se consultan por servicios distintos.', top=487, height=45)
end()

# 08 Dos secuencias concretas.
page('Flujos de acceso y registro emocional', 'Las confirmaciones de la interfaz dependen de una respuesta válida. Las peticiones no aceptan que el navegador elija al dueño de los datos.', 'Fuentes: AuthController, Core/Security, TokenService, TableroController y los clientes JavaScript.')
seq=[('Acceso','Identificador y contraseña','Verificar usuario y hash','JWT y hash persistido','Sesión en pestaña'),('Emoción','Carta, matices y nota','Validar token y esquema','PUT UUID con mayoría','Historial confirmado')]
for row,(title,*steps) in enumerate(seq):
    top=160+row*177;p(title,M,top-24,CW,13,bold=True)
    width=(CW-54)/4
    for i,step in enumerate(steps):
        textos = [
            ['POST /auth/login: Username y Password.', 'Estado activo, límite de intentos y verificación de hash.', 'HS256 y TokenHash en MariaDB con expiración.', 'sessionStorage y Bearer en peticiones privadas.'],
            ['Catálogo real: core, subs, fine, intensity y note.', 'AuthMiddleware y TableroSchema; dueño desde sub.', '$setOnInsert por cuenta y registro_id; mayoría MongoDB.', 'GET /tablero/emociones y confirmación tras respuesta válida.']
        ]
        node(M+i*(width+18),top,width,108,step,textos[row][i],PAPER if i in [0,3] else LILAC)
        if i<3:arrow(M+i*(width+18)+width,top+54,M+(i+1)*(width+18),top+54)
note('Detalles implementados', 'Contraseña: PBKDF2 SHA256 con sal y 100.000 iteraciones. JWT: HS256. Los hashes de token se guardan en users_tokens. No se afirma una auditoría criptográfica ni se presenta este parámetro como recomendación actual de endurecimiento.', top=480, height=50)
end()

# 09 Flujo de IA y su mínimo de información.
page('Chat con contexto personal consentido', 'Conserva mensajes y borrador al navegar. Puede utilizar emociones, agenda y forma de trato elegida en el perfil. El contexto personal es desactivable; no deduce el sexo por el nombre.', 'Fuentes: espacio.html, chat-widget.js, chat.js, ChatController, ContextoChat y GroqChat. Consentimiento moodsitto-groq-musica-v4.')
node(M,143,181,111,'Aceptar y escribir','El chat explica qué se comparte antes del primer mensaje.',PAPER)
node(M+231,143,233,111,'Validar y consultar','Token → cuenta propia.<br/>Lee las fuentes disponibles, sin aceptar otro UserId del cliente.',LILAC)
node(M+514,143,256,111,'Consultar Groq','Clave en backend.<br/>Prompt fijo + contexto citado + conversación alternada.',ROSE)
arrow(M+181,199,M+231,199);arrow(M+464,199,M+514,199)
table(['Contenido', 'Límite o comportamiento', 'Se excluye'],[
    ['Conversación','Hasta 101 mensajes y 60.000 caracteres; se conserva al navegar entre secciones.','Almacenamiento permanente o recuperación tras recargar.'],
    ['Emociones','Hasta 20 registros, notas acotadas y límite de tamaño del contexto.','Datos de otra cuenta y acceso ilimitado al historial.'],
    ['Agenda','Hasta 50 recordatorios vigentes y sus reglas de repetición.','Perfil, contactos, contraseñas e identificadores internos.'],
    ['Forma de trato','Enum opcional del registro o Mi perfil: femenino, masculino, neutro o sin especificar.','Inferencias sobre sexo, identidad o capacidades.'],
    ['Proveedor','12 solicitudes por minuto y cuenta por host; HTTPS y tiempo acotado.','Claves en el navegador y cuerpos privados de error.'],
],[125,365,CW-490],top=280,size=9.5,rowpad=7)
note('Evidencia funcional y límites', 'Con datos ficticios, Groq reconoció una actividad y una nota emocional, y conservó el hilo en el segundo turno. No ofrece diagnóstico, terapia ni atención de emergencia; no se garantiza la interpretación de cada respuesta.', top=481,height=49)
end()

# 10 Contratos comprobables, sin listar rutas que no existen.
page('Contratos principales de la API', 'Las rutas privadas validan autenticación antes de consultar los datos. Los cuerpos usan JSON; las claves UUID permiten identificar escrituras repetidas.', 'Fuentes: Routers/AuthRouter, UserRouter, TableroRouter y ChatRouter; los nombres se resumen cuando comparten contrato.')
table(['Método y ruta','Acceso','Uso y persistencia'],[
    ['POST /auth/login','Público','Credenciales → JWT; consulta users y guarda hash en users_tokens.'],
    ['POST /auth/logout','Sesión','Revoca la sesión del token presentado.'],
    ['POST /users','Público','Registro de cuenta con validación y hash de contraseña.'],
    ['GET y PATCH /users/{id}','Cuenta autorizada','Consulta o actualiza campos permitidos; aislamiento por cuenta.'],
    ['GET /tablero/catalogo-emociones','Sesión','Lee cartas activas de MongoDB.'],
    ['GET /tablero/emociones','Sesión','Lee historial de la cuenta; la consulta devuelve hasta 100 entradas.'],
    ['PUT /tablero/emociones/{uuid}','Sesión','Valida el grupo y confirma escritura con mayoría MongoDB.'],
    ['GET /tablero/recordatorios','Sesión','Lista recordatorios de la cuenta en MariaDB.'],
    ['PUT y DELETE /tablero/recordatorios/{uuid}','Sesión','Guarda o elimina por clave compuesta de cuenta y UUID.'],
    ['GET /chat/status y POST /chat','Sesión','Disponibilidad y respuesta opcional Groq, con consentimiento v4 y ambiente musical validado.'],
],[265,95,CW-360],top=137,size=9.2,rowpad=6)
rect(M,437,CW,62,PAPER)
p('Ejemplo sintético para guardar una emoción',M+13,447,CW-26,9.7,bold=True)
p(escape('{"group":[{"core":"Alegría","intensity":6,"subs":["Entusiasmo"],"fine":[],"note":"Nota de prueba"}]}'),M+13,468,CW-26,9.1,PLUM,limit=25)
p('Errores relevantes: 400 validación · 401 sesión · 403 permiso · 429 frecuencia · 503 dependencia no disponible.',M,514,CW,9.2,MUTED)
end()

# 11 Disponibilidad no equivale a independencia física ni a RPO cero.
page('Disponibilidad de MariaDB y MongoDB', 'Los clientes SQL cambian de proxy al abrir una conexión nueva. MongoDB utiliza un conjunto de réplicas de tres miembros. Los roles se descubren durante la operación.', 'Fuentes: PdoFailover.php, database.py, ha-proxy.py y las evidencias de conmutación de docs/pruebas.')
half=(CW-30)/2
node(M,146,half,71,'MariaDB y dos proxies','Dos proxies; tres nodos y un escritor',LILAC)
for i,title in enumerate(['Windows','HP','VPS']):
    x=M+i*(half/3+1);node(x,272,half/3-8,85,title,'Nodo con GTID',PAPER)
    arrow(M+half/2,218,x+(half/3-8)/2,272)
x=M+half+30
node(x,146,half,71,'MongoDB replica set','Tres miembros; un primario',LILAC)
for i,title in enumerate(['VPS','Windows','Laptop']):
    xx=x+i*(half/3+1);node(xx,272,half/3-8,85,title,'Miembro de datos',PAPER)
    arrow(x+half/2,218,xx+(half/3-8)/2,272)
note('SQL', 'GTID, monitores cooperativos por mayoría y reingreso automático. La replicación es asíncrona: no garantiza RPO cero ni fencing físico para cualquier partición.',x=M,top=389,width=half,height=113)
note('MongoDB', 'Escritura de emociones con mayoría y tiempo acotado. La continuidad depende del quorum y de conectividad real; tres miembros no son tres ubicaciones independientes.',x=x,top=389,width=half,height=113)
end()

# 12 Evidencia histórica exacta extraída de JSON, con sus condiciones de ensayo.
page('Copias y recuperación completa', 'La copia integral se cifra con AES 256 GCM. El ensayo de sistema operativo nuevo reconstruyó servicios sin consultar los originales; las mediciones no son objetivos garantizados de recuperación.', 'Fuente: docs/pruebas/recuperacion-so-gpl.json, backup-completo-gpl.json y continuidad-produccion.json.')
items=[('Capturar','SQL, cuentas, permisos; MongoDB, oplog, índices; configuración de proxy.'),('Cifrar y custodiar','Paquete y clave separados; copia adicional en otro equipo.'),('Restaurar aislado','Ubuntu nuevo, red sin gateway y originales inaccesibles.'),('Comprobar','Hashes, autenticación, nuevas elecciones, escritura y reintegración.')]
nw=(CW-45)/4
for i,(title,desc) in enumerate(items):
    node(M+i*(nw+15),145,nw,157,title,desc,PAPER if i%2==0 else LILAC)
    if i<3:arrow(M+i*(nw+15)+nw,224,M+(i+1)*(nw+15),224)
table(['Medición observada','Resultado','Qué incluye'],[
    ['Recuperación dentro de Ubuntu',f'{DR["Recovery"]["Seconds"]:.3f} s','Tres SQL, tres MongoDB y dos proxies GPL; datos y autenticación.'],
    ['Recorrido total desde caché',f'{DR["TotalSeconds"]:.3f} s','Arranque y procedimiento con artefactos almacenados. No incluye descarga inicial.'],
    ['Nueva elección y escritura','10.780 s','Caída interna de un grupo recuperado; reintegración verificada.'],
],[245,105,CW-350],top=328,size=9.7)
note('Límites del ensayo', 'Los contenedores recuperados estaban en una VM temporal, no en tres máquinas físicas nuevas. Las capturas por motor no son un snapshot atómico SQL/MongoDB. La VM y sus recursos propios se eliminaron al terminar.',top=473,height=57)
end()

# 13 Ampliación académica, explícitamente fuera de la aplicación operativa.
page('Laboratorio de tecnologías distribuidas', 'El laboratorio usa datos sintéticos y recursos separados. Sus fragmentos no son réplicas operativas ni una dependencia de las consultas de la web.', 'Fuente: MATRIZ_TECNOLOGIAS_DISTRIBUIDAS.md y evidencias E1 a E6 del laboratorio distribuido.')
node(M,145,205,109,'Fragmento laptop','Filas o columnas sintéticas en una instancia de laboratorio.',PAPER)
node(M+286,145,205,109,'Coordinador aislado','Spider y FederatedX.<br/>Consulta y reconstrucción.',LILAC)
node(M+565,145,205,109,'Fragmento VPS','Datos sintéticos distintos; transporte por túnel controlado.',PAPER)
arrow(M+286,196,M+205,196);arrow(M+491,196,M+565,196)
table(['Tecnología','Demostración registrada','Límite'],[
    ['Spider y FederatedX','CRUD, datos físicamente remotos y consultas reconstruidas.','No instalados por esta ampliación en el motor operativo.'],
    ['Fragmentación horizontal y vertical','UNION ALL y JOIN con fragmentos de laptop y VPS.','Los fragmentos del laboratorio no tienen réplica propia.'],
    ['Particiones RANGE y HASH','Distribución local y consulta explícita de partición.','Partición local no equivale a reparto entre servidores.'],
    ['XA y recuperación','PREPARE, RECOVER, COMMIT, ROLLBACK y reinicio preparado.','No existe un gestor 2PC durable para SQL y MongoDB.'],
    ['CONNECT y datos heterogéneos','Pruebas de transporte y lectura heterogénea registradas.','La cobertura es la documentada en cada evidencia.'],
],[180,325,CW-505],top=279,size=9.4,rowpad=7)
end()

# 14 Controles observables y brechas explícitas para operación pública.
page('Seguridad privacidad y condiciones pendientes', 'Los controles descritos están implementados o documentados en su alcance. Esta entrega no constituye una auditoría de seguridad, una revisión clínica ni una certificación legal.', 'Fuentes: privacidad.html, apicore/ai/README.md, Core/Security.php y CIERRE_RESILIENCIA_2026-12-01.md.')
table(['Área','Implementado','Pendiente o límite'],[
    ['Identidad','Token validado, separación por cuenta y hash de contraseña.','Revisar endurecimiento y operar con un runtime PHP mantenido.'],
    ['Secretos','Configuración privada; clave Groq fuera del frontend y de Git.','Rotar claves expuestas y mantener custodia administrativa.'],
    ['Datos de emociones','Mayoría MongoDB; visualización con textContent; consentimiento de contexto.','Definir retención y procedimientos de eliminación, incluidas copias.'],
    ['Legal y contacto','Privacidad, términos y contacto visibles en el footer.','Equipo y correo .example son provisionales y no operativos.'],
    ['Acceso y alojamiento','HTTPS con dominio fijo, mostrar contraseña y recuperación por correo comprobada.','Dominio moodsito.lvltechmx.com; sin garantía de disponibilidad de toda la aplicación.'],
    ['Disponibilidad','Tres miembros por motor, dos proxies y recuperación ensayada.','Separar red y energía; no garantiza RPO cero ni disponibilidad de toda la web.'],
    ['Licencia y mantenimiento','MaxScale 23.08.13 fijado por digest; GPL tras fecha de cambio.','Revisar parches disponibles y planificar antes del fin de soporte de la rama.'],
],[135,320,CW-455],top=137,size=9.5,rowpad=8)
note('La interfaz debe expresar estas condiciones', 'No se anuncian correos de ejemplo como soporte real, no se inventan respuestas cuando Groq falla y no se presenta una lista vacía cuando una fuente de datos no está disponible.',top=481,height=49)
end()

# 15 Operación concreta y validación separada por alcance.
page('Operación local y validación', 'Los comandos se ejecutan desde la raíz del componente indicado y requieren la configuración privada correspondiente. Las pruebas no usan registros personales.', 'Fuentes: VERIFICACION_INTERFAZ.md, tests/run.php, produccion/README.md y workflow infra-ha.yml.')
table(['Componente','Comando o acción','Comprobación'],[
    ['Frontend','php -S localhost:5500 -t fronted/fronted fronted/router-local.php','Servidor de desarrollo; conserva rutas y recursos locales.'],
    ['API PHP','php apicore/api/v1/php/tests/run.php','Última suite verificada: 99 pruebas y 957 aserciones.'],
    ['Infraestructura','python -m unittest discover -s tests -p test_*.py','Suite documentada: 22 regresiones; no es una nueva prueba de caída.'],
    ['Panel','presentacion/interfaz-pruebas.ps1 -SelfTest','40 pruebas registradas y despacho validado.'],
    ['Estado operativo','produccion/estado-ha.ps1 -ReportPath informe.json','Consulta roles, rutas y estado; no reinicia servidores.'],
    ['Recuperación aislada','produccion/vm-dr.ps1 -ReportPath informe.json','Ensayo deliberado con recursos propios; revisar requisitos antes de ejecutarlo.'],
],[135,380,CW-515],top=137,size=9.4,rowpad=8)
note('Comprobaciones de esta interfaz', '360 y 1440 px; catálogo real; registro emocional e historial; PATCH del perfil y recarga; conservación del borrador ante 503; foco al cancelar; movimiento reducido. El audio y el chat tienen evidencia funcional separada.',top=467,height=62)
end()

# 16 Rastreabilidad con vínculos legibles, sin archivos privados.
page('Fuentes y trazabilidad', 'Los enlaces apuntan al repositorio y a evidencia pública del proyecto. Los paquetes cifrados, las claves y las configuraciones privadas no se adjuntan a este documento.', 'Actualización del 2 de diciembre de 2026 en America/Tijuana. Las evidencias JSON conservan sus marcas UTC originales.')
links=[
    ('Interfaz y validación', 'https://github.com/CitlaliRosales777/Baits/pull/5', 'Cambios de navegación, agenda, emociones, perfil, chat, audio y páginas legales.'),
    ('API y contexto del chat', 'https://github.com/CitlaliRosales777/Baits/pull/4', 'Contratos de autenticación, conmutación SQL, Groq y contexto de cuenta.'),
    ('Infraestructura y recuperación', 'https://github.com/CitlaliRosales777/Baits/pull/3', 'MariaDB, MongoDB, proxies GPL, custodia y ensayos registrados.'),
    ('Matriz de tecnologías distribuidas', 'https://github.com/CitlaliRosales777/Baits/blob/codex/motores-distribuidos/docs/pruebas/MATRIZ_TECNOLOGIAS_DISTRIBUIDAS.md', 'Separación entre operación, laboratorio y pruebas históricas.'),
    ('Licencia MaxScale 23.08', 'https://github.com/mariadb-corporation/MaxScale/blob/23.08/licenses/LICENSE2308.TXT', 'Fecha de cambio a GPL v2 o posterior: 21 de septiembre de 2026.'),
    ('Tratamiento de datos Groq', 'https://console.groq.com/docs/your-data', 'Condiciones del proveedor; no se promete confidencialidad absoluta.'),
]
for i,(title,url,desc) in enumerate(links):
    top=139+i*57
    p(title,M,top,290,11,PLUM,True)
    C.linkURL(url,(M,H-top-18,M+285,H-top+1),relative=0,thickness=0)
    p(desc,M+307,top,CW-307,10.1,limit=42)
    C.setStrokeColor(BORDER);C.line(M,H-top-45,W-M,H-top-45)
note('Versiones de referencia', f'Frontend {REFS["frontend"]} · API {REFS["api"]} · infraestructura {REFS["infra"]}. Las capturas son propias y contienen únicamente datos sintéticos. Los roles de los servidores deben consultarse de nuevo antes de operar.',top=491,height=43)
end()

# 17 Captura técnica real con todos los controles de publicación.
page('Panel de pruebas: Publicación', 'El panel Windows tiene cinco secciones: Pruebas, Inicio local, Publicación, Recuperación y Datos de prueba. Las 40 pruebas anteriores permanecen disponibles.', 'Fuentes: publicacion-vista.ps1, publicacion-panel.ps1 y control-publicacion.py. Captura real del VPS; sin secretos.')
dh=image('panel-publicacion.png', M, 137, 525, 351)
p('Estado, hora local, nodo y enlace confirmados por SSH.', M, 137+dh+7, 525, 8.4, MUTED)
x=M+548
node(x,141,222,98,'Acceso público','Activar o pausar publicación. Dominio fijo, abrir web y copiar enlace vigente.',LILAC)
node(x,251,222,103,'Servicios propios','Reiniciar API, web o correo sin afectar Nginx general, bases ni runners HP.',PAPER)
node(x,366,222,108,'Estado verificable','Disponible exige respuesta de /api/health. Un error SSH limpia la URL anterior.',PAPER)
end()

# 18 Secuencia de operación y alcance de cada control.
page('Operación del dominio y del correo', 'https://moodsito.lvltechmx.com usa HTTPS directo al VPS. El dominio fijo responde con el túnel temporal deshabilitado; activar no cambia la dirección.', 'Fuentes: demo-vps/control-publicacion.py, sincronizar-url.py y presentacion/PUBLICACION.md.')
for x,title,text in [(M,'1. Consultar','SSH al VPS; hora y estados actuales.'),(M+265,'2. Activar','Abre el sitio e inicia API y web propios.'),(M+530,'3. Sincronizar','CORS y nuevos enlaces de correo.')]:
    node(x,142,240,94,title,text,LILAC)
arrow(M+240,187,M+265,187)
arrow(M+505,187,M+530,187)
table(['Control','Alcance y resultado'],[
    ['Pausar publicación','Marca solo el virtual host propio y cierra cualquier túnel alternativo. Conserva API, correo, motores y runners.'],
    ['Reiniciar API / web','Solo PHP-FPM o Nginx exclusivos de Moodsitto. No reinicia el túnel ni los otros sitios.'],
    ['Reiniciar correo','Reinicia el trabajador SMTP; no equivale a confirmar entrega en la bandeja.'],
    ['Enlace cambiado','Solicitar otra recuperación desde la URL vigente; un correo antiguo puede apuntar al hostname anterior.'],
],[180,CW-180],top=261,size=10,rowpad=9)
note('Comprobación de los controles', 'Once pruebas Python cubren control, sincronización y despliegue. La prueba gráfica simula pausa y fallo SSH; lectura y activación se comprobaron en el VPS real. La web respondió 200 con el túnel detenido. No se pausó el dominio durante la revisión.',top=469,height=62)
end()

# 19 Vista actual del inicio y el contrato de las cartas.
page('Interfaz actual y recuperación de acceso', 'Inicio reúne Registrar emoción, Un momento para cuidarme y Abrir mi agenda. El resumen del día incorpora una ilustración ligera con texto HTML superpuesto.', 'Fuentes: dashboard.html, trackingmazz0o.html, chat-widget.js, rueda-emociones.json y pruebas de recuperación pública.')
dh=image('inicio-doc.png', M, 140, 475, 329)
p('Captura propia con cuenta sintética ya eliminada.', M, 140+dh+8, 475, 8.4, MUTED)
x=M+498
node(x,142,272,99,'Cartas 6 / 6 / 6','Una emoción, varios matices y una palabra exterior. Volver conserva la nota; reintentar no duplica el UUID.',LILAC)
node(x,254,272,101,'Chat y footer','Hablemos muestra el logo oficial. El pie incluye © Moodsito 2026 y enlaces legales.',PAPER)
node(x,368,272,114,'Recuperación por correo','VPS y SMTP autenticado de Google. Token de un solo uso; contraseña anterior y sesiones previas rechazadas tras cambiarla.',PAPER)
note('Secretos y evidencia', 'El documento y el panel no incluyen claves Groq, contraseñas SMTP, tokens de recuperación ni credenciales de bases. La prueba de correo real y el ensayo del panel son evidencias separadas.',top=493,height=43)
end()

# 20 El motor conserva su contexto mientras la vista interna cambia de página.
page('Chat y minirreproductor persistentes', 'Cuidarme permanece privado y organizado por pestañas. El chat y el minirreproductor acompañan la navegación sin perder conversación, borrador ni reproducción.', 'Fuentes: espacio.html, espacio.js, audio-global.js, chat-widget.js, audio/creditos.json y chat-audio-validacion.json.')
dh=image('cuidarme-reproductor.png', M, 139, 525, 330)
p('Vista autenticada con chat único y minirreproductor flotante recuperable.',M,139+dh+8,525,8.4,MUTED)
x=M+548
node(x,142,222,102,'Chat que permanece','Mensajes, borrador, apertura y respuesta pendiente sobreviven a los cambios de sección.',LILAC)
node(x,257,222,103,'Ocho pistas de diez minutos','Mezcla de hasta tres MP3, uniones cruzadas y salida suave. Ganancias individuales, volumen maestro y rangos HTTP 206.',PAPER)
node(x,374,222,108,'Ocultar solo en móvil','Desde Ajustes del mini: Ocultar en móvil. Recuperar en Cuidarme → Sonidos. Ocultarlo conserva la reproducción.',PAPER)
note('Comprobación real', 'Chromium: señal posterior a ganancia y silencio a volumen cero. WebKit: reproducción nativa y mezcla. 360 y 1440 px; pruebas directas de carga, pausa y navegación. La salida física del teléfono queda por confirmar.',top=493,height=43)
end()

# 21 Nuevas herramientas: datos propios, ajustes voluntarios y recorridos originales.
page('Cuatro herramientas para mi bienestar', 'Mezclas y favoritos en la cuenta, respiración ajustable, semana emocional completa y recorridos para concentrarse o descansar. Ninguna herramienta escribe una emoción automáticamente.', 'Fuentes: Bienestar.php, mezclador.js, bienestar.js, resumen-semanal.js, recorridos.js y cuatro-mejoras-validacion.json.')
left=image('semana-emocional.png',M,139,365,205)
right=image('recorrido-bienestar.png',M+405,139,365,205)
p('Resumen de una cuenta sintética: 105 registros, siete días locales.',M,139+left+7,365,8,MUTED)
p('Recorridos originales con pausa, avance voluntario y finalización.',M+405,139+right+7,365,8,MUTED)
table(['Herramienta','Comportamiento y datos'],[
    ['Mezcla y favoritos','De una a tres pistas; niveles independientes, mayoría de MongoDB y clave cuenta:UUID.'],
    ['Respiración','Libre o guiada; inhalar/exhalar de 2 a 8 segundos, sin retener; guía y señal opcionales.'],
    ['Semana emocional','Consulta las dos semanas completas en America/Tijuana, sin el límite de 100 del diario.'],
    ['Recorridos','Concentrarme: 5 min. Descansar: 4 min. Avance temporal en memoria, sin evaluación clínica.'],
],[135,CW-135],top=375,size=9,rowpad=7)
end()

# 22 Selección editorial y contratos musicales sin búsqueda libre.
page('Música alineada con Moodsitto', 'Las canciones se muestran en el chat. Un clic abre un video aprobado; la IA sugiere un ambiente pertinente sin tutoriales ni confirmaciones repetidas.', 'Fuentes: YoutubeCatalog.php, YoutubeController.php, GroqChat.php y docs/YOUTUBE.md. Metadatos de inserción comprobados.')
node(M,142,230,104,'Conversación consentida','Groq devuelve reply y ambiente validado. No se ejecutan URLs ni búsquedas libres del modelo.',LILAC)
node(M+269,142,230,104,'Catálogo editorial','Piano e instrumental: Yiruma, Einaudi, Purrple Cat y Lofi Girl; seis IDs concretos.',PAPER)
node(M+538,142,232,104,'Elegir y escuchar','Tarjetas reales o modo automático opcional. Reproductor oficial siempre visible.',ROSE)
arrow(M+230,194,M+269,194);arrow(M+499,194,M+538,194)
table(['Contrato / control','Comportamiento'],[
 ['GET /youtube/status','Sesión; restrictedCatalog e items aprobados. Consulta interna, sin búsquedas externas.'],
 ['POST /youtube/search','Coincidencias del catálogo; 240 bytes y seis consultas/minuto/cuenta. Artistas ajenos se rechazan.'],
 ['IDs y enlaces','El cliente comprueba IDs; un enlace ajeno no sustituye la canción actual.'],
 ['Salida de IA','Ambiente cerrado y texto breve; no repetir preguntas o tutoriales para una petición ya realizada.'],
],[170,CW-170],top=271,size=9.2,rowpad=7)
note('Privacidad y disponibilidad', 'YouTube recibe datos técnicos al reproducir; no se consulta el diario como búsqueda. Cada alta exige revisión editorial y prueba. La selección no garantiza disponibilidad futura ni efectos clínicos; la clave de mantenimiento permanece privada.',top=474,height=60)
end()

# 23 Evidencia visual de reproducción simultánea, sin cubrir el video.
page('Video visible sobre la conversación', 'Abrir, minimizar o escribir en el chat no pausa la música. El mismo iframe se conserva y el campo de escritura queda debajo del video, sin ocultarlo.', 'Fuentes: js/youtube.js, css/youtube.css y video-sobre-chat-validacion.json. Captura con cuenta sintética.')
dh=image('video-chat-doc.png',M,139,250,346)
p('Video aprobado y respuesta de IA reales en HTTPS.',M,139+dh+8,250,8,MUTED)
x=M+279
node(x,142,491,96,'Un solo reproductor','El iframe no se vuelve a crear al abrir o minimizar. Se mantienen el ID seleccionado y la reproducción.',LILAC)
node(x,251,491,99,'Escritura y ventanas bajas','La distribución consulta visualViewport. En poco espacio simplifica la cabecera y permite Cerrar música desde el chat.',PAPER)
node(x,364,491,112,'Qué sí pausa','Cerrar el video, iniciar audio ambiental o dejar de ver el video. El navegador puede exigir un gesto; un error no se presenta como escucha exitosa.',PAPER)
note('Validación y límites', 'Chromium: video y respuesta Groq simultáneos a 360/1440 y alturas 700/520; artista e ID ajenos rechazados. iPhone físico y revisión completa con lector de pantalla pendientes.',top=493,height=43)
end()

assert PAGE == 23
C.save()
print(json.dumps({'pdf': str(OUT), 'paginas': PAGE, 'formato': 'A4 horizontal', 'referencias': REFS}, ensure_ascii=False))
