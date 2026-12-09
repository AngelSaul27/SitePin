[CmdletBinding()]
param([switch]$Elevado)

$ErrorActionPreference = 'Stop'
$DataDir = Join-Path $env:ProgramData 'SitePIN'
$HomeDir = Join-Path $env:ProgramFiles 'SitePIN'
$Browsers = [ordered]@{
    Chrome  = 'HKLM:\SOFTWARE\Policies\Google\Chrome'
    Vivaldi = 'HKLM:\SOFTWARE\Policies\Vivaldi'
}

function Read-Pin([string]$Message) {
    $value = Read-Host $Message -AsSecureString
    $pointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($value)
    try { [Runtime.InteropServices.Marshal]::PtrToStringBSTR($pointer) }
    finally {
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($pointer)
        $value.Dispose()
    }
}

function New-Verifier([string]$Pin, [byte[]]$Salt) {
    $derive = [Security.Cryptography.Rfc2898DeriveBytes]::new(
        $Pin, $Salt, 600000, [Security.Cryptography.HashAlgorithmName]::SHA256
    )
    try {
        $digest = $derive.GetBytes(32)
        ([BitConverter]::ToString($Salt) + ':' + [BitConverter]::ToString($digest)).Replace('-', '').ToLowerInvariant()
    }
    finally { $derive.Dispose() }
}

function Confirm-Pin([string]$Verifier) {
    if ($Verifier -cnotmatch '^[0-9a-f]{32}:[0-9a-f]{64}$') { throw 'El verificador del PIN no es valido.' }
    $pin = Read-Pin 'PIN actual'
    if ($pin -cnotmatch '^[0-9]{8,20}$') { throw 'PIN incorrecto.' }
    $salt = [byte[]]::new(16)
    for ($index = 0; $index -lt 16; $index++) {
        $salt[$index] = [Convert]::ToByte($Verifier.Substring($index * 2, 2), 16)
    }
    $actual = New-Verifier $pin $salt
    $difference = 0
    for ($index = 0; $index -lt $Verifier.Length; $index++) {
        $difference = $difference -bor ([int][char]$actual[$index] -bxor [int][char]$Verifier[$index])
    }
    if ($difference -ne 0) { throw 'PIN incorrecto.' }
}

function Get-Domains($Entries) {
    if ($Entries -isnot [array] -or $Entries.Count -gt 64) { throw 'Usa una lista de hasta 64 dominios.' }
    $seen = [Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal)
    foreach ($entry in $Entries) {
        if ($entry -isnot [string]) { throw 'La lista contiene un dominio invalido.' }
        $domain = $entry.Trim().ToLowerInvariant().TrimEnd('.')
        $hostname = $domain.TrimStart('=')
        if ($domain.StartsWith('==') -or $hostname.Length -gt 253 -or
            $hostname -notmatch '^(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+(?![0-9]+$)[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$') {
            throw 'Escribe dominios sin URL ni comodines. Para IDN usa Punycode.'
        }
        if ($seen.Add($domain)) { $domain }
    }
}

function Set-Domains([string]$Policy, [string[]]$Domains) {
    $path = Join-Path $Policy 'Domains'
    if (!(Test-Path -LiteralPath $path)) { New-Item -Path $path -Force | Out-Null }
    $key = Get-Item -LiteralPath $path
    for ($index = 0; $index -lt $Domains.Count; $index++) {
        New-ItemProperty -LiteralPath $path -Name ([string]($index + 1)) -Value $Domains[$index] -PropertyType String -Force | Out-Null
    }
    foreach ($name in $key.GetValueNames()) {
        if ($name -match '^[0-9]+$' -and [long]$name -gt $Domains.Count) {
            Remove-ItemProperty -LiteralPath $path -Name $name
        }
    }
}

function Policy-Path([string]$Browser, [string]$Id) {
    if ($Id -cnotmatch '^[a-p]{32}$') { throw 'El ID de la extension no es valido.' }
    Join-Path $Browsers[$Browser] "3rdparty\extensions\$Id\policy"
}

function Owner-Path([string]$Browser) {
    "HKLM:\SOFTWARE\SitePIN\$Browser"
}

function Get-FeedUrl {
    ([Uri](Join-Path $DataDir 'updates.xml')).AbsoluteUri
}

