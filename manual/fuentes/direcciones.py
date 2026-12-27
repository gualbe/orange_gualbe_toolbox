# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_toolbox. See the LICENSE and NOTICE files for details.
"""Comprueba que siguen valiendo los enlaces directos a la web publicada (la de origin/main).

Uso: direcciones.py <carpeta de la web>. Sale con 1 si falta alguna página, ancla o descarga. Se
arregla en manual_web.py, con RUTAS y ANCLAS. Lo llama montar.sh."""
import os
import re
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WEB = sys.argv[1]


def git(*args):
    return subprocess.run(["git", "-C", REPO, *args], capture_output=True, text=True, encoding="utf-8")


def anclas(html):
    return set(re.findall(r'\bid="([^"]+)"', html))


lista = git("-c", "core.quotePath=false", "ls-tree", "-r", "--name-only", "origin/main", "docs")
if lista.returncode or not lista.stdout:
    sys.exit("direcciones: no se puede leer la web publicada (origin/main): haz git fetch")
faltan, n = [], 0
for ruta in lista.stdout.splitlines():
    local = ruta[len("docs/"):]
    if not local.endswith(".html") and not local.startswith("descargas/"):
        continue
    if local.endswith(".docx"):     # el Word ya no se publica, a propósito (0.11.0)
        continue
    n += 1
    if not os.path.isfile(os.path.join(WEB, local)):
        faltan.append(local)
    elif local.endswith(".html"):
        with open(os.path.join(WEB, local), encoding="utf-8") as f:
            nuevas = anclas(f.read())
        faltan += [f"{local}#{a}" for a in sorted(anclas(git("show", "origin/main:" + ruta).stdout) - nuevas)]
for x in faltan:
    print("  MAL ya no existe:", x)
print(f"direcciones publicadas: {n}, " + (f"{len(faltan)} perdidas" if faltan else "todas siguen valiendo"))
sys.exit(1 if faltan else 0)
