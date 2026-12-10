---
layout: default
title: Política de privacidad
permalink: /privacy
---

Última actualización: diciembre de 2026. Aplica a todas las versiones de la extensión "Bloqueo web con PIN" (SitePIN), para Chrome y Vivaldi.

## Resumen

Esta extensión no recopila, transmite ni comparte ningún dato. No tiene servidor, cuenta de usuario, analítica ni telemetría. Todo lo que configuras se queda en el almacenamiento local del navegador, en tu propio equipo.

## Qué se guarda localmente

- La lista de dominios que elegiste proteger (hasta 64).
- Un verificador PBKDF2-SHA-256 del PIN: sal aleatoria más hash, con 600 000 iteraciones. Nunca el PIN en texto plano.
- El contador de intentos fallidos y el tiempo de espera activo tras cinco fallos.

Si el PIN y los dominios los fija una política administrada (empresa o uso personal con instalación forzada), esa configuración vive en el registro de Windows o en el archivo de política del sistema operativo correspondiente, no en un servidor externo.

Chrome Web Store distribuye y actualiza la versión oficial de la extensión. [Guía de instalación y políticas]({{ '/instalacion/' | relative_url }})

## Qué no se guarda ni se envía

- El PIN en texto plano.
- Historial de navegación, URLs visitadas o contenido de páginas.
- Identificadores de usuario, cookies propias de la extensión o datos de uso.

## Por qué pide estos permisos

| Permiso | Para qué |
| --- | --- |
| `declarativeNetRequestWithHostAccess` | Redirige una petición hacia la pantalla de PIN antes de que el sitio protegido cargue contenido. |
| `tabs` | Distingue en qué pestaña se introdujo el PIN, para que el desbloqueo no se filtre a otras pestañas. |
| `webNavigation` | Revisa navegaciones servidas por un service worker o restauradas del historial, que la regla de red puede no alcanzar a tiempo. |
| `storage` | Guarda la lista de dominios y el verificador del PIN en el navegador. |
| `host_permissions: *://*/*` | Permite bloquear cualquier dominio que el usuario elija, no uno fijo de antemano. |

## Alcance real de la protección

La extensión actúa a nivel de red del navegador, incluso con su proceso inactivo. Quedan fuera de su control: una copia descargada del sitio, otro navegador o programa, y una persona con acceso administrador al equipo. El PIN protege el acceso dentro de este navegador; no sustituye un control de acceso en el propio sitio.

## Cambios a esta política

Si el comportamiento descrito aquí cambia en una versión futura (por ejemplo, si se añade sincronización remota), esta página se actualiza antes de publicar esa versión y la fecha de arriba lo refleja.

## Contacto

sitepin@sottab.com
