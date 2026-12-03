---
name: Moodsitto
description: Registro emocional y autocuidado con la identidad original de papel, ciruela y rosa.
colors:
  ciruela: "#514660"
  ciruela-fuerte: "#30283d"
  papel: "#f7f5f2"
  superficie: "#fffefa"
  texto: "#302d35"
  texto-secundario: "#6b626d"
  borde: "#e2dce1"
  enfoque: "#735587"
  rosa: "#c9ada7"
  error: "#8a2e4e"
  seleccion-navegacion: "#ede5ef"
typography:
  display:
    fontFamily: '"Cute Cat", "Trebuchet MS", sans-serif'
    fontSize: "clamp(3rem, 7vw, 5rem)"
    fontWeight: 400
    lineHeight: 1.03
  headline:
    fontFamily: '"Segoe UI", system-ui, sans-serif'
    fontSize: "2rem"
    fontWeight: 650
    lineHeight: 1.2
    letterSpacing: "-.025em"
  title:
    fontFamily: '"Segoe UI", system-ui, sans-serif'
    fontSize: "1.15rem"
    fontWeight: 600
  body:
    fontFamily: '"Segoe UI", system-ui, sans-serif'
    fontSize: "1rem"
    fontWeight: 400
    lineHeight: 1.6
  label:
    fontFamily: '"Segoe UI", system-ui, sans-serif'
    fontSize: ".9rem"
    fontWeight: 600
rounded:
  campo: ".5rem"
  control: ".65rem"
  panel: ".875rem"
  dialogo: "1rem"
spacing:
  compacto: ".75rem"
  base: "1rem"
  panel: "1.25rem"
  grupo: "1.5rem"
  seccion: "2.5rem"
components:
  button-primary:
    backgroundColor: "{colors.ciruela}"
    textColor: "{colors.superficie}"
    rounded: "{rounded.control}"
    padding: "11px 24px"
  button-primary-hover:
    backgroundColor: "{colors.ciruela-fuerte}"
    textColor: "{colors.superficie}"
  button-secondary:
    backgroundColor: "transparent"
    textColor: "{colors.ciruela}"
    rounded: "{rounded.control}"
    padding: "11px 24px"
  input:
    backgroundColor: "{colors.superficie}"
    textColor: "{colors.texto}"
    rounded: "{rounded.campo}"
    padding: ".65rem .75rem"
  navigation-link:
    textColor: "{colors.texto-secundario}"
    rounded: ".6rem"
    padding: ".35rem .1rem"
  chip:
    backgroundColor: "{colors.superficie}"
    textColor: "{colors.ciruela}"
    rounded: "8px"
    padding: "6px 11px"
  panel:
    backgroundColor: "{colors.superficie}"
    textColor: "{colors.texto}"
    rounded: "{rounded.panel}"
    padding: "1.25rem"
---

# Design System: Moodsitto

## Overview

**Creative North Star: "Papel, ciruela y cartas"**

La identidad amplía el sitio existente: conserva logotipo, fotografía y cartas del catálogo real. El papel cálido y la ciruela dan continuidad a la marca; la interfaz de tareas utiliza una tipografía de lectura y controles reconocibles. Los titulares expresivos públicos conservan Cute Cat.

**Key Characteristics:**
- Identidad original conservada en logo, fotografía y cartas.
- Superficies claras, bordes discretos y jerarquía legible.
- Navegación persistente y estados que expresan resultados reales.

## Colors

La paleta mantiene el contraste entre papel claro y ciruela. Los valores normativos están en el frontmatter y proceden de las hojas de estilo servidas.

### Primary
- **Ciruela:** acciones principales, enlaces y controles.
- **Ciruela fuerte:** titulares de tareas y acciones al pasar el puntero.
- **Enfoque:** contorno visible de teclado y selección de matices.

### Secondary
- **Rosa:** respuesta al pasar el puntero por acciones secundarias.

### Neutral
- **Papel:** fondo general de la aplicación.
- **Superficie:** paneles, campos y navegación.
- **Texto / Texto secundario:** contenido principal y explicaciones.
- **Borde:** separación entre grupos y límites de campos.

Los colores de las emociones pertenecen al catálogo y a sus cartas; esta documentación no sustituye sus asociaciones por una escala decorativa.