function Install-SitePIN([string]$Browser) {
    $owner = Owner-Path $Browser
    $forceList = Join-Path $Browsers[$Browser] 'ExtensionInstallForcelist'
    if (Test-Path -LiteralPath $owner) { throw "SitePIN ya esta instalado en $Browser. Usa el administrador para aplicar cambios." }

    $bundleCrx = Join-Path $PSScriptRoot 'sitepin.crx'
    $bundleUpdates = Join-Path $PSScriptRoot 'updates.xml'
    $bundleId = Join-Path $PSScriptRoot 'extension-id'
    foreach ($required in @($bundleCrx, $bundleUpdates, $bundleId)) {
        if (!(Test-Path -LiteralPath $required)) {
            throw 'Faltan archivos del paquete (sitepin.crx, updates.xml, extension-id). Ejecuta SitePIN.cmd desde la carpeta extraida del instalador.'
        }
    }
    $id = (Get-Content -LiteralPath $bundleId -Raw).Trim()
    $policy = Policy-Path $Browser $id
    if (Test-Path -LiteralPath $policy) { throw "Ya existe una politica de $Browser para ese ID." }
    $header = [IO.File]::ReadAllBytes($bundleCrx) | Select-Object -First 8
    $magic = ($header[0..3] | ForEach-Object { [char]$_ }) -join ''
    if ($magic -ne 'Cr24') { throw 'El paquete sitepin.crx no es un CRX3 valido.' }

    $domains = @(Get-Domains ((Read-Host 'Dominios separados por coma (usa = para un sitio exacto)') -split ','))
    if (!$domains.Count) { throw 'Agrega al menos un sitio.' }
    $pin = Read-Pin 'Crea un PIN de 8 a 20 digitos'
    if ($pin -cnotmatch '^[0-9]{8,20}$' -or $pin -cne (Read-Pin 'Confirma el PIN')) { throw 'El PIN no es valido o no coincide.' }
    $salt = [byte[]]::new(16)
    $random = [Security.Cryptography.RandomNumberGenerator]::Create()
    try { $random.GetBytes($salt) } finally { $random.Dispose() }
    $verifier = New-Verifier $pin $salt

    New-Item -Path $DataDir -ItemType Directory -Force | Out-Null
    Copy-Item -LiteralPath $bundleCrx -Destination (Join-Path $DataDir 'sitepin.crx') -Force
    Copy-Item -LiteralPath $bundleUpdates -Destination (Join-Path $DataDir 'updates.xml') -Force
    $feedUrl = Get-FeedUrl

    if (!(Test-Path -LiteralPath $forceList)) { New-Item -Path $forceList -Force | Out-Null }
    $list = Get-Item -LiteralPath $forceList
    $used = $list.GetValueNames()
    if ($used | Where-Object { ([string]$list.GetValue($_)).Split(';')[0] -eq $id }) {
        throw "$Browser ya tiene una entrada de instalacion forzada para ese ID."
    }
    $slot = 1
    while ($used -contains [string]$slot) { $slot++ }

    New-Item -Path $HomeDir -ItemType Directory -Force | Out-Null
    if ($PSCommandPath -ne (Join-Path $HomeDir 'SitePIN.ps1')) {
        Copy-Item -LiteralPath $PSCommandPath -Destination (Join-Path $HomeDir 'SitePIN.ps1') -Force
        Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'SitePIN.cmd') -Destination (Join-Path $HomeDir 'SitePIN.cmd') -Force
    }

    try {
        New-Item -Path $policy -Force | Out-Null
        Set-Domains $policy $domains
        New-ItemProperty -LiteralPath $policy -Name PinVerifier -Value $verifier -PropertyType String -Force | Out-Null
        New-Item -Path $owner -Force | Out-Null
        New-ItemProperty -LiteralPath $owner -Name ExtensionId -Value $id -PropertyType String | Out-Null
        New-ItemProperty -LiteralPath $owner -Name ForceSlot -Value ([string]$slot) -PropertyType String | Out-Null
        New-ItemProperty -LiteralPath $forceList -Name ([string]$slot) -Value "$id;$feedUrl" -PropertyType String | Out-Null
    }
    catch {
        if (Test-Path -LiteralPath $policy) { Remove-Item -LiteralPath $policy -Recurse -Force }
        if (Test-Path -LiteralPath $owner) { Remove-Item -LiteralPath $owner -Recurse -Force }
        throw
    }
}

