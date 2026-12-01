# Documentación técnica visual

El PDF se entrega en A4 horizontal con 16 páginas, diagramas vectoriales, modelo de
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
