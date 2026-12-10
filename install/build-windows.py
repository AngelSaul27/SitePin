#!/usr/bin/env python3
"""Empaqueta el administrador de SitePIN para Windows."""

import argparse
import zipfile
from pathlib import Path

WINDOWS_DIR = Path(__file__).resolve().parent / "windows"


def build(output):
    with zipfile.ZipFile(output, "x", compression=zipfile.ZIP_DEFLATED) as archive:
        for filename in ("SitePIN.cmd", "SitePIN.ps1"):
            archive.write(WINDOWS_DIR / filename, arcname=filename)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        build(args.output)
    except FileExistsError:
        parser.exit(1, f"{args.output} ya existe. Elige otra ruta de salida.\n")
    print(args.output)