## Typography

Cute Cat se carga desde el recurso local existente y conserva la voz pública de la marca y los nombres de las cartas. Segoe UI con alternativa de sistema se utiliza para lectura, formularios y tareas.

El titular principal de tareas usa `headline`; los encabezados de panel usan `title`; los documentos públicos emplean cuerpo con interlineado de 1.75. Las cifras de fechas, contadores y tiempos usan numerales tabulares cuando el componente lo declara.

**The Lectura Rule.** La familia de marca permanece en sus superficies expresivas; los controles y datos mantienen la familia de interfaz.

## Layout

La composición parte de una columna y amplía los grupos al disponer de espacio. Los puntos observados son 40 rem y 64 rem; la agenda incorpora su columna lateral desde 75 rem. Desde 64 rem, la aplicación dispone de navegación lateral de 15.5 rem; por debajo mantiene cinco destinos inferiores y espacio reservado con área segura.

Los paneles usan separación de grupo y densidad moderada. El inicio organiza el resumen de agenda y emociones recientes en dos columnas de distinta anchura en escritorio. Los documentos legales tienen medida máxima de 48 rem y margen lateral adaptable; los párrafos de apoyo se limitan habitualmente a 60–65 caracteres tipográficos.

## Elevation & Depth

Las superficies de tareas están delimitadas por borde, sin sombra en reposo. La respuesta de los botones al puntero incorpora una sombra suave; los diálogos se elevan sobre un fondo oscurecido. Las sombras y movimientos exactos se registran en el sidecar.

La preferencia del sistema y el ajuste de movimiento reducido desactivan animaciones y transiciones. La entrada del encabezado del inicio es breve; el contenido ya está presente antes de animar.

## Shapes

Los paneles tienen esquinas suavizadas, los campos una curva más contenida y los botones una curva intermedia. Los avatares son circulares. Las cartas conservan su identidad y color del catálogo. Las formas no representan un resultado clínico.

## Components

### Buttons

El botón principal usa ciruela sobre superficie clara; el secundario es transparente con borde y texto ciruela. El foco es visible y separado del contorno. Los controles comunes tienen altura mínima de 44 px. Las acciones pendientes muestran indisponibilidad sin ocultar el estado del proceso.

### Inputs / Fields

Campos claros con borde discreto y etiquetas visibles. El grupo de contraseña dispone de Mostrar/Ocultar dentro del mismo límite. Su foco se dibuja sobre el grupo para conservar una referencia continua. Los errores usan texto y estado accesible, además del color.

### Navigation

Cinco destinos en la aplicación, laterales en escritorio e inferiores en móvil. La selección combina fondo tonal y `aria-current`. La etiqueta corta de emociones conserva el nombre accesible completo. Los documentos públicos comparten enlaces de inicio, autocuidado y acceso, además del footer legal.

### Cards / Containers

Los paneles agrupan tareas con borde y superficie clara. Las cartas emocionales conservan nombre, matices y color reales. Los matices son botones con estado presionado; elegirlos no genera una interpretación automática del estado de la persona.

### Dialogs and states

Los diálogos permiten Escape y devuelven el foco al control de origen. Carga, error, vacío y guardado se diferencian mediante texto. La confirmación aparece después de responder el servidor y los errores recuperables conservan los valores escritos.

### Optional conversation

La conversación asistida exige consentimiento explícito para mensajes y contexto personal. Su indisponibilidad no bloquea pausa, reflexión o recursos. Los mensajes de la conversación permanecen solo en memoria de la página y las respuestas se representan como texto. Las condiciones del proveedor y el contexto compartido se explican en privacidad.

### Agenda and day planning

Inicio ofrece el resumen de hoy y abre la ruta independiente `agenda.html`. La agenda organiza semana, resumen de pendientes y detalle del día; desde 75 rem añade una columna lateral de próximas actividades y acceso a una pausa. Los contadores por fecha quedan bajo el número de día. Los filtros cambian la vista, no los datos guardados. En móvil las acciones de cada recordatorio pasan debajo del nombre.

El conjunto conserva superficies claras, bordes discretos y radios de panel. La semana emplea selección ciruela y un indicador de progreso fino. Las filas distinguen hora, tipo, nombre y acciones mediante orden y tamaño, además del color.

