#!/usr/bin/env python3
"""Construye el instalador de Ubuntu con una clave de firma de SitePIN."""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import tarfile
import tempfile
from pathlib import Path
from xml.etree.ElementTree import Element, SubElement, tostring

PROJECT = Path(__file__).resolve().parents[1]
FEED = "file:///opt/sitepin"
HEADER = rb"""#!/bin/sh
set -eu
if [ "$(id -u)" != 0 ]; then
  printf 'Ejecuta el instalador con sudo desde una terminal.\n' >&2
  exit 1
fi
browser=${1:-}
if [ -z "$browser" ]; then
  printf 'Navegador (vivaldi/chrome): '
  read -r browser
fi
case "$browser" in
  vivaldi|chrome) ;;
  *) printf 'Elige vivaldi o chrome.\n' >&2; exit 1 ;;
esac
work=$(mktemp -d)
trap 'rm -r -- "$work"' EXIT
start=$(awk '/^__SITEPIN_ARCHIVE__$/ {print NR + 1; exit}' "$0")
tail -n +"$start" "$0" | tar --no-same-owner --no-same-permissions -xz -C "$work"
python3 -I "$work/vivaldi-dominios.py" --navegador "$browser" instalar "$work"
exit 0
__SITEPIN_ARCHIVE__
"""


def build(browser, key, output):
    public = subprocess.check_output(["openssl", "pkey", "-in", str(key), "-pubout", "-outform", "DER"])
    identifier = hashlib.sha256(public).hexdigest()[:32].translate(str.maketrans("0123456789abcdef", "abcdefghijklmnop"))
    with tempfile.TemporaryDirectory(prefix="sitepin-build-") as temporary:
        work = Path(temporary)
        extension = work / "sitepin"
        shutil.copytree(PROJECT / "extension", extension)
        manifest_path = extension / "manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["update_url"] = FEED + "/updates.xml"
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        subprocess.run([
            browser, "--user-data-dir=" + str(work / "profile"), "--pack-extension=" + str(extension),
            "--pack-extension-key=" + str(key),
        ], check=True)
        package = work / "sitepin.crx"
        with package.open("rb") as signed:
            if signed.read(8) != b"Cr24\x03\0\0\0":
                raise ValueError("El navegador no generó un paquete CRX3 válido.")

        updates = Element("gupdate", xmlns="http://www.google.com/update2/response", protocol="2.0")
        app = SubElement(updates, "app", appid=identifier)
        SubElement(app, "updatecheck", codebase=FEED + "/sitepin.crx", version=manifest["version"])
        (work / "updates.xml").write_bytes(tostring(updates, encoding="utf-8", xml_declaration=True))
        (work / "extension-id").write_text(identifier, encoding="ascii")
        shutil.copyfile(PROJECT / "tools/vivaldi-dominios.py", work / "vivaldi-dominios.py")

        with output.open("xb") as installer:
            installer.write(HEADER)
            with tarfile.open(fileobj=installer, mode="w|gz") as archive:
                for filename in ("sitepin.crx", "updates.xml", "extension-id", "vivaldi-dominios.py"):
                    archive.add(work / filename, arcname=filename)
    os.chmod(output, 0o755)
    print(f"{output} · SitePIN {manifest['version']} · {identifier}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser", default="vivaldi")
    parser.add_argument("--key", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    build(args.browser, args.key.resolve(), args.output)
