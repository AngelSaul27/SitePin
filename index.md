---
layout: default
title: Bloqueo web con PIN
permalink: /
---

SitePIN protege con un PIN los sitios que elijas en Chrome de escritorio. Cuando desbloqueas un sitio, el permiso dura hasta que cierres la pestaña o salgas de Chrome. Las demás pestañas siguen protegidas.

[Instalar desde Chrome Web Store]({{ site.chrome_web_store }}) · [Guía de instalación y políticas]({{ '/instalacion/' | relative_url }})

## Instalación administrada

Aplica una política de equipo si necesitas impedir que se pueda desactivar o quitar SitePIN desde el navegador. En Windows, el instalador usa el ID oficial y Chrome descarga la extensión desde la tienda.

- [Descargar el instalador de Windows]({{ site.windows_installer | relative_url }}){:download=""}
- [Descargar el instalador de Ubuntu]({{ site.ubuntu_installer | relative_url }}){:download=""}

[Cómo aplicar y verificar la política]({{ '/instalacion/#impedir-que-se-quite-en-windows' | relative_url }})

## Qué puedes proteger

SitePIN admite hasta 64 entradas HTTP y HTTPS. Elige **Solo este sitio** para un nombre exacto o **Incluye subdominios** para abarcar todo el dominio. Por ejemplo, puedes proteger `cuenta.ejemplo.com` y dejar disponible `ejemplo.com`.

La extensión conserva la configuración y el verificador del PIN en tu equipo. [Política de privacidad]({{ '/privacy' | relative_url }})
