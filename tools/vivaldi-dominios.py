#!/usr/bin/env python3
"""Administra la instalación forzada de SitePIN en Ubuntu."""

import argparse
import fcntl
import getpass
import hashlib
import hmac
import json
import os
import re
import shutil
import stat
import sys
import tempfile
from pathlib import Path

POLICIES = {
    "vivaldi": Path("/etc/vivaldi/policies/managed/sitepin.json"),
    "chrome": Path("/etc/opt/chrome/policies/managed/sitepin.json"),
}
UPDATE_URL = "file:///opt/sitepin/updates.xml"
INSTALL_DIR = Path("/opt/sitepin")
LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?")


def normalized_domain(value):
    value = value.strip()
    prefix = "=" if value.startswith("=") else ""
    domain = value.removeprefix(prefix).strip().lower().removesuffix(".")
    labels = domain.split(".")
    if (
        len(labels) < 2
        or len(domain) > 253
        or labels[-1].isdigit()
        or not all(LABEL.fullmatch(part) for part in labels)
    ):
        raise ValueError("Escribe un nombre de dominio sin URL ni comodines. Para IDN usa Punycode.")
    return prefix + domain


def forced_configuration(policy):
    return policy["3rdparty"]["extensions"][extension_id(policy)]


def extension_id(policy):
    installed = [
        entry.split(";", 1)[0]
        for entry in policy.get("ExtensionInstallForcelist", [])
        if entry.endswith(";" + UPDATE_URL)
    ]
    if len(installed) != 1 or not re.fullmatch(r"[a-p]{32}", installed[0]):
        raise ValueError("No se encontró una instalación forzada local de SitePIN en esta política.")
    try:
        config = policy["3rdparty"]["extensions"][installed[0]]
    except KeyError:
        raise ValueError("La extensión forzada no tiene una configuración administrada.") from None
    domains = config.get("Domains")
    verifier = config.get("PinVerifier")
    if not isinstance(domains, list) or not all(isinstance(domain, str) for domain in domains):
        raise ValueError("La política contiene una lista de dominios inválida.")
    if not isinstance(verifier, str) or not re.fullmatch(r"[0-9a-f]{32}:[0-9a-f]{64}", verifier):
        raise ValueError("La política no tiene un verificador de PIN válido.")
    return installed[0]


def proposed_domains(value):
    domains = value.get("Domains") if isinstance(value, dict) and set(value) == {"Domains"} else None
    if not isinstance(domains, list) or len(domains) > 64 or not all(isinstance(item, str) for item in domains):
        raise ValueError("El archivo debe contener una lista de hasta 64 dominios.")
    return list(dict.fromkeys(normalized_domain(item) for item in domains))


def valid_pin(pin, verifier):
    if not re.fullmatch(r"[0-9]{8,20}", pin):
        return False
    salt, expected = (bytes.fromhex(part) for part in verifier.split(":"))
    actual = hashlib.pbkdf2_hmac("sha256", pin.encode("ascii"), salt, 600_000)
    return hmac.compare_digest(actual, expected)


