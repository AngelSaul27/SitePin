# Bloqueo web con PIN

Extensión Manifest V3 para Chrome de escritorio en Windows y Linux. Admite hasta 64 entradas HTTP y HTTPS. Cada entrada puede proteger solo un nombre o incluir sus subdominios. Al ingresar el PIN, habilita el sitio solo en la pestaña que lo solicitó. El permiso se elimina al cerrar la pestaña o salir de Chrome. Desde las opciones se pueden volver a bloquear todas las pestañas.

El PIN tiene entre 8 y 20 dígitos. La extensión guarda un verificador PBKDF2-SHA-256 con sal aleatoria, 600 000 iteraciones y almacenamiento local. Después de cinco intentos incorrectos, las pausas aumentan de uno a quince minutos. La extensión no envía la configuración ni el PIN a un servidor.

## Probar en Chrome

1. Abre `chrome://extensions` y activa **Modo de desarrollador**.
2. Elige **Cargar extensión descomprimida** y selecciona la carpeta `extension` de este proyecto.
3. Haz clic en el icono de la extensión, agrega un sitio, elige su alcance y crea el PIN.
4. Abre un dominio protegido, desbloquéalo e intenta abrir el mismo sitio en otra pestaña. Desde Opciones puedes volver a bloquear la pestaña desbloqueada.

Esta instalación permite desactivar y quitar la extensión. Usa un perfil de prueba.

### Alcance de cada entrada

| Entrada | Qué protege |
| --- | --- |
| `ejemplo.com` | El dominio y todos sus subdominios |
| `=ejemplo.com` | Solo el dominio `ejemplo.com` |
| `=cuenta.ejemplo.com` | Solo ese subdominio |

Las entradas existentes sin `=` conservan el alcance original. Al cambiar a un sitio exacto, quita también la entrada anterior si cubre un conjunto más amplio.

## Instaladores de escritorio

- [Instalador de Ubuntu 0.3.1](release/SitePIN-Ubuntu-0.3.1.run)
- [Instalador de Windows 0.3.0](release/SitePIN-Windows-0.3.0.zip)
- [Paquete para Chrome Web Store 0.3.1](release/SitePIN-Chrome-Web-Store-0.3.1.zip)

### Ubuntu

Ejecuta el instalador autocontenido y elige el navegador. Usa `vivaldi` para actualizar la instalación local de Vivaldi o `chrome` para Google Chrome.

```sh
sudo bash release/SitePIN-Ubuntu-0.3.1.run vivaldi
```

En una instalación nueva, indica los sitios y crea el PIN. Para actualizar una instalación existente, usa un paquete con la misma firma y confirma el PIN actual. La actualización conserva los sitios y el PIN. Abre `vivaldi://extensions` o `chrome://extensions`, activa temporalmente **Modo de desarrollador** y pulsa **Actualizar**. Comprueba que aparece la versión nueva como administrada.

Desde una copia con la firma de despliegue, el paquete se puede regenerar con `python3 install/build-ubuntu.py --key /ruta/clave.pem --output SitePIN-Ubuntu-0.3.1.run`. El instalador contiene solo el CRX firmado, el manifiesto de actualización y la herramienta de administración.

### Windows

A diferencia de Chrome/Vivaldi en Linux, Windows no necesita que la extensión esté publicada en la Chrome Web Store: el instalador la sirve desde un CRX firmado localmente en `C:\ProgramData\SitePIN`, igual que el enfoque de Linux con `/opt/sitepin`.

Extrae el ZIP y abre **SitePIN.cmd**. Acepta la elevación de administrador y elige **Instalar SitePIN en Chrome** o **Instalar SitePIN en Vivaldi** según el navegador. Crea el PIN cuando se te pida. El administrador queda disponible en `%ProgramFiles%\SitePIN\SitePIN.cmd` y ofrece ambas opciones por separado, ya que cada navegador guarda su política bajo su propia clave de registro (`HKLM\SOFTWARE\Policies\Google\Chrome` o `HKLM\SOFTWARE\Policies\Vivaldi`) y puede instalarse de forma independiente del otro. Verifica la instalación en `chrome://policy`/`chrome://extensions` o `vivaldi://policy`/`vivaldi://extensions` según corresponda.

