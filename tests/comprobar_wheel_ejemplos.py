# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_toolbox. See the LICENSE and NOTICE files for details.

"""Comprueba que Orange descubre y abre los ejemplos desde el wheel, no desde el repo.

Uso, con el Python de Orange: python tests/comprobar_wheel_ejemplos.py <fichero.whl>

Instala el wheel en una carpeta temporal que va antes que la app en ``sys.path``: ni toca
la app ni usa el código del repo. No se llama ``test_*.py`` porque necesita el wheel.
"""
import os
import shutil
import subprocess
import sys
import tempfile

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def dentro(carpeta):
    sys.path.insert(1, os.path.join(RAIZ, "assets"))
    import ejemplos_lienzo as lienzo
    from generar_ejemplos import EJEMPLOS
    from orangecanvas import config
    from orangecanvas.application import examples

    fallos, encontrados = 0, []
    previstos = {e["fichero"]: e for e in EJEMPLOS}       # sus avisos y sus nodos vacíos
    print("Orange", __import__("Orange").__version__)
    for ejemplo in examples.workflows(config.default):
        ruta = os.path.realpath(ejemplo.abspath())
        if f"{os.sep}{lienzo.PAQUETE}{os.sep}" not in ruta:
            continue
        encontrados.append(ruta)
        esquema, errores, segundos = lienzo.abre(ruta)
        previsto = previstos.get(os.path.basename(ruta), {})
        errores = errores + lienzo.revisa(
            esquema, previsto.get("avisos", ()), previsto.get("vacios", ()))
        modulos = {sys.modules[type(esquema.widget_for_node(n)).__module__].__file__
                   for n in esquema.nodes if lienzo.es_propio(n)}
        if not ruta.startswith(carpeta) or not all(
                os.path.realpath(m).startswith(carpeta) for m in modulos):
            errores.append("no sale del wheel")
        print("  FAIL" if errores else "  ✔", ejemplo.distribution.version, ejemplo.resource,
              f"{segundos:.1f} s", errores or "", flush=True)
        fallos += bool(errores)
    esperados = len([f for f in os.listdir(lienzo.CARPETA) if f.endswith(".ows")])
    if len(encontrados) != esperados:
        print(f"  FAIL Orange descubre {len(encontrados)} ejemplos y hay {esperados}")
        fallos += 1
    lienzo.termina(1 if fallos else 0)


def main():
    carpeta = os.path.realpath(tempfile.mkdtemp(prefix="wheel_"))
    try:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--no-deps", "--no-compile",
                        "--disable-pip-version-check", "--target", carpeta,
                        os.path.abspath(sys.argv[1])], check=True, cwd=carpeta)
        entorno = dict(os.environ, PYTHONPATH=carpeta, EJEMPLOS_INSTALADO="1",
                       PYTHONNOUSERSITE="1", PYTHONDONTWRITEBYTECODE="1")
        return subprocess.run([sys.executable, os.path.abspath(__file__), "--dentro", carpeta],
                              env=entorno, cwd=carpeta, check=False).returncode
    finally:
        shutil.rmtree(carpeta, ignore_errors=True)


if __name__ == "__main__":
    if sys.argv[1] == "--dentro":
        dentro(sys.argv[2])
    sys.exit(main())
