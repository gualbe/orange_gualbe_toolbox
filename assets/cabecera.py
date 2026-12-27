# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_toolbox. See the LICENSE and NOTICE files for details.

"""Dibuja la cabecera del README: assets/banner.svg.

Fichero común a los add-ons ``orange_gualbe_*``: el icono y el color de la categoría, el nombre del
paquete y su descripción (``description`` de pyproject.toml). Solo usa la biblioteca estándar; el SVG no
depende de nada externo, porque GitHub y PyPI no lo cargarían.

Uso: python3 assets/cabecera.py
"""
import ast
import base64
import os
import re

ASSETS = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(ASSETS)
LETRA = "-apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
ANCHO, ALTO, MARGEN = 1000, 240, 260


def lee(*ruta):
    with open(os.path.join(RAIZ, *ruta), encoding="utf-8") as f:
        return f.read()


def mezcla(color, otro, cuanto):
    a, b = ([int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in (color, otro))
    return "#" + "".join(f"{round(x + (y - x) * cuanto):02X}" for x, y in zip(a, b))


def texto(x, y, frase, cuerpo, color, peso=400):
    frase = frase.replace("&", "&amp;").replace("<", "&lt;")
    return (f'<text x="{x}" y="{y}" font-family="{LETRA}" font-size="{cuerpo}" font-weight="{peso}" '
            f'fill="{color}" dominant-baseline="central">{frase}</text>')


def lineas(frase, cuerpo):
    caben, out = int((ANCHO - MARGEN - 30) / (cuerpo * 0.5)), [""]
    for palabra in frase.split():
        if len(out[-1]) + len(palabra) >= caben:
            out.append("")
        out[-1] = (out[-1] + " " + palabra).strip()
    return out


def main():
    proyecto = lee("pyproject.toml")
    paquete = re.search(r'^name = "(.+)"', proyecto, re.M)[1]
    lema = ast.literal_eval(re.search(r'^description = (".+")', proyecto, re.M)[1])
    widgets = os.path.join("orangecontrib", paquete, "widgets")
    datos = {n.targets[0].id: n.value.value for n in ast.parse(lee(widgets, "__init__.py")).body
             if isinstance(n, ast.Assign) and isinstance(n.value, ast.Constant)}
    color = datos["BACKGROUND"]
    icono = "data:image/svg+xml;base64," + base64.b64encode(lee(widgets, datos["ICON"]).encode()).decode()
    frases = lineas(lema, 21)
    y = 120 - (62 + 30 * len(frases)) / 2 + 23
    cuerpo = [
        f'<rect x="0.5" y="0.5" width="{ANCHO - 1}" height="{ALTO - 1}" rx="16" fill="#FFFFFF" stroke="#D8DEE4"/>',
        f'<circle cx="140" cy="120" r="78" fill="{mezcla(color, "#FFFFFF", 0.5)}" '
        f'stroke="{mezcla(color, "#000000", 0.12)}" stroke-width="3"/>',
        f'<image x="88" y="68" width="104" height="104" href="{icono}" xlink:href="{icono}"/>',
        texto(MARGEN, y, paquete, 46, "#24292F", 700)]
    cuerpo += [texto(MARGEN + 2, y + 50 + 30 * i, f, 21, "#57606A") for i, f in enumerate(frases)]
    with open(os.path.join(ASSETS, "banner.svg"), "w", encoding="utf-8") as f:
        f.write(f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{ANCHO}" '
                f'height="{ALTO}" viewBox="0 0 {ANCHO} {ALTO}" role="img"><title>{paquete}</title>'
                + "".join(cuerpo) + "</svg>\n")
    print("assets/banner.svg:", lema)


if __name__ == "__main__":
    main()
