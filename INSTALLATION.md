---
layout: default
title: Instalación y políticas de SitePIN
permalink: /instalacion/
---

SitePIN pide un PIN al abrir los sitios que elijas en Chrome de escritorio. Puedes proteger un dominio completo con sus subdominios o solo una dirección, como `cuenta.ejemplo.com`. Cada desbloqueo se aplica a la pestaña donde ingresaste el PIN y termina al cerrar la pestaña o salir de Chrome.

- [Instalación desde Chrome Web Store](#instalar-desde-chrome-web-store)
- [Instalación administrada en Windows](#impedir-que-se-quite-en-windows)
- [Instalación administrada en Ubuntu](#instalación-administrada-en-ubuntu)

## Instalar desde Chrome Web Store

1. Abre la ficha oficial de [Bloqueo web con PIN]({{ site.chrome_web_store }}). Pulsa **Añadir a Chrome** y confirma con **Añadir extensión**.
2. Abre **Extensiones** en la barra de Chrome y selecciona **Bloqueo web con PIN**.
3. En **Sitios protegidos**, pulsa **Agregar sitio**. Escribe el dominio sin `https://` ni rutas. Elige **Solo este sitio** para limitar el bloqueo al nombre exacto o **Incluye subdominios** para abarcar también sus subdominios.
4. Crea un PIN de 8 a 20 dígitos, confírmalo y pulsa **Guardar cambios**.
5. Abre el dominio para probar el bloqueo. Ingresa el PIN y abre ese mismo sitio en otra pestaña. La segunda pestaña debe volver a pedir el PIN.

Puedes volver a bloquear las pestañas con **Bloquear pestañas abiertas** en las opciones de SitePIN. Chrome permite desactivar o quitar una extensión agregada directamente desde la tienda. Para impedirlo, activa la política de instalación administrada.

## Impedir que se quite en Windows

El administrador de SitePIN registra la política de equipo `ExtensionInstallForcelist` con el ID oficial `eooadepiahpcpkecalkojjpofejkahli`. Chrome descarga SitePIN desde Chrome Web Store y bloquea los controles para desactivarla o quitarla mientras la política esté activa. La cuenta de uso diario puede ser estándar. Una cuenta administradora de Windows conserva el control de la política. [Política de instalación forzada de Chrome](https://support.google.com/chrome/a/answer/7532015)

1. Descarga y extrae el [instalador administrado de Windows]({{ site.windows_installer | relative_url }}){:download=""}.
2. Abre **SitePIN.cmd** y acepta la solicitud de administrador de Windows.
3. Elige **Instalar SitePIN en Chrome**. Escribe los dominios separados por comas. Usa `=cuenta.ejemplo.com` para un nombre exacto y `ejemplo.com` para incluir sus subdominios. Crea y confirma el PIN.
4. Con Chrome conectado a Internet, abre `chrome://policy` y pulsa **Volver a cargar políticas**. Comprueba que `ExtensionInstallForcelist` incluye el ID de SitePIN sin errores.
5. Abre `chrome://extensions`. SitePIN debe aparecer como administrada, con los controles para quitarla y desactivarla bloqueados. Abre uno de los dominios configurados y comprueba que pide el PIN.

Para Vivaldi, elige su opción en el administrador y comprueba la instalación en `vivaldi://policy` y `vivaldi://extensions`.

Si ya instalaste SitePIN desde la tienda, aplica la política sobre esa instalación. Chrome usará los dominios y el PIN que introduzcas en el instalador de Windows. Si tenías una versión instalada mediante un CRX local, anota los dominios y usa **Desinstalar** con el PIN anterior antes de ejecutar la instalación nueva.

SitePIN protege las pestañas normales de Chrome. Si necesitas cubrir a los usuarios que pueden abrir incógnito o invitado, deshabilita esos modos mediante políticas de Chrome. Otros navegadores y las copias de páginas descargadas quedan fuera del alcance de SitePIN. Consulta cómo se guarda el PIN en la [política de privacidad]({{ '/privacy' | relative_url }}).

## Cambiar los sitios o desinstalar en Windows

Para cambiar la lista, abre las opciones de SitePIN en Chrome, edita los sitios, ingresa el PIN y pulsa **Descargar cambios**. Luego abre `%ProgramFiles%\SitePIN\SitePIN.cmd`, elige **Aplicar cambios de dominios (Chrome)** e indica la ruta de `sitepin-dominios.json`. El administrador valida el PIN y aplica la lista completa. Recarga las políticas en `chrome://policy`.

Para retirar la política que instaló SitePIN, abre el mismo administrador y elige **Desinstalar (Chrome)**. Confirma el PIN y recarga las políticas. Chrome retira la extensión que se instaló de forma administrada.

## Instalación administrada en Ubuntu

[Descarga el instalador de Ubuntu]({{ site.ubuntu_installer | relative_url }}){:download=""} y abre una terminal en la carpeta de descargas. El paquete instala un CRX firmado con su propia identidad y activa la política para el navegador que indiques.

```sh
sudo bash SitePIN-Ubuntu-0.3.1.run chrome
```

Usa `vivaldi` en lugar de `chrome` si eliges Vivaldi. Introduce los dominios y crea el PIN. Abre `chrome://policy` o `vivaldi://policy`, recarga las políticas y verifica en la página de extensiones que SitePIN aparece como administrada. Si actualizas una instalación local con la misma firma, usa el PIN actual para conservar la configuración.

Para editar la lista, pulsa **Descargar cambios** en SitePIN y aplica el JSON con la herramienta instalada.

```sh
sudo python3 -I /opt/sitepin/vivaldi-dominios.py --navegador chrome aplicar /ruta/sitepin-dominios.json
```

Para desinstalar, usa el siguiente comando. Ambos comandos piden el PIN actual. Recarga las políticas del navegador al terminar.

```sh
sudo python3 -I /opt/sitepin/vivaldi-dominios.py --navegador chrome desinstalar
```

Usa `--navegador vivaldi` si tu instalación es para Vivaldi.

## Configurar la política de Chrome a mano en Windows

Usa esta opción si administras las políticas de Chrome directamente. En un perfil de prueba con SitePIN instalado desde la tienda, guarda los dominios y crea el PIN. Ingresa el PIN actual y pulsa **Exportar política inicial**. El archivo `sitepin-policy.json` contiene `Domains` y `PinVerifier`. Guarda el archivo como credencial administrativa.

1. Abre `HKEY_LOCAL_MACHINE\SOFTWARE\Policies\Google\Chrome` en el Registro de Windows como administrador.
2. En `ExtensionInstallForcelist`, crea un valor `REG_SZ` con un número disponible como nombre y este dato.

   ```text
   eooadepiahpcpkecalkojjpofejkahli;https://clients2.google.com/service/update2/crx
   ```

3. Bajo la misma clave de Chrome, crea `3rdparty\extensions\eooadepiahpcpkecalkojjpofejkahli\policy`. Guarda el valor exportado `PinVerifier` como `REG_SZ`. En la subclave `Domains`, guarda cada entrada como `REG_SZ` con nombres numéricos a partir de `1`.
4. Recarga `chrome://policy` y verifica el estado en `chrome://extensions`. Si el equipo también aplica `ExtensionSettings`, verifica que permita la instalación de SitePIN. [Políticas de extensiones en Windows](https://support.google.com/chrome/a/answer/7532015) · [Políticas de configuración de extensiones](https://chromium.googlesource.com/website.git/+/HEAD/site/administrators/configuring-policy-for-extensions/index.md)

El instalador de SitePIN registra la instalación forzada, los dominios y el verificador. Si también necesitas restringir funciones de Chrome, aplica las siguientes políticas en la clave del navegador. [Catálogo de políticas de Chrome](https://chromeenterprise.google/policies/)

| Política opcional | Valor `REG_DWORD` | Efecto |
| --- | --- | --- |
| `IncognitoModeAvailability` | `1` | Deshabilita incógnito |
| `BrowserGuestModeEnabled` | `0` | Deshabilita invitado |
| `BrowserAddPersonEnabled` | `0` | Impide agregar perfiles |
| `DeveloperToolsAvailability` | `2` | Deshabilita las herramientas para desarrolladores |


## Configurar la política de Chrome a mano en Linux

Puedes usar la versión de Chrome Web Store también en una instalación administrada de Google Chrome para Linux. Exporta `Domains` y `PinVerifier` desde SitePIN como se indica en la configuración manual de Windows. Como administrador, crea un archivo JSON en `/etc/opt/chrome/policies/managed/` y copia los valores exportados en el ejemplo. Solo la cuenta administradora debe poder escribir en el archivo. [Políticas de Chrome para Linux](https://support.google.com/chrome/a/answer/9027408)

```json
{
  "ExtensionSettings": {
    "eooadepiahpcpkecalkojjpofejkahli": {
      "installation_mode": "force_installed",
      "update_url": "https://clients2.google.com/service/update2/crx"
    }
  },
  "IncognitoModeAvailability": 1,
  "BrowserGuestModeEnabled": false,
  "BrowserAddPersonEnabled": false,
  "DeveloperToolsAvailability": 2,
  "3rdparty": {
    "extensions": {
      "eooadepiahpcpkecalkojjpofejkahli": {
        "Domains": ["ejemplo.com"],
        "PinVerifier": "PEGA_EL_VERIFICADOR_EXPORTADO"
      }
    }
  }
}
```

Recarga `chrome://policy` y comprueba la instalación en `chrome://extensions`.
