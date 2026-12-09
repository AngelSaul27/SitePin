---
layout: default
title: Bloqueo web con PIN
permalink: /
---

Extensión para Chrome y Vivaldi que protege el acceso a los dominios HTTP y HTTPS que elijas con un PIN de 8 a 20 dígitos. Admite hasta 64 entradas. Cada entrada puede proteger solo un nombre o incluir sus subdominios. Al ingresar el PIN, habilita el sitio solo en la pestaña que lo solicitó; el permiso se elimina al cerrar la pestaña o salir del navegador.

El PIN nunca se guarda en texto plano: la extensión conserva un verificador PBKDF2-SHA-256 con sal aleatoria y 600 000 iteraciones, en el almacenamiento local del navegador. Tras cinco intentos incorrectos, las pausas aumentan de uno a quince minutos. La extensión no envía la configuración ni el PIN a ningún servidor.

## Alcance de cada entrada

| Entrada | Qué protege |
| --- | --- |
| `ejemplo.com` | El dominio y todos sus subdominios |
| `=ejemplo.com` | Solo el dominio `ejemplo.com` |
| `=cuenta.ejemplo.com` | Solo ese subdominio |

## Instalación

Para Chrome y Vivaldi en equipos personales existen instaladores de escritorio que fuerzan la instalación a nivel de equipo mediante política administrada. Los detalles de instalación, el código fuente y las herramientas de línea de comandos están en el repositorio:

[github.com/AngelSaul27/SitePin](https://github.com/AngelSaul27/SitePin)

## Más información

- [Política de privacidad](/privacy)
