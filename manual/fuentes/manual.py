# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_toolbox. See the LICENSE and NOTICE files for details.
"""Escribe manual.docx en la carpeta de trabajo: portada, índice y el texto de capitulos.py. Lo
llama montar.sh."""
import runpy

import wdoc
from wdoc import *
# ------------------------------------------------------------- portada
def portada():
    t = tabla_base(1, 1, [ANCHO]); bordes(t); margenes(t, 500, 500); c = t.cell(0, 0); sombra(c, MORADO)
    p = c.paragraphs[0]; p.paragraph_format.space_after = Pt(18); rico(p, "ORANGE DATA MINING · CATEGORÍA «TOOLBOX GUALBE»", "D9D3FA", 10, True)
    p = c.add_paragraph(style="Title"); p.add_run("Toolbox Gualbe")
    p = c.add_paragraph(); p.paragraph_format.space_after = Pt(16); rico(p, "Manual de usuario práctico, con ejercicios paso a paso", "FFFFFF", 17)
    p = c.add_paragraph(); p.paragraph_format.space_after = Pt(0); rico(p, "Add-on orange_gualbe_toolbox, versión 0.10.1", "D9D3FA", 11)
    aire(26)
    ic = ["owgualbedatasets", "owfileimport", "owdatatablepro", "owsmote", "owtestscorepro", "ownomogrampro"]; no = ["Gualbe Datasets", "File Import Pro", "Data Table Pro", "SMOTE", "Test & Score Pro", "Nomogram Pro"]; ve = ["Encontrar", "Importar", "Limpiar", "Balancear", "Evaluar", "Explicar"]
    t = tabla_base(1, 6, [ANCHO / 6] * 6); bordes(t); margenes(t, 60, 40)
    for c, i, n, v in zip(t.rows[0].cells, ic, no, ve):
        p = c.paragraphs[0]; p.alignment = 1; p.paragraph_format.space_after = Pt(6); p.paragraph_format.line_spacing = 1.0; alt(p.add_run().add_picture(f"{CAP}/icono_{i}.png", width=Cm(2.1)), f"Icono de {n}")
        p = c.add_paragraph(); p.alignment = 1; p.paragraph_format.space_after = Pt(0); rico(p, v, MORADO, 12, True); p = c.add_paragraph(); p.alignment = 1; rico(p, n, GRIS, 9)
    aire(26)
    FIG_SIN("e11_flujo", 14.5)
    p = doc.add_paragraph(); p.paragraph_format.space_before = Pt(16); p.alignment = 1; rico(p, "Gualberto Asencio Cortés · Diciembre de 2026", GRIS, 10.5)
def FIG_SIN(n, w):
    p = doc.add_paragraph(); p.alignment = 1; p.paragraph_format.line_spacing = 1.0; alt(p.add_run().add_picture(f"{FIGS}/{n}.png", width=Cm(w)), "Flujo de Orange que se construye en el caso práctico final")
portada()
p = doc.add_paragraph(); p.paragraph_format.page_break_before = True; p.paragraph_format.space_after = Pt(8); rico(p, "Contenido", MORADO, 22, True)
ancla = doc.add_paragraph()

runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "capitulos.py"), vars(wdoc))

# ------------------------------------------------------------- cierre
INDICE(ancla)
for p in list(doc.element.body.iterchildren(qn("w:p"))):   # quita_sep: párrafo vacío antes de un capítulo
    sig = p.getnext()
    if sig is None or sig.tag != qn("w:p"): continue
    e = sig.find(qn("w:pPr") + "/" + qn("w:pStyle"))
    if e is not None and e.get(qn("w:val")) == "Heading1" and len(p.findall(".//" + qn("w:r"))) == 0 and p.find(".//" + qn("w:sectPr")) is None:
        p.getparent().remove(p)
s = doc.sections[0]; s.different_first_page_header_footer = True
for t in doc.styles["Header"].element.iter(qn("w:tabs")): t.getparent().remove(t); break
h = s.header.paragraphs[0]; h.paragraph_format.tab_stops.add_tab_stop(Cm(ANCHO), WD_TAB_ALIGNMENT.RIGHT); rico(h, "Toolbox Gualbe\tManual de usuario práctico", GRIS, 8.5)
b = el("w:pBdr"); b.append(el("w:bottom", val="single", sz=4, space=4, color="C9CDD6")); h._p.get_or_add_pPr().append(b)
f = s.footer.paragraphs[0]; f.alignment = 1; campo(f, "PAGE", "1")
for r in f.runs: r.font.size = Pt(9); r.font.color.rgb = RGBColor.from_string(GRIS)
c = doc.core_properties; c.title = "Toolbox Gualbe: manual de usuario práctico"; c.author = "Gualberto Asencio Cortés"; c.language = "es-ES"; c.subject = "Add-on orange_gualbe_toolbox 0.10.1 para Orange Data Mining"; c.keywords = "Orange, manual, ejercicios"; c.comments = ""
json.dump([list(m) for m in marcas], open(TRABAJO + "/marcas.json", "w"))
for x in (doc.element, doc.styles.element, s.header._element, s.footer._element): ordena(x)
for k, x in enumerate(doc.element.iter("{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}docPr"), 1): x.set("id", str(k)); x.attrib.pop("title", None)
for z in doc.settings.element.iter(qn("w:zoom")): z.set(qn("w:percent"), "100")
doc.save(TRABAJO + "/manual.docx")
