# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_toolbox. See the LICENSE and NOTICE files for details.
"""Figuras del manual a partir de cap/: recorta, numera y marca. Lo llama montar.sh."""
from PIL import Image, ImageDraw, ImageFont
import os
CAP = os.path.dirname(os.path.abspath(__file__)) + "/cap"; FIG = os.environ["TRABAJO"] + "/fig"
os.makedirs(FIG, exist_ok=True)
F = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
def fig(sal, ent, crop=None, marcas=(), marco=True, maxw=1900, caja=None):
    i = Image.open(f"{CAP}/{ent}.png").convert("RGB"); W, H = i.size
    d = ImageDraw.Draw(i)
    r = int(W * .0135)
    for n, (x, y) in enumerate(marcas, 1):
        x, y = int(x * W), int(y * H); d.ellipse((x - r - 4, y - r - 4, x + r + 4, y + r + 4), fill="white"); d.ellipse((x - r, y - r, x + r, y + r), fill="#C2410C")
        f = ImageFont.truetype(F, int(r * 1.35)); d.text((x, y), str(n), fill="white", font=f, anchor="mm")
    if caja:
        for (a, b, c, e) in caja: d.rounded_rectangle((a * W, b * H, c * W, e * H), 14, outline="#C2410C", width=6)
    if crop: i = i.crop((int(crop[0] * W), int(crop[1] * H), int(crop[2] * W), int(crop[3] * H)))
    if i.width > maxw: i = i.resize((maxw, int(i.height * maxw / i.width)), Image.LANCZOS)
    if marco: ImageDraw.Draw(i).rectangle((0, 0, i.width - 1, i.height - 1), outline="#B8BDC9", width=2)
    i.save(f"{FIG}/{sal}.png", optimize=True)
def recorta_blanco(ent):
    from PIL import ImageChops
    i = Image.open(f"{CAP}/{ent}.png").convert("RGB"); b = ImageChops.difference(i, Image.new("RGB", i.size, "white")).getbbox(); m = 20
    i = i.crop((max(b[0] - m, 0), max(b[1] - m, 0), min(b[2] + m, i.width), min(b[3] + m, i.height)))
    if i.width > 1900: i = i.resize((1900, int(i.height * 1900 / i.width)), Image.LANCZOS)
    i.save(f"{FIG}/{ent}.png", optimize=True)
for n in (1, 3, 4, 5, 6, 7, 8, 9, 10, 11): recorta_blanco(f"e{n}_flujo")
for n in (1, 2, 3, 4, 5): recorta_blanco(f"ejemplo{n}")
recorta_blanco("gd_flujo")
fig("dialogo", "dialogo_enlaces", marco=True)
fig("smote_idea", "smote_idea", marco=False)
fig("e1_mal", "e1_mal", crop=(0, 0, 1, .515), caja=[(.313, .221, .627, .505)])
fig("e1_vent", "e1_bien", marcas=[(.283, .022), (.283, .135), (.283, .235), (.98, .035), (.40, .135), (.55, .525), (.283, .943)])
fig("e1_col", "e1_bien", crop=(.31, 0, 1, .515))
fig("e1_av", "e1_bien", crop=(0, .21, .30, .755), caja=[(.004, .435, .2985, .475), (.004, .515, .2985, .554)])
fig("e2_a", "e2_a", crop=(0, 0, 1, .56)); fig("e2_b", "e2_b")
fig("e3_vent", "e3_final", marcas=[(.232, .022), (.232, .125), (.232, .455), (.232, .665), (.232, .855), (.38, .028), (.82, .985)])
fig("e3_busca", "e3_busca", crop=(0, .11, 1, .75), caja=[(.004, .145, .235, .441)])
fig("e3_dist", "e3_dist")
fig("e4", "e4_final", crop=(0, 0, .845, .44), caja=[(.265, .004, .385, .043)])
fig("e5_error", "e5_error", caja=[(.155, .955, .98, .997)]); fig("e5_vent", "e5_final", marcas=[(.262, .024), (.262, .127), (.262, .24), (.262, .53), (.93, .04), (.93, .79)], crop=(0, 0, 1, .84))
fig("e6_smote", "e6_smote", crop=(.29, 0, 1, .46))
fig("e6_sin", "e6_sin", crop=(.33, 0, 1, .37)); fig("e6_con", "e6_con", crop=(.33, 0, 1, .37))
fig("e7_vent", "e7_punt", marcas=[(.27, .022), (.27, .59), (.27, .775), (.27, .905), (.965, .03), (.93, .195), (.93, .43)])
for a in ("comp", "rangos", "matriz", "bayes"): fig("e7_" + a, "e7_" + a, crop=(.30, .16, 1, 1 - .055))
fig("informe", "informe0")
fig("e8_import", "e8_import", crop=(.31, 0, 1, .55)); fig("e8_opc", "e8_vent", crop=(0, .44, 328e-3, .885)); fig("e8_vent", "e8_vent", crop=(.335, .03, 1, .84)); fig("e8_horiz", "e8_horiz", crop=(.365, 0, 1, .96))
fig("e9_vent", "e9_tipico", marcas=[(.215, .022), (.215, .165), (.215, .275), (.215, .4), (.215, .545), (.985, .022), (.985, .1), (.985, .565), (.985, .635)], crop=(0, 0, 1, .8))
fig("e9_mov", "e9_mov", crop=(.25, 0, 1, .72)); fig("e10_a", "e10_a", crop=(0, 0, 1, .78)); fig("e10_c", "e10_c", crop=(.25, 0, 1, .73))
fig("e11_ts", "e11_ts", crop=(.31, 0, 1, .48)); fig("e11_riesgo", "e11_riesgo", crop=(.23, 0, 1, .75))
fig("gd_vista", "gd_vista", marcas=[(.195, .022), (.195, .15), (.022, .218), (.482, .022), (.683, .11), (.40, .462), (.602, .473), (.51, .632), (.86, .022)])
fig("gd_tut_flujo", "gd_tut_flujo"); fig("gd_tut_columnas", "gd_tut_columnas"); recorta_blanco("gd_montado")
fig("gd_columnas", "gd_columnas", crop=(.27, .445, 1, .965)); fig("gd_rank", "gd_rank", crop=(.32, 0, .98, .945)); fig("gd_puntos", "gd_puntos", crop=(.36, 0, 1, .94)); fig("gd_i_vista", "gd_i_vista", crop=(.27, 0, 1, .965))
