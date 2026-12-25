#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
"""Rehace la copia del catálogo de gualbe/datasets que lleva el paquete.

El widget Gualbe Datasets la usa la primera vez que se abre y cuando GitHub no
responde o limita las consultas (60 por hora y por red). Guarda la lista de archivos,
los `catalogo.csv`, los nombres de las fichas del libro (no su contenido) y un resumen de
lo que hay en cada ZIP (cuántas imágenes y tablas), que se lee por trozos, sin descargarlos.

    /Applications/Orange.app/Contents/MacOS/python assets/generar_catalogo.py
"""
import concurrent.futures
import gzip
import io
import json
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

from orangecontrib.orange_gualbe_toolbox.widgets import _gds_book as libro  # noqa: E402
from orangecontrib.orange_gualbe_toolbox.widgets import _gds_engine as motor  # noqa: E402
from orangecontrib.orange_gualbe_toolbox.widgets._fileimport import Progress  # noqa: E402


def resumen(blob):
    remoto = motor.RemoteFile(motor.GITHUB.file_url(blob.path), blob.size, Progress())
    with motor.open_zip(io.BufferedReader(remoto, motor.BLOCK)) as archivo:
        return blob.sha, motor.read_archive(archivo).summary()


def main():
    datos = motor.fetch_payload(motor.GITHUB, Progress())
    datos.pop("etag")  # es de quien pregunta: cada instalación tendrá la suya
    datos["book"] = libro.fetch_slugs(motor.GITHUB, Progress())
    zips = [blob for blob in motor._payload_blobs(datos) if blob.path.endswith(".zip")]
    with concurrent.futures.ThreadPoolExecutor(6) as grupo:
        datos["zips"] = dict(sorted(grupo.map(resumen, zips)))
    texto = json.dumps(datos, ensure_ascii=False, separators=(",", ":"))
    with open(motor.SNAPSHOT, "wb") as salida, \
            gzip.GzipFile(fileobj=salida, mode="wb", mtime=0, filename="") as comprimido:
        comprimido.write(texto.encode("utf-8"))
    print(f"{len(datos['files'])} archivos, {len(zips)} ZIP, {len(datos['book'])} fichas, {datos['date']}: "
          f"{os.path.getsize(motor.SNAPSHOT) // 1024} KB")


if __name__ == "__main__":
    main()