def write_policy(path, data):
    metadata = path.stat() if path.exists() else None
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=path.parent.parent, prefix=".sitepin-", delete=False
    ) as stream:
        temporary = Path(stream.name)
        try:
            if metadata:
                os.fchown(stream.fileno(), metadata.st_uid, metadata.st_gid)
            os.fchmod(stream.fileno(), stat.S_IMODE(metadata.st_mode) if metadata else 0o644)
            json.dump(data, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


def edit_policy(path, operation, value, read_pin):
    directory = os.open(path.parent, os.O_DIRECTORY | os.O_RDONLY)
    try:
        fcntl.flock(directory, fcntl.LOCK_EX)
        policy = json.loads(path.read_text(encoding="utf-8"))
        config = forced_configuration(policy)
        domains = config["Domains"]
        if not valid_pin(read_pin(), config["PinVerifier"]):
            raise ValueError("PIN incorrecto.")
        if operation == "agregar":
            if value in domains:
                raise ValueError("El dominio ya está en la lista.")
            if len(domains) >= 64:
                raise ValueError("La lista admite hasta 64 dominios.")
            config["Domains"] = [*domains, value]
        elif operation == "quitar":
            if value not in domains:
                raise ValueError("El dominio no está en la lista.")
            config["Domains"] = [saved for saved in domains if saved != value]
        elif operation == "aplicar":
            config["Domains"] = proposed_domains(value)
        elif operation == "desinstalar":
            remove_policy(path, policy, extension_id(policy))
            return
        write_policy(path, policy)
    finally:
        os.close(directory)


def remove_policy(path, policy, installed):
    policy["ExtensionInstallForcelist"].remove(installed + ";" + UPDATE_URL)
    del policy["3rdparty"]["extensions"][installed]
    if not policy["ExtensionInstallForcelist"]:
        del policy["ExtensionInstallForcelist"]
    if not policy["3rdparty"]["extensions"]:
        del policy["3rdparty"]["extensions"]
    if not policy["3rdparty"]:
        del policy["3rdparty"]
    if policy:
        write_policy(path, policy)
    else:
        path.unlink()


def copy_install_file(source, destination, mode):
    with tempfile.NamedTemporaryFile(dir=destination.parent, delete=False) as stream:
        temporary = Path(stream.name)
        try:
            with source.open("rb") as package:
                shutil.copyfileobj(package, stream)
            os.fchmod(stream.fileno(), mode)
            stream.flush()
            os.fsync(stream.fileno())
            temporary.replace(destination)
        finally:
            temporary.unlink(missing_ok=True)


def install(path, bundle):
    installed = (bundle / "extension-id").read_text(encoding="ascii").strip()
    if not re.fullmatch(r"[a-p]{32}", installed):
        raise ValueError("El paquete contiene un ID de extensión inválido.")
    if path.exists():
        existing = json.loads(path.read_text(encoding="utf-8"))
        if extension_id(existing) != installed:
            raise ValueError("El paquete usa una firma distinta a la de la instalación actual.")
    else:
        existing = None

    # The package in /opt is shared by the two supported browsers.
    for other in POLICIES.values():
        if other == path or not other.exists():
            continue
        policy = json.loads(other.read_text(encoding="utf-8"))
        if any(entry.endswith(";" + UPDATE_URL) for entry in policy.get("ExtensionInstallForcelist", [])):
            if extension_id(policy) != installed:
                raise ValueError("El otro navegador comparte /opt/sitepin y usa otra firma.")

    if existing is None:
        entries = input("Sitios separados por coma (usa = para un sitio exacto): ").split(",")
        domains = proposed_domains({"Domains": [entry for entry in entries if entry.strip()]})
        if not domains:
            raise ValueError("Agrega al menos un sitio para instalar SitePIN.")
        pin = getpass.getpass("Crea un PIN de 8 a 20 dígitos: ")
        if not re.fullmatch(r"[0-9]{8,20}", pin) or pin != getpass.getpass("Confirma el PIN: "):
            raise ValueError("El PIN no es válido o la confirmación no coincide.")
        salt = os.urandom(16)
        digest = hashlib.pbkdf2_hmac("sha256", pin.encode("ascii"), salt, 600_000)
        policy = {
            "ExtensionInstallForcelist": [installed + ";" + UPDATE_URL],
            "3rdparty": {"extensions": {installed: {"Domains": domains, "PinVerifier": salt.hex() + ":" + digest.hex()}}},
        }
    else:
        if not valid_pin(getpass.getpass("PIN actual: "), forced_configuration(existing)["PinVerifier"]):
            raise ValueError("PIN incorrecto.")

    INSTALL_DIR.mkdir(mode=0o755, exist_ok=True)
    for filename, mode in (("sitepin.crx", 0o644), ("vivaldi-dominios.py", 0o755), ("updates.xml", 0o644)):
        copy_install_file(bundle / filename, INSTALL_DIR / filename, mode)
    if existing is None:
        path.parent.mkdir(mode=0o755, parents=True, exist_ok=True)
        if path.exists():
            raise ValueError("Se creó otra política durante la instalación.")
        write_policy(path, policy)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--navegador", choices=POLICIES, default="vivaldi")
    actions = parser.add_subparsers(dest="operation", required=True)
    actions.add_parser("listar", help="muestra los dominios registrados en la política")
    actions.add_parser("aplicar", help="aplica una lista descargada desde SitePIN").add_argument("archivo", type=Path)
    actions.add_parser("instalar", help="instala o actualiza un paquete firmado").add_argument("paquete", type=Path)
    actions.add_parser("desinstalar", help="retira la política de SitePIN con el PIN actual")
    for operation in ("agregar", "quitar"):
        actions.add_parser(operation).add_argument(
            "dominio", help="ejemplo.com incluye sus subdominios; =ejemplo.com bloquea solo ese nombre"
        )
    args = parser.parse_args()
    path = POLICIES[args.navegador]

    try:
        if args.operation == "listar":
            config = forced_configuration(json.loads(path.read_text(encoding="utf-8")))
            print("\n".join(config["Domains"]) or "La lista está vacía.")
            return 0
        if os.geteuid() != 0 or not sys.stdin.isatty():
            raise ValueError("Ejecuta el comando con sudo desde una terminal interactiva.")
        if args.operation == "instalar":
            install(path, args.paquete)
        else:
            value = None
            if args.operation == "aplicar":
                value = json.loads(args.archivo.read_text(encoding="utf-8"))
            elif args.operation in {"agregar", "quitar"}:
                value = normalized_domain(args.dominio)
            edit_policy(path, args.operation, value, lambda: getpass.getpass("PIN actual: "))
        print(f"Operación completada. Recarga las políticas en {args.navegador}://policy.")
        return 0
    except (OSError, ValueError) as error:
        print(error, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
