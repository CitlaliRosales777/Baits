# Documentación técnica visual

El PDF se entrega en A4 horizontal con 23 páginas, diagramas vectoriales, modelo de
datos, contratos, flujos de interfaz, recuperación y límites de operación. Sus
capturas utilizan una cuenta sintética identificada y recursos originales del proyecto.
No contiene archivos de configuración privados, claves ni volcados.

## Reproducir

Requiere Python con ReportLab, fuentes Segoe UI de Windows y los checkouts de
moodsitto-acceso-fronted, moodsitto-ha-api y moodsitto-distribuidos dentro de un
mismo workspace. Utilizar el runtime documental disponible o un entorno Python
preparado. Las referencias Git se consultan en el momento de generar.

```powershell
python docs/tecnica/generar_documentacion.py --workspace "C:/ruta/workspace" --output "C:/ruta/Moodsitto_documentacion_tecnica.pdf"
pdftoppm -r 100 -png "C:/ruta/Moodsitto_documentacion_tecnica.pdf" "C:/ruta/revision/pagina"
```

Inspeccionar todas las páginas renderizadas. El generador comprueba límites de
texto y tablas; eso no reemplaza la revisión visual. Las figuras están en figuras/
y su procedencia en figuras/origen.json. La evidencia de infraestructura procede
de los JSON públicos del repositorio; se distingue de pruebas nuevas de interfaz.

La edición actual incluye las cinco secciones del panel, controles del túnel y servicios del VPS, correo de recuperación, cartas 6/6/6 con matices múltiples y la interfaz publicada. Las páginas 17 a 19 explican los controles y su alcance. La captura del panel es una lectura real; las pruebas de desactivación y reinicio son simuladas para conservar la publicación.

Actualización del 2 de diciembre de 2026: dominio fijo https://moodsito.lvltechmx.com, HTTPS directo y botones Activar/Pausar publicación. El túnel temporal está deshabilitado; el dominio se mantiene al reactivar.

Página 20: Cuidarme por pestañas y reproductor compartido que conserva el contexto de audio al navegar; pruebas reales en local y HTTPS.

Revisión de audio y chat: minirreproductor recuperable, ocho MP3 nativos con rangos HTTP, conversación y borrador conservados entre secciones. Pruebas Chromium y WebKit móvil; el altavoz del teléfono físico queda por confirmar.

Página 21: mezclas y favoritos en la cuenta, respiración ajustable, resumen semanal completo y recorridos. El minirreproductor ahora flota sin reservar una franja; la autenticación muestra su indicador de carga real.

Revisión actual: ocultar y recuperar el mini en móvil conservando audio; ocho pistas de diez minutos con salida gradual; forma de trato de IA elegida en el perfil y consentimiento v4. Evidencia: mini-sonidos-trato-validacion.json en la rama de interfaz.

Edición actual: Moodsitto_documentacion_tecnica_2026-12-02_v2.pdf, 23 páginas. Las páginas 22–23 cubren catálogo cerrado, sugerencias por ambiente y video sobre el chat con reproducción continua. Consentimiento v4. El nombre canónico también se actualiza para el botón Manual PDF del panel.