El ZIP distribuible se genera en dos pasos con `install/build-windows.py`, porque Chrome y Vivaldi ya no permiten empaquetar una extensión en silencio por línea de comandos:

```sh
python install/build-windows.py preparar --output sitepin-folder
# Abre chrome://extensions o vivaldi://extensions, activa Modo desarrollador,
# pulsa "Empaquetar extensión", elige sitepin-folder como raíz y (si ya tienes
# una clave de una build anterior) el mismo .pem para conservar el mismo ID.
# Eso genera sitepin-folder.crx y, la primera vez, sitepin-folder.pem.
python install/build-windows.py terminar --crx sitepin-folder.crx --key sitepin-folder.pem --output SitePIN-Windows-0.3.1.zip
```

Guarda el `.pem` como clave de despliegue para que las actualizaciones conserven el mismo ID de extensión.

### Aplicar cambios o desinstalar

En Opciones, agrega o quita sitios, elige su alcance e ingresa el PIN para descargar `sitepin-dominios.json`. El administrador aplica esa lista completa y verifica el PIN actual. En Windows abre **SitePIN.cmd** y elige **Aplicar cambios de dominios** para el navegador correspondiente. En Ubuntu:

```sh
sudo python3 -I /opt/sitepin/vivaldi-dominios.py --navegador vivaldi aplicar /ruta/sitepin-dominios.json
```

En Windows elige **Desinstalar** en el mismo administrador. En Ubuntu:

```sh
sudo python3 -I /opt/sitepin/vivaldi-dominios.py --navegador vivaldi desinstalar
```

Ambos flujos requieren permisos de administrador y el PIN actual. Al recargar políticas, el navegador elimina la extensión instalada por la política retirada. En Ubuntu, el paquete compartido en `/opt/sitepin` queda disponible para otros navegadores instalados. Una cuenta administradora del equipo conserva control directo sobre las políticas.

## Instalación administrada

Prepara la configuración con la cuenta administradora en un perfil de prueba. Configura dominios y PIN, ingresa el PIN actual y selecciona **Exportar política inicial**. El archivo exportado contiene `Domains` y `PinVerifier`. Guárdalo como credencial administrativa. Elige un PIN aleatorio largo, puesto que alguien con una copia del verificador puede intentar adivinarlo fuera de Chrome.

