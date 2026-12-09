#!/usr/bin/env python3
"""Construye el instalador de Windows firmando el CRX3 directamente en Python.

Chrome y Vivaldi ya no permiten empaquetar una extension en silencio por linea de
comandos ni garantizan que el boton "Empaquetar extension" reuse la clave exacta
que se le indica, asi que este script arma el paquete CRX3 el mismo (zip + firma
RSA-SHA256 con la clave privada) en vez de depender del navegador. Solo necesita
openssl para la firma.

    python build-windows.py --key sitepin.pem --output SitePIN-Windows.zip
"""

import argparse
import hashlib
import json
import shutil
import struct
import subprocess
import tempfile
import zipfile
from pathlib import Path
from xml.etree.ElementTree import Element, SubElement, tostring

PROJECT = Path(__file__).resolve().parents[1]
DATA_DIR = r"C:\ProgramData\SitePIN"
FEED = "file:///" + DATA_DIR.replace("\\", "/")
SIGNATURE_CONTEXT = b"CRX3 SignedData\x00"


def varint(value):
    out = bytearray()
    while True:
        byte = value & 0x7F
        value >>= 7
        if value:
            out.append(byte | 0x80)
        else:
            out.append(byte)
            return bytes(out)


def length_delimited(field_number, data):
    return varint((field_number << 3) | 2) + varint(len(data)) + data


def zip_extension(source_dir):
    buffer = tempfile.SpooledTemporaryFile()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(source_dir.rglob("*")):
            if path.is_file():
                archive.write(path, arcname=path.relative_to(source_dir).as_posix())
    buffer.seek(0)
    return buffer.read()


def sign(key, data):
    with tempfile.NamedTemporaryFile(delete=False) as payload:
        payload.write(data)
        payload_path = Path(payload.name)
    try:
        return subprocess.check_output(["openssl", "dgst", "-sha256", "-sign", str(key), str(payload_path)])
    finally:
        payload_path.unlink(missing_ok=True)


def pack_crx3(source_dir, key):
    public_der = subprocess.check_output(["openssl", "pkey", "-in", str(key), "-pubout", "-outform", "DER"])
    digest = hashlib.sha256(public_der).digest()
    crx_id = digest[:16]
    identifier = digest.hex()[:32].translate(str.maketrans("0123456789abcdef", "abcdefghijklmnop"))

    zip_contents = zip_extension(source_dir)
    signed_data = length_delimited(1, crx_id)
    to_sign = SIGNATURE_CONTEXT + struct.pack("<I", len(signed_data)) + signed_data + zip_contents
    signature = sign(key, to_sign)

    proof = length_delimited(1, public_der) + length_delimited(2, signature)
    header = length_delimited(2, proof) + length_delimited(10000, signed_data)
    crx = b"Cr24" + struct.pack("<I", 3) + struct.pack("<I", len(header)) + header + zip_contents
    return crx, identifier


def build(key, output):
    if output.exists():
        raise SystemExit(f"{output} ya existe. Elige otra ruta de salida.")
    with tempfile.TemporaryDirectory(prefix="sitepin-build-") as temporary:
        work = Path(temporary)
        extension = work / "sitepin"
        shutil.copytree(PROJECT / "extension", extension)
        manifest_path = extension / "manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["update_url"] = FEED + "/updates.xml"
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        crx, identifier = pack_crx3(extension, key)

        updates = Element("gupdate", xmlns="http://www.google.com/update2/response", protocol="2.0")
        app = SubElement(updates, "app", appid=identifier)
        SubElement(app, "updatecheck", codebase=FEED + "/sitepin.crx", version=manifest["version"])

        windows_dir = Path(__file__).resolve().parent / "windows"
        with zipfile.ZipFile(output, "x") as archive:
            archive.writestr("sitepin.crx", crx)
            archive.writestr("updates.xml", tostring(updates, encoding="utf-8", xml_declaration=True))
            archive.writestr("extension-id", identifier)
            archive.write(windows_dir / "SitePIN.ps1", arcname="SitePIN.ps1")
            archive.write(windows_dir / "SitePIN.cmd", arcname="SitePIN.cmd")
    print(f"{output} · SitePIN {manifest['version']} · {identifier}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--key", type=Path, required=True, help="Clave privada PEM (RSA) para firmar el CRX3.")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    build(args.key.resolve(), args.output.resolve())
