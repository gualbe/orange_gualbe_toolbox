# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_toolbox. See the LICENSE and NOTICE files for details.
"""Páginas del índice, leídas del PDF, y miniaturas para revisar. Lo llama montar.sh.

Uso: paginas.py indice | hojas
"""
import glob, json, os, sys
import pymupdf
from PIL import Image
T = os.environ["TRABAJO"]; d = pymupdf.open(T + "/manual.pdf")
if sys.argv[1] == "indice":
    marcas = json.load(open(T + "/marcas.json")); esquema = [x for x in d.get_toc() if x[0] < 3]
    assert [x[1].strip() for x in esquema] == [t for _, t, _ in marcas], "el esquema del PDF no coincide con los títulos"
    toc = {nombre: x[2] for (_, _, nombre), x in zip(marcas, esquema)}
    antes = json.load(open(T + "/toc.json")) if os.path.exists(T + "/toc.json") else None
    json.dump(toc, open(T + "/toc.json", "w")); print(len(d), "páginas"); sys.exit(0 if antes == toc else 3)   # 3: repetir
os.makedirs(T + "/pag", exist_ok=True)
for viejo in glob.glob(T + "/pag/hoja*.png"): os.remove(viejo)
ims = [Image.frombytes("RGB", (p.width, p.height), p.samples) for p in (x.get_pixmap(dpi=75) for x in d)]; w, h = ims[0].size
for a in range(0, len(ims), 8):
    o = Image.new("RGB", (4 * (w + 8), 2 * (h + 8)), "#666")
    for j, i in enumerate(ims[a:a + 8]): o.paste(i, ((j % 4) * (w + 8), (j // 4) * (h + 8)))
    o.save(f"{T}/pag/hoja{a // 8 + 1}.png")