Usa el ID de la extensión **distribuida** en las políticas. El ID de una copia cargada para desarrollo puede ser distinto. En Windows y en Linux, `SitePIN.cmd` y `vivaldi-dominios.py` autogeneran ese ID a partir de la clave de firma y hospedan el CRX localmente (`C:\ProgramData\SitePIN` o `/opt/sitepin`), sin depender de la Chrome Web Store. También puedes hospedar un CRX firmado y un manifiesto XML de actualizaciones en HTTPS si prefieres una distribución centralizada. Conserva la clave de firma fuera del repositorio. [Instalación forzada en Windows](https://support.google.com/chrome/a/answer/7532015) · [Distribución propia en Linux](https://developer.chrome.com/docs/extensions/how-to/distribute/host-on-linux)

### Linux

Como administrador, crea un JSON de políticas obligatorias en `/etc/opt/chrome/policies/managed/`. Asegúrate de que solo el administrador puede escribir en el directorio y en el archivo. Sustituye `EXTENSION_ID` en ambos lugares y copia los dos valores de la política exportada. El ejemplo supone distribución desde Chrome Web Store. Para un CRX propio, usa la URL de su manifiesto XML. [Políticas de Chrome en Linux](https://support.google.com/chrome/a/answer/9027408) · [Políticas para extensiones](https://chromium.googlesource.com/website.git/+/HEAD/site/administrators/configuring-policy-for-extensions/index.md)

```json
{
  "ExtensionSettings": {
    "EXTENSION_ID": {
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
      "EXTENSION_ID": {
        "Domains": ["ejemplo.com"],
        "PinVerifier": "PEGA_EL_VERIFICADOR_EXPORTADO"
      }
    }
  }
}
```

### Windows

Configura las mismas políticas de equipo mediante GPO o en el registro. Usa `HKEY_LOCAL_MACHINE\SOFTWARE\Policies\Google\Chrome` para Chrome o `HKEY_LOCAL_MACHINE\SOFTWARE\Policies\Vivaldi` para Vivaldi; cada navegador lee solo su propia clave, así que pueden convivir con configuraciones independientes. `ExtensionSettings` se escribe como un valor `REG_SZ` con el objeto JSON de instalación forzada. Las otras cuatro políticas del ejemplo usan valores `REG_DWORD`: `1` para `IncognitoModeAvailability`, `0` para `BrowserGuestModeEnabled` y `BrowserAddPersonEnabled`, y `2` para `DeveloperToolsAvailability`. [Políticas de extensiones en Windows](https://support.google.com/chrome/a/answer/7532015)

Bajo esa misma clave, crea la subclave `3rdparty\extensions\EXTENSION_ID\policy`. Guarda `PinVerifier` como `REG_SZ` y los dominios como valores `REG_SZ` numerados desde `1` bajo la subclave `Domains`. Para cambiar la lista o rotar el PIN, reemplaza los valores desde la cuenta administradora. El instalador `SitePIN.cmd` hace exactamente esto por ti para Chrome y Vivaldi. [Políticas de terceros en el Registro](https://chromium.googlesource.com/website.git/+/HEAD/site/administrators/configuring-policy-for-extensions/index.md)

### Editar dominios en Vivaldi (Linux)

Para cambiar un solo dominio de la instalación forzada de Vivaldi, puedes usar el editor que viene en el instalador de Ubuntu. Si ya tienes una instalación manual y necesitas solo el editor, la primera línea lo instala.

```sh
sudo install -o root -g root -m 0755 tools/vivaldi-dominios.py /opt/sitepin/vivaldi-dominios.py
python3 -I /opt/sitepin/vivaldi-dominios.py listar
sudo python3 -I /opt/sitepin/vivaldi-dominios.py agregar ejemplo.org
sudo python3 -I /opt/sitepin/vivaldi-dominios.py agregar '=cuenta.ejemplo.com'
sudo python3 -I /opt/sitepin/vivaldi-dominios.py quitar '=cuenta.ejemplo.com'
```

El editor solicita el PIN actual al agregar o quitar un dominio. Después, entra a `vivaldi://policy` y pulsa **Volver a cargar políticas**. Si un dominio padre sigue en la lista, sus subdominios siguen protegidos.

### Verificar en la cuenta de uso diario

- Confirma en `chrome://policy` que las políticas y la configuración de la extensión aparecen sin errores.
- En `chrome://extensions`, comprueba que Chrome marca la instalación como administrada e impide quitarla o desactivarla. En Opciones, los cambios administrados se descargan para aplicarse con el instalador.
- Verifica el PIN tras reiniciar Chrome y prueba con sitios ya abiertos, incógnito, invitado y perfiles existentes. Retira o administra los perfiles existentes que queden fuera de cobertura. La lista de dominios es exacta según DNS, así que incluye los alias y los dominios alternativos que también quieras proteger.
- Limita en el sistema operativo la ejecución de otros navegadores, binarios portátiles y clientes de red según el nivel de protección que necesites. La cuenta de uso diario debe ser estándar.

## Alcance de la protección

Chrome aplica las reglas de red incluso cuando el proceso de la extensión está inactivo. Una segunda comprobación redirige las pestañas con contenido servido por un service worker del sitio o restaurado desde el historial. Esa comprobación ocurre durante la navegación y puede llegar después de que el contenido se haya mostrado. El límite de intentos se guarda en el perfil del navegador y se puede perder si alguien altera sus archivos. El PIN protege el acceso en Chrome. Las copias descargadas, otros programas, intermediarios y el acceso de un administrador quedan fuera de ese control. Para exigir el PIN antes de entregar contenido sensible se requiere un control de acceso en el sitio o en una capa de red administrada. [Alcance de las reglas de red de Chrome](https://developer.chrome.com/docs/extensions/reference/api/declarativeNetRequest#interactions_with_service_workers)

## Pruebas

Desde esta carpeta ejecuta `node --test tests/*.test.mjs` con Node.js 22 o posterior. No requiere instalar dependencias.

Para el editor de Vivaldi en Linux, ejecuta `python3 -B -m unittest discover -s tests -p '*_test.py'`.