### Conversation widget

La burbuja Hablemos permanece en la esquina inferior derecha sobre la navegación móvil. Su acción abre un panel de hasta 26 rem, con cabecera, historial desplazable y compositor. La cabecera ofrece nueva conversación y minimizar mediante iconos SVG con nombres accesibles. Escape minimiza y devuelve el foco. El panel no bloquea la interacción con el resto de la página.

La aceptación inicial explica que Groq procesará mensajes y contexto personal; se oculta después de aceptarla. El desplegable de contexto y privacidad conserva el límite del asistente y la opción de incluir emociones recientes y agenda. El contexto procede de la cuenta autenticada, está acotado y puede desactivarse; no se presenta como evaluación clínica. El historial de conversación permanece solo en memoria de esta página.

### Optional ambient audio

El reproductor de Cuidarme agrupa ambiente, volumen, duración y una única acción Reproducir/Detener. Tiene una columna en móvil y dos columnas de contenido desde 64 rem. Audio original sintetizado en el navegador, sin reproducción automática; cambiar ajustes o salir detiene el sonido. Las etiquetas y el estado escrito permanecen visibles.

La decoración actual usa el original raster transparente `img/fondo-dibujado.png`, generado para esta entrega y solicitado expresamente por el usuario. Flores, nubes, estrellas, corazones, libro y ramita se recortan mediante sprites CSS y se distribuyen en ocho posiciones distintas de ambos ejes; no forman columnas ornamentales. El recurso se representa con escala de fondo 768 × 512 px. Sus opacidades son 0.25 en escritorio y 0.20 en móvil; los motivos de apoyo dentro de paneles usan 0.15. La decoración no recibe eventos, no se anima y queda detrás del contenido. En móvil se ocultan libro y ramita, y otros motivos reducen tamaño. Formularios y paneles mantienen superficies sólidas.

Esta petición explícita autoriza el carácter dibujado a mano dentro de la identidad existente; no se convierte en una recomendación general de ilustración para otras marcas.

**The Motivos Dispersos Rule.** Los dibujos autorizados ocupan posiciones distintas en ambos ejes y permanecen detrás del contenido; no forman columnas ni reemplazan el logo o las cartas.

### Emotional journal and history

El registro conserva las seis cartas del catálogo, su letra de marca y sus iconos. La superficie de tareas añade introducción y guía lateral desde 75 rem; el mazo usa dos columnas en móvil y tres en escritorio. Cada carta conserva nombre, significado y color. Al entrar al detalle desaparece la guía lateral para dar espacio a matices, intensidad y nota.

El historial separa resumen, filtros y resultados. Desde 75 rem los filtros ocupan 17 rem a la izquierda. En móvil Buscar y filtrar es un desplegable, cerrado al llegar para mantener compacta la herramienta. Cada registro muestra fecha y hora, nombre de emoción con señal de color, matices, intensidad numérica y nota. El color complementa las etiquetas; no sustituye sus nombres ni expresa una evaluación clínica.

### Personal profile

El perfil presenta datos mediante pares de etiqueta y valor, sin simular campos de formulario deshabilitados. Una acción explícita abre la edición. En móvil la acción ocupa el ancho disponible; desde 75 rem la lectura personal y las herramientas laterales forman dos columnas, con una lateral de 17 rem. Preferencia de movimiento, privacidad y sesión permanecen en grupos identificables.

La identidad utiliza iniciales decorativas y nombre completo; el nombre admite salto de línea. Los valores ausentes se expresan como Sin registrar. La edición conserva los datos ante un error recuperable y Cancelar devuelve el foco a la acción de origen.

## Do's and Don'ts

### Do:
- **Do** conservar logo, fotografía y cartas de la marca existente.
- **Do** distribuir los dibujos autorizados en ambos ejes y mantenerlos subordinados a la lectura.
- **Do** mantener etiquetas visibles, foco de teclado y movimiento reducido.
- **Do** comunicar el resultado confirmado por el servidor y conservar borradores ante errores recuperables.

### Don't:
- **Don't** sustituir el catálogo del servidor por ejemplos visuales.
- **Don't** presentar una pantalla vacía como evaluación emocional.
- **Don't** presentar el contacto provisional o el chat sin configurar como servicios operativos.