function Manage-SitePIN([string]$Browser, [string]$Action) {
    $owner = Owner-Path $Browser
    $installation = Get-ItemProperty -LiteralPath $owner
    $id = $installation.ExtensionId
    $policy = Policy-Path $Browser $id
    $slot = $installation.ForceSlot
    $forceList = Join-Path $Browsers[$Browser] 'ExtensionInstallForcelist'
    $feedUrl = Get-FeedUrl
    if ($slot -notmatch '^[1-9][0-9]*$' -or (Get-Item -LiteralPath $forceList).GetValue($slot) -cne "$id;$feedUrl") {
        throw "La politica de instalacion forzada de $Browser cambio. Revisa su pagina de politicas."
    }
    $next = @()
    if ($Action -eq 'aplicar') {
        $file = (Read-Host 'Ruta del archivo sitepin-dominios.json').Trim('"')
        $content = Get-Content -LiteralPath $file -Raw -Encoding UTF8 | ConvertFrom-Json
        if (@($content.PSObject.Properties).Count -ne 1 -or !$content.PSObject.Properties['Domains']) {
            throw 'El archivo debe contener solo la lista Domains.'
        }
        $next = @(Get-Domains $content.Domains)
    }
    Confirm-Pin (Get-ItemProperty -LiteralPath $policy -Name PinVerifier).PinVerifier
    if ($Action -eq 'aplicar') {
        Set-Domains $policy $next
    } else {
        Remove-ItemProperty -LiteralPath $forceList -Name $slot
        Remove-ItemProperty -LiteralPath $policy -Name PinVerifier
        $domains = Join-Path $policy 'Domains'
        if (Test-Path -LiteralPath $domains) { Remove-Item -LiteralPath $domains -Recurse -Force }
        Remove-Item -LiteralPath $owner -Recurse -Force
        $otherInstalled = $Browsers.Keys | Where-Object { Test-Path -LiteralPath (Owner-Path $_) }
        if (!$otherInstalled) {
            foreach ($filename in @('SitePIN.ps1', 'SitePIN.cmd')) {
                $installedFile = Join-Path $HomeDir $filename
                if (Test-Path -LiteralPath $installedFile) { Remove-Item -LiteralPath $installedFile -Force }
            }
            if (Test-Path -LiteralPath $DataDir) { Remove-Item -LiteralPath $DataDir -Recurse -Force }
        }
    }
}

if ($env:OS -ne 'Windows_NT') { throw 'Ejecuta este instalador en Windows.' }
$identity = [Security.Principal.WindowsIdentity]::GetCurrent()
$principal = [Security.Principal.WindowsPrincipal]::new($identity)
if (!$principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    if ($Elevado) { throw 'Se requieren permisos de administrador.' }
    Start-Process powershell.exe -Verb RunAs -ArgumentList ('-NoProfile -ExecutionPolicy Bypass -File "{0}" -Elevado' -f $PSCommandPath)
    exit
}

$mutex = [Threading.Mutex]::new($false, 'Global\SitePIN.Policy')
$locked = $false
try {
    try { $locked = $mutex.WaitOne(0) }
    catch [Threading.AbandonedMutexException] { $locked = $true }
    if (!$locked) { throw 'El administrador de SitePIN ya esta abierto.' }

    $options = [ordered]@{}
    $next = 1
    foreach ($name in $Browsers.Keys) {
        if (Test-Path -LiteralPath (Owner-Path $name)) {
            $options[[string]$next] = @{ Browser = $name; Action = 'aplicar' }; $next++
            $options[[string]$next] = @{ Browser = $name; Action = 'desinstalar' }; $next++
        } else {
            $options[[string]$next] = @{ Browser = $name; Action = 'instalar' }; $next++
        }
    }
    $labels = foreach ($key in $options.Keys) {
        $option = $options[$key]
        switch ($option.Action) {
            'instalar'    { "$key. Instalar SitePIN en $($option.Browser)" }
            'aplicar'     { "$key. Aplicar cambios de dominios ($($option.Browser))" }
            'desinstalar' { "$key. Desinstalar ($($option.Browser))" }
        }
    }
    $choice = Read-Host (($labels -join ' | ') + ' | Enter. Salir')
    if (!$options.Contains($choice)) { exit }
    $selected = $options[$choice]
    switch ($selected.Action) {
        'instalar'    { Install-SitePIN $selected.Browser }
        'aplicar'     { Manage-SitePIN $selected.Browser 'aplicar' }
        'desinstalar' { Manage-SitePIN $selected.Browser 'desinstalar' }
    }
    $policyPage = if ($selected.Browser -eq 'Vivaldi') { 'vivaldi://policy' } else { 'chrome://policy' }
    Write-Host "Operacion completada. Abre $policyPage y vuelve a cargar las politicas."
} catch {
    Write-Host $_.Exception.Message -ForegroundColor Red
} finally {
    if ($locked) { $mutex.ReleaseMutex() }
    $mutex.Dispose()
    [void](Read-Host 'Pulsa Enter para cerrar')
}
