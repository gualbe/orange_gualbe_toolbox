# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_toolbox. See the LICENSE and NOTICE files for details.
"""Piezas del documento de Word: estilos, tablas, recuadros, figuras e índice."""
import re, json, os
from docx import Document
from docx.shared import Pt, Cm, RGBColor, Emu
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from PIL import Image
MORADO, TINTA, GRIS = "4B3BB3", "1F2430", "5B6270"
ANCHO = 17.0
CAP = os.path.dirname(os.path.abspath(__file__)) + "/cap"; TRABAJO = os.environ["TRABAJO"]; FIGS = TRABAJO + "/fig"
doc = Document()
def el(tag, **a):
    e = OxmlElement(tag)
    for k, v in a.items(): e.set(qn("w:" + k), str(v))
    return e
s = doc.sections[0]; s.page_width, s.page_height = Cm(21), Cm(29.7); s.left_margin = s.right_margin = Cm(2); s.top_margin = Cm(2.2); s.bottom_margin = Cm(2); s.header_distance = Cm(1.0); s.footer_distance = Cm(.9)
def estilo(n, tam, color=TINTA, neg=False, antes=0, desp=6, sig=False, inter=None, cursiva=False):
    st = doc.styles[n]; f = st.font; f.name = "Arial"; f.size = Pt(tam); f.bold = neg; f.italic = cursiva; f.color.rgb = RGBColor.from_string(color)
    rf = st.element.get_or_add_rPr().get_or_add_rFonts()
    for k in list(rf.attrib): 
        if "Theme" in k: del rf.attrib[k]
    for k in ("ascii", "hAnsi", "cs", "eastAsia"): rf.set(qn("w:" + k), "Arial")
    p = st.paragraph_format; p.space_before, p.space_after = Pt(antes), Pt(desp); p.keep_with_next = sig
    if inter: p.line_spacing = inter
    return st
