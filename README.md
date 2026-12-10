# Bloqueo web con PIN

Extensión Manifest V3 para Chrome de escritorio en Windows y Linux. Admite hasta 64 entradas HTTP y HTTPS. Cada entrada puede proteger solo un nombre o incluir sus subdominios. Al ingresar el PIN, habilita el sitio solo en la pestaña que lo solicitó. El permiso se elimina al cerrar la pestaña o salir de Chrome. Desde las opciones se pueden volver a bloquear todas las pestañas.

El PIN tiene entre 8 y 20 dígitos. La extensión guarda un verificador PBKDF2-SHA-256 con sal aleatoria, 600 000 iteraciones y almacenamiento local. Después de cinco intentos incorrectos, las pausas aumentan de uno a quince minutos. La extensión no envía la configuración ni el PIN a un servidor.

## Instalación y configuración

- [Abrir la ficha de Bloqueo web con PIN en Chrome Web Store](https://chromewebstore.google.com/detail/bloqueo-web-con-pin/eooadepiahpcpkecalkojjpofejkahli)
- [Guía de instalación y políticas](https://sitepin.sottab.com/instalacion/)
- [Política de privacidad](PRIVACY.md)

La guía cubre la instalación desde la tienda, la configuración del PIN y la política de Windows que impide desactivar o quitar la extensión desde Chrome.

## Probar el código en Chrome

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
- [Instalador administrado de Windows 0.3.1](release/SitePIN-Windows-0.3.1.zip)

### Ubuntu

Ejecuta el instalador autocontenido y elige el navegador. Usa `vivaldi` para actualizar la instalación local de Vivaldi o `chrome` para Google Chrome.

```sh
sudo bash release/SitePIN-Ubuntu-0.3.1.run vivaldi
```

En una instalación nueva, indica los sitios y crea el PIN. Para actualizar una instalación existente, usa un paquete con la misma firma y confirma el PIN actual. La actualización conserva los sitios y el PIN. Abre `vivaldi://extensions` o `chrome://extensions`, activa temporalmente **Modo de desarrollador** y pulsa **Actualizar**. Comprueba que aparece la versión nueva como administrada.

Desde una copia con la firma de despliegue, el paquete se puede regenerar con `python3 install/build-ubuntu.py --key /ruta/clave.pem --output SitePIN-Ubuntu-0.3.1.run`. El instalador contiene solo el CRX firmado, el manifiesto de actualización y la herramienta de administración.

### Windows

Sigue la [guía de instalación administrada de Windows](https://sitepin.sottab.com/instalacion/#impedir-que-se-quite-en-windows). El administrador también ofrece una opción independiente para Vivaldi. En ese navegador, comprueba el estado en `vivaldi://policy` y `vivaldi://extensions`.

Para regenerar el ZIP, ejecuta desde esta carpeta el siguiente comando.

```sh
python install/build-windows.py --output SitePIN-Windows-0.3.1.zip
```

### Cambiar dominios o desinstalar en Ubuntu

En Opciones, edita la lista y usa **Descargar cambios** para obtener `sitepin-dominios.json`. El administrador aplica la lista completa después de verificar el PIN actual. Usa `--navegador chrome` si instalaste el paquete en Chrome.

```sh
sudo python3 -I /opt/sitepin/vivaldi-dominios.py --navegador vivaldi aplicar /ruta/sitepin-dominios.json
sudo python3 -I /opt/sitepin/vivaldi-dominios.py --navegador vivaldi desinstalar
```

Al recargar las políticas, el navegador retira la extensión si quitaste su política. El paquete compartido en `/opt/sitepin` queda disponible para los demás navegadores instalados. Para Windows, consulta [cómo cambiar los sitios o desinstalar](https://sitepin.sottab.com/instalacion/#cambiar-los-sitios-o-desinstalar-en-windows).

## Instalación administrada

Prepara la configuración con la cuenta administradora en un perfil de prueba. Configura dominios y PIN, ingresa el PIN actual y selecciona **Exportar política inicial**. El archivo exportado contiene `Domains` y `PinVerifier`. Guárdalo como credencial administrativa. Elige un PIN aleatorio largo, puesto que alguien con una copia del verificador puede intentar adivinarlo fuera de Chrome.

Usa el ID de la distribución que vas a instalar. El instalador de Windows usa el ID publicado en Chrome Web Store. El instalador local de Ubuntu usa el ID de su CRX firmado y el manifiesto de actualizaciones en `/opt/sitepin`. Conserva la clave de firma local fuera del repositorio. [Distribución propia en Linux](https://developer.chrome.com/docs/extensions/how-to/distribute/host-on-linux)

### Linux

Como administrador, crea un JSON de políticas obligatorias en `/etc/opt/chrome/policies/managed/`. Asegúrate de que solo el administrador pueda escribir en el directorio y en el archivo. Copia los dos valores de la política exportada. El ejemplo usa el ID de Chrome Web Store. Para un CRX propio, cambia el ID en ambos lugares y usa la URL de su manifiesto XML. [Políticas de Chrome en Linux](https://support.google.com/chrome/a/answer/9027408) · [Políticas para extensiones](https://chromium.googlesource.com/website.git/+/HEAD/site/administrators/configuring-policy-for-extensions/index.md)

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

### Windows

Consulta la [configuración manual de la política de Chrome](https://sitepin.sottab.com/instalacion/#configurar-la-política-de-chrome-a-mano-en-windows). Vivaldi lee las mismas claves bajo `HKEY_LOCAL_MACHINE\SOFTWARE\Policies\Vivaldi`.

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
