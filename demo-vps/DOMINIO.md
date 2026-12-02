# Subdominio solicitado: moodsito.lvltechmx.com

## Estado de preparación

Se preparó un virtual host exclusivo para el desafío ACME en el puerto 80 del VPS. La configuración es válida y se aplicó mediante recarga gradual, conservando el PID del Nginx compartido. La API existente respondió 200, cloud respondió 302 y la API de Moodsitto respondió 200 después del cambio. La publicación temporal y su proceso permanecen activos.

El subdominio todavía no existe en DNS. Los servidores autoritativos observados son `ns1` a `ns4.bdm.microsoftonline.com`. La cuenta del navegador devuelve el error 100014 de Microsoft 365: cuenta personal sin permisos empresariales. Se necesita la cuenta empresarial administradora para crear únicamente este registro:

| Tipo | Nombre | Valor | TTL |
|---|---|---|---|
| A | moodsito | 82.39.109.204 | 3600 |

No modificar los registros raíz, MX, NS, api, cloud ni casa. No agregar un AAAA que apunte a otro equipo.

## Secuencia posterior al DNS

1. Comprobar la resolución pública del subdominio.
2. Copiar `activar-dominio.py` y ejecutar en el VPS. Reutiliza Certbot instalado, emite un certificado propio y aplica solo `dominio-https.conf`. Prueba `/api/health` con TLS validado; ante fallo devuelve la configuración anterior.
3. Antes de cambiar la URL canónica, adaptar la sincronización y el panel al modo de dominio fijo: el túnel temporal ya no determina la disponibilidad del dominio y desactivar publicación debe pausar el virtual host propio.
4. Actualizar CORS y los nuevos enlaces de recuperación de contraseña al dominio validado; conservar los secretos y el estado de recuperación habilitada.
5. Probar navegación, login y recuperación, y actualizar la URL mostrada en el panel y su documentación. Solo después retirar el túnel temporal si ya no se necesita.

Hasta completar la secuencia, no se anuncia el subdominio como disponible y no se reemplaza la URL temporal que ya funciona. El archivo `publicacion-pausada` está reservado al futuro control de acceso del virtual host: no detiene Nginx general ni los motores.
