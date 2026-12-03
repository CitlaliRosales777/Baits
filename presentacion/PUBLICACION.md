# Publicación desde el panel de pruebas

Abrir `presentacion/INICIAR-PRUEBAS.cmd` y seleccionar **Publicación**. El panel usa la conexión SSH privada al VPS configurada en **Mostrar conexiones**. Requiere Tailscale y la clave SSH ya autorizada; no pide claves de las bases ni SMTP para administrar la demo.

| Control | Resultado |
|---|---|
| Ver estado | Consulta el VPS y prueba `/api/health` tanto en el origen local del VPS como en HTTPS público. Muestra hora local de lectura, nodo, estados y enlace vigente. |
| Activar túnel | Inicia solamente API, web y túnel propios cuando hace falta; si ya están encendidos conserva sus procesos y URL. Espera el banner de la ejecución actual y sincroniza el enlace. |
| Desactivar túnel | Detiene únicamente `moodsitto-demo-tunnel.service`. El sitio deja de estar expuesto; la API, correo, bases y runners siguen encendidos. |
| Abrir web / Copiar enlace | Utiliza el enlace confirmado de un túnel activo. Se deshabilita al desactivar o perder la consulta del estado. |
| Sincronizar enlace | Actualiza CORS y los nuevos enlaces de recuperación con la URL actual; conserva secretos y estado de activación de recuperación. |
| Reiniciar API | Reinicia solo `moodsitto-demo.service` (PHP-FPM propio). |
| Reiniciar web | Reinicia solo `moodsitto-demo-web.service` (Nginx exclusivo de Moodsitto). |
| Reiniciar correo | Reinicia solo `moodsitto-mailer.service`. Estar activo no demuestra entrega a una bandeja. |
| Manual PDF | Abre `docs/tecnica/Moodsitto_documentacion_tecnica.pdf`. |

El hostname gratuito puede cambiar después de desactivar y volver a activar el túnel. Los nuevos correos usan la URL sincronizada; para un enlace emitido con la URL anterior se debe solicitar otra recuperación desde la publicación actual. Desactivar no borra el programa ni los datos y no deshabilita el servicio para futuros reinicios del VPS.

**Estados:** “Sin consultar” no significa detenido. “No se pudo confirmar” limpia el enlace anterior. “Publicación disponible” requiere respuesta real de salud; systemd activo por sí solo no basta. Correo muestra estado del trabajador, no una prueba de entrega SMTP.

## Dominio fijo activo

La publicación actual utiliza https://moodsito.lvltechmx.com directamente en el VPS. El panel detecta este modo: **Activar publicación** y **Pausar publicación** sustituyen las acciones del túnel. Pausar cierra únicamente el virtual host mediante una marca propia y detiene cualquier túnel alternativo; activar abre ese host e inicia API/web propios. El dominio fijo no cambia al reactivar. La tabla anterior describe el modo temporal que sigue disponible para otras instalaciones. Ver [configuración del dominio](../demo-vps/DOMINIO.md).

## Verificación

```powershell
python -m unittest discover -s tests -p test_control_publicacion.py -v
powershell.exe -NoProfile -ExecutionPolicy Bypass -STA -File presentacion/interfaz-pruebas.ps1 -SelfTest
powershell.exe -NoProfile -ExecutionPolicy Bypass -STA -File presentacion/interfaz-pruebas.ps1 -PublicationAction Status
powershell.exe -NoProfile -ExecutionPolicy Bypass -STA -File presentacion/interfaz-pruebas.ps1 -PublicationSmokeTest
```

Las seis pruebas Python simulan operaciones para comprobar alcance y rechazar servicios ajenos. La prueba gráfica simula activar, desactivar y pérdida de SSH, y termina con una lectura real del VPS. No detiene el túnel real. La activación idempotente sí se comprobó en el VPS conservando PID y hostname. Los reinicios y la desactivación se verificaron mediante dobles de prueba, sin interrumpir la publicación ni los runners.

No contiene edición de secretos, comandos libres ni botones para apagar equipos. El controlador solo acepta acciones y unidades propias definidas en código. Los resultados no devuelven archivos de entorno ni registros HTTP con enlaces de recuperación.