estilo("Normal", 10.5, desp=6, inter=1.15)
doc.styles["Normal"].element.get_or_add_rPr().append(el("w:lang", val="es-ES", eastAsia="es-ES"))
for l in doc.styles.element.iter(qn("w:lang")): l.set(qn("w:val"), "es-ES")
estilo("Heading 1", 22, MORADO, True, 0, 10, True); estilo("Heading 2", 15, MORADO, True, 18, 6, True); estilo("Heading 3", 12, TINTA, True, 12, 4, True)
estilo("Caption", 9, GRIS, False, 3, 10, cursiva=True); estilo("Title", 34, "FFFFFF", True, 0, 6); estilo("List Bullet", 10.5, desp=3, inter=1.15); estilo("List Number", 10.5, desp=4, inter=1.15)
tb = doc.styles["Title"].element.pPr.find(qn("w:pBdr"))
if tb is not None: doc.styles["Title"].element.pPr.remove(tb)
for n in ("toc 1", "toc 2"):
    from docx.enum.style import WD_STYLE_TYPE
    st = doc.styles.add_style(n, WD_STYLE_TYPE.PARAGRAPH); st.base_style = doc.styles["Normal"]; estilo(n, 11 if n == "toc 1" else 10, neg=n == "toc 1", antes=6 if n == "toc 1" else 0, desp=2)
    st.paragraph_format.tab_stops.add_tab_stop(Cm(ANCHO), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
    if n == "toc 2": st.paragraph_format.left_indent = Cm(.6)
def rico(p, texto, color=None, tam=None, neg=None):
    texto = texto.replace(" %", "\u00a0%")
    for t in re.split(r"(\*\*.+?\*\*|`.+?`|__.+?__)", texto):
        if not t: continue
        if t.startswith("**"): r = p.add_run(t[2:-2]); r.bold = True
        elif t.startswith("__"): r = p.add_run(t[2:-2]); r.italic = True
        elif t.startswith("`"): r = p.add_run(t[1:-1]); r.font.name = "Courier New"; r._element.rPr.rFonts.set(qn("w:cs"), "Courier New"); r.font.size = Pt((tam or 10.5) - .5); r.font.color.rgb = RGBColor.from_string("3A2C99"); r._element.rPr.append(el("w:noProof"))
        else: r = p.add_run(t)
        if color: r.font.color.rgb = RGBColor.from_string(color)
        if tam and not t.startswith("`"): r.font.size = Pt(tam)
        if neg: r.bold = True
    return p
def P(t, **k):
    p = doc.add_paragraph(); rico(p, t); 
    if k.get("sig"): p.paragraph_format.keep_with_next = True
    return p
def B(*ts):
    for t in ts: rico(doc.add_paragraph(style="List Bullet"), t)
_num = [0]
def campo(p, codigo, cache, **fmt):
    for tipo in ("begin", None, "separate", "t", "end"):
        r = p.add_run()
        if tipo is None: i = el("w:instrText"); i.set("{http://www.w3.org/XML/1998/namespace}space", "preserve"); i.text = f" {codigo} "; r._element.append(i)
        elif tipo == "t": r.text = cache
        else: r._element.append(el("w:fldChar", fldCharType=tipo))
def numeros():
    """Una lista numerada nueva que empieza en 1."""
    n = doc.part.numbering_part.element; est = doc.styles["List Number"].element.pPr.numPr.numId.val
    abs_id = [x for x in n.findall(qn("w:num")) if x.get(qn("w:numId")) == str(est)][0].find(qn("w:abstractNumId")).get(qn("w:val"))
    nuevo = max(int(x.get(qn("w:numId"))) for x in n.findall(qn("w:num"))) + 1
    x = el("w:num", numId=nuevo); x.append(el("w:abstractNumId", val=abs_id)); o = el("w:lvlOverride", ilvl=0); o.append(el("w:startOverride", val=1)); x.append(o); n.append(x); return nuevo
class Pasos:
    def __init__(self): self.id = numeros()
    def __call__(self, *ts):
        for t in ts:
            p = doc.add_paragraph(style="List Number"); pr = p._p.get_or_add_pPr(); q = el("w:numPr"); q.append(el("w:ilvl", val=0)); q.append(el("w:numId", val=self.id)); pr.append(q); rico(p, t); ultimo = p
        return ultimo
marcas = []; TOC = json.load(open(TRABAJO + "/toc.json")) if os.path.exists(TRABAJO + "/toc.json") else {}
def H(t, n):
    p = doc.add_heading(t, n)
    if n == 1: p.paragraph_format.page_break_before = True
    if n < 3:
        i = len(marcas) + 1; nom = f"_Toc9{i:05d}"; a = el("w:bookmarkStart", id=i, name=nom); b = el("w:bookmarkEnd", id=i); p._p.insert(1 if p._p.pPr is not None else 0, a); p._p.append(b); marcas.append((n, t, nom))
    return p
def sombra(c, color): c._tc.get_or_add_tcPr().append(el("w:shd", val="clear", color="auto", fill=color))
def bordes(t, **lados):
    pr = t._tbl.tblPr; b = el("w:tblBorders")
    for l in ("top", "left", "bottom", "right", "insideH", "insideV"):
        v = lados.get(l); b.append(el("w:" + l, val="single", sz=v[0], space=0, color=v[1]) if v else el("w:" + l, val="nil"))
    pr.append(b)
def margenes(t, a=80, h=120):
    m = el("w:tblCellMar")
    for l, v in (("top", a), ("left", h), ("bottom", a), ("right", h)): m.append(el("w:" + l, w=v, type="dxa"))
    t._tbl.tblPr.append(m)
def tabla_base(f, c, anchos):
    t = doc.add_table(f, c); t.alignment = WD_TABLE_ALIGNMENT.CENTER; t.autofit = False
    for g, w in zip(t._tbl.tblGrid.findall(qn("w:gridCol")), anchos): g.set(qn("w:w"), str(int(w * 567)))
    for r in t.rows:
        r._tr.get_or_add_trPr().append(el("w:cantSplit"))
        for x, w in zip(r.cells, anchos): x.width = Cm(w)
    return t
def aire(pt=6):
    p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(0); p.paragraph_format.line_spacing = Pt(pt); return p
def T(cab, filas, anchos, tam=9.5):
    t = tabla_base(len(filas) + 1, len(cab), anchos); bordes(t, top=(6, "C9CDD6"), bottom=(6, "C9CDD6"), insideH=(4, "DDE0E8")); margenes(t, 60, 100)
    t.rows[0]._tr.get_or_add_trPr().append(el("w:tblHeader"))
    for i, fila in enumerate([cab] + filas):
        for j, x in enumerate(fila):
            c = t.cell(i, j); c.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER; p = c.paragraphs[0]; p.paragraph_format.space_after = Pt(0); p.paragraph_format.line_spacing = 1.08
            if i == 0: sombra(c, MORADO); rico(p, x, "FFFFFF", tam, True); p.paragraph_format.keep_with_next = True
            else:
                if i % 2 == 0: sombra(c, "F6F5FC")
                rico(p, x, tam=tam)
                if len(filas) <= 9 and i < len(filas): p.paragraph_format.keep_with_next = True
    aire(8); return t
def CODIGO(*lineas):
    t = tabla_base(1, 1, [ANCHO]); bordes(t); margenes(t, 90, 140); sombra(t.cell(0, 0), "F3F4F7")
    for k, x in enumerate(lineas):
        q = t.cell(0, 0).paragraphs[0] if k == 0 else t.cell(0, 0).add_paragraph(); q.paragraph_format.space_after = Pt(1); rico(q, f"`{x}`", tam=9.5)
    aire(8)
CAJAS = {"consejo": ("Consejo", "2E7D4F", "EDF7F0"), "atencion": ("Atención", "C2410C", "FDF1EA"), "comprueba": ("Comprueba el resultado", "1D5FA8", "EBF3FB"), "reto": ("Reto", MORADO, "F1EFFC"), "idea": ("Qué has aprendido", "5B6270", "F3F4F7")}
def caja(tipo, *textos, titulo=None):
    n, col, fondo = CAJAS[tipo]; t = tabla_base(1, 1, [ANCHO]); bordes(t, left=(36, col)); margenes(t, 100, 180); c = t.cell(0, 0); sombra(c, fondo)
    p = c.paragraphs[0]; p.paragraph_format.space_after = Pt(2); p.paragraph_format.keep_with_next = True; rico(p, titulo or n, col, 10.5, True)
    for k, x in enumerate(textos):
        p = c.add_paragraph(); p.paragraph_format.space_after = Pt(2); p.paragraph_format.keep_with_next = k < len(textos) - 1
        if x.startswith("- "): p.paragraph_format.left_indent = Cm(.5); p.paragraph_format.first_line_indent = Cm(-.35); x = "•  " + x[2:]
        rico(p, x, tam=10)
    aire(8)
_f = [0]
def alt(shape, texto): d = shape._inline.docPr; d.set("descr", texto); d.set("title", "")
def FIG(nombre, pie, ancho=ANCHO):
    _f[0] += 1; r = f"{FIGS}/{nombre}.png"; w, h = Image.open(r).size; ancho = min(ancho, 16.8, 20.5 * w / h)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.keep_with_next = True; p.paragraph_format.space_before = Pt(4); p.paragraph_format.space_after = Pt(2); p.paragraph_format.line_spacing = 1.0
    alt(p.add_run().add_picture(r, width=Cm(ancho)), re.sub(r"[*_`]", "", pie))
    c = doc.add_paragraph(style="Caption"); c.alignment = WD_ALIGN_PARAGRAPH.CENTER; r = c.add_run("Figura "); r.bold = True; campo(c, "SEQ Figura \\* ARABIC", str(_f[0])); c.runs[-2].bold = True; rico(c, ". " + pie)
def FIG2(a, b, pie, wa, wb):
    _f[0] += 1; t = tabla_base(1, 2, [wa + .3, wb + .3]); bordes(t); margenes(t, 0, 60)
    for c, (n, w) in zip(t.rows[0].cells, ((a, wa), (b, wb))):
        c.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER; p = c.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.keep_with_next = True; p.paragraph_format.space_after = Pt(2); p.paragraph_format.line_spacing = 1.0; alt(p.add_run().add_picture(f"{FIGS}/{n}.png", width=Cm(w)), re.sub(r"[*_`]", "", pie))
    c = doc.add_paragraph(style="Caption"); c.alignment = WD_ALIGN_PARAGRAPH.CENTER; c.add_run("Figura ").bold = True; campo(c, "SEQ Figura \\* ARABIC", str(_f[0])); rico(c, ". " + pie)
def LEYENDA(*xs, tam=9.5):
    """Leyenda de una captura numerada, en dos columnas."""
    m = (len(xs) + 1) // 2; t = tabla_base(m, 4, [.8, 7.7, .8, 7.7]); bordes(t); margenes(t, 40, 60)
    for k, x in enumerate(xs):
        f, c = k % m, 2 * (k // m); a = t.cell(f, c).paragraphs[0]; a.alignment = WD_ALIGN_PARAGRAPH.CENTER; rico(a, str(k + 1), "C2410C", 11, True); b = t.cell(f, c + 1).paragraphs[0]; rico(b, x, tam=tam)
        for q in (a, b): q.paragraph_format.space_after = Pt(0); q.paragraph_format.line_spacing = 1.08; q.paragraph_format.keep_with_next = f < m - 1
    aire(8)
def FICHA(icono, sirve, entra, sale):
    t = tabla_base(1, 2, [3.2, 13.8]); bordes(t); margenes(t, 140, 160)
    a, b = t.rows[0].cells; sombra(a, "F1EFFC"); sombra(b, "F1EFFC"); a.vertical_alignment = b.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    p = a.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_after = Pt(0); p.paragraph_format.line_spacing = 1.0; alt(p.add_run().add_picture(f"{CAP}/icono_{icono}.png", width=Cm(2.3)), "Icono del widget")
    for k, x in enumerate((sirve, "**Entradas:** " + entra, "**Salidas:** " + sale)):
        p = b.paragraphs[0] if k == 0 else b.add_paragraph(); p.paragraph_format.space_after = Pt(4 if k < 2 else 0); rico(p, x, tam=10.5 if k == 0 else 9.5)
    aire(8)
def EJER(n, titulo, objetivo, datos, nivel):
    p = H(f"Ejercicio {n}. {titulo}", 2)
    t = tabla_base(1, 3, [8.4, 5.6, 3.0]); bordes(t, top=(8, MORADO), bottom=(4, "C9CDD6")); margenes(t, 70, 100)
    for c, (k, v) in zip(t.rows[0].cells, (("Objetivo", objetivo), ("Datos", datos), ("Nivel", nivel))):
        q = c.paragraphs[0]; q.paragraph_format.space_after = Pt(1); q.paragraph_format.keep_with_next = True; rico(q, k, MORADO, 8.5, True); q = c.add_paragraph(); q.paragraph_format.space_after = Pt(0); q.paragraph_format.keep_with_next = True; q.paragraph_format.line_spacing = 1.08; rico(q, v, tam=9.5)
    aire(8).paragraph_format.keep_with_next = True
def INDICE(ancla):
    ini = True
    ps = []
    for n, t, nom in marcas:
        p = doc.add_paragraph(style=f"toc {n}"); ancla._p.addprevious(p._p); ps.append(p)
        if ini: 
            for tipo in ("begin", None, "separate"):
                r = p.add_run()
                if tipo is None: i = el("w:instrText"); i.set("{http://www.w3.org/XML/1998/namespace}space", "preserve"); i.text = ' TOC \\o "1-2" \\h \\z \\u '; r._element.append(i)
                else: r._element.append(el("w:fldChar", fldCharType=tipo))
            ini = False
        h = el("w:hyperlink", anchor=nom, history=1); r = p.add_run(t); r2 = p.add_run(); r2._element.append(el("w:tab")); r3 = p.add_run(str(TOC.get(nom, "0")))
        for x in (r, r2, r3): h.append(x._element)
        p._p.append(h)
    ps[-1].add_run()._element.append(el("w:fldChar", fldCharType="end")); ancla._p.getparent().remove(ancla._p)

ORDEN = {
 "tblPr": "tblStyle tblpPr tblOverlap bidiVisual tblStyleRowBandSize tblStyleColBandSize tblW jc tblCellSpacing tblInd tblBorders shd tblLayout tblCellMar tblLook tblCaption tblDescription",
 "tcPr": "cnfStyle tcW gridSpan hMerge vMerge tcBorders shd noWrap tcMar textDirection tcFitText vAlign hideMark",
 "pPr": "pStyle keepNext keepLines pageBreakBefore framePr widowControl numPr suppressLineNumbers pBdr shd tabs suppressAutoHyphens kinsoku wordWrap overflowPunct topLinePunct autoSpaceDE autoSpaceDN bidi adjustRightInd snapToGrid spacing ind contextualSpacing mirrorIndents suppressOverlap jc textDirection textAlignment textboxTightWrap outlineLvl divId cnfStyle rPr sectPr pPrChange",
 "rPr": "rStyle rFonts b bCs i iCs caps smallCaps strike dstrike outline shadow emboss imprint noProof snapToGrid vanish webHidden color spacing w kern position sz szCs highlight u effect bdr shd fitText vertAlign rtl cs em lang eastAsianLayout specVanish oMath"}
def ordena(raiz):
    for k, v in ORDEN.items():
        o = {qn("w:" + x): i for i, x in enumerate(v.split())}
        for e in raiz.iter(qn("w:" + k)):
            h = sorted(list(e), key=lambda x: o.get(x.tag, 99)); vistos = set()
            for x in list(e): e.remove(x)
            for x in h:
                if x.tag in vistos: continue
                vistos.add(x.tag); e.append(x)
