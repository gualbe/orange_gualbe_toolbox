# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of the orange_gualbe_* add-ons. See the LICENSE and NOTICE files for details.

"""Lleva una página de la ayuda (``doc/widgets/*.rst``) al manual web.

Fichero común a los add-ons ``orange_gualbe_*``. De la ayuda bilingüe (bloques ``container``
con ``lang-es`` y ``lang-en``) solo toma el español. Lo que no sabe convertir da un error: así
nada de la ayuda se pierde sin que se note.
"""
import functools
import glob
import os
import re

from docutils import nodes
from docutils.core import publish_doctree
from docutils.parsers.rst import roles

from .sitio import Html, _pendiente, clave, esc

TONOS = dict(note=("azul", "Nota"), tip=("verde", "Consejo"), hint=("verde", "Consejo"),
             important=("acento", "Importante"), warning=("rojo", "Atención"),
             caution=("rojo", "Atención"), attention=("rojo", "Atención"), danger=("rojo", "Atención"))


def _ref(nombre, crudo, texto, linea, inliner, options=None, content=None):
    """:ref:`texto <etiqueta>` y :doc:`…`, que son de Sphinx."""
    visible, _, destino = texto.partition("<")
    n = nodes.reference(crudo, visible.strip())
    n["etiqueta"] = " ".join((destino.rstrip("> \n") or visible).split())
    n["propio"] = bool(destino)             # trae su texto, no solo la etiqueta
    return [n], []


for r in ("ref", "doc"):
    roles.register_local_role(r, _ref)
for r in ("guilabel", "menuselection"):
    roles.register_local_role(r, lambda n, c, t, *a, **k: ([nodes.strong(c, t)], []))


@functools.lru_cache(None)
def _etiquetas(carpeta):
    """{etiqueta: título que la sigue} de los .rst de una carpeta, de la que la contiene y de las que tiene dentro."""
    r = {}
    for f in [x for d in (carpeta, os.path.dirname(carpeta), os.path.join(carpeta, "*")) for x in sorted(glob.glob(os.path.join(d, "*.rst")))]:
        with open(f, encoding="utf-8") as x:
            for m in re.finditer(r"((?:^\.\. _[^\n]+:[ ]*\n\s*)+)([^\s.][^\n]*)\n([=\-~^\"'*+#])\3{2,}[ ]*$", x.read(), re.M):
                for e in re.findall(r"^\.\. _([^\n]+):", m[1], re.M):
                    r.setdefault(" ".join(e.strip("`").split()).casefold(), m[2].strip())
    return r


def _autores(cita):
    """«Pérez, 1965», «Pérez y Ruiz, 1982» o «Pérez y otros, 2013», de una referencia que empieza
    por «Pérez, A., Ruiz, B. C. (1982)». Si no empieza así, None."""
    m = re.match(r"([^()]+?)[ ,]*\((\d{4}[a-z]?)\)", " ".join(cita.split()))
    if not m:
        return None
    quien = [x.strip(" &") for x in re.findall(r"([^,]+), (?:[^\W\d_]\.[ -]?)+,?", m[1] + " ")]
    quien = [re.sub(r"^(?:y|and|e) ", "", x) for x in quien] or [m[1].rstrip(".")]      # o una institución
    return f"{' y '.join(quien) if len(quien) < 3 else quien[0] + ' y otros'}, {m[2]}"


def _cita(doc):
    """Cambia cada cita, ``[ABC]_``, por «(Pérez, 1965)»; las que van seguidas, en un solo paréntesis."""
    de = {}
    for x in doc.findall(nodes.citation):
        etiqueta = x.next_node(nodes.label).astext()
        for i in x["ids"]:
            de[i] = _autores(x.next_node(nodes.paragraph).astext()) or etiqueta
    for padre in {id(x.parent): x.parent for x in doc.findall(nodes.citation_reference)}.values():
        nuevos, grupo, hueco = [], [], []
        for x in [*padre.children, None]:
            if isinstance(x, nodes.citation_reference):
                grupo.append(de[x["refid"]])
                hueco = []                  # lo que separaba dos citas seguidas
            elif grupo and isinstance(x, nodes.Text) and not x.strip():
                hueco = [x]
            else:
                if grupo:
                    nuevos += [nodes.Text(f"({'; '.join(grupo)})"), *hueco]
                    grupo, hueco = [], []
                if x is not None:
                    nuevos.append(x)
        padre.children = nuevos


def _formula(x):
    """El texto de un bloque sangrado si es una fórmula: solo texto, con un signo de relación."""
    if all(isinstance(p, nodes.paragraph) and all(isinstance(t, nodes.Text) for t in p.children) for p in x.children):
        t = "\n".join(p.astext() for p in x.children)
        if re.search(r"[=≈≃≅≡∝<>≤≥≪≫]", t):
            return t
    return None


def _linea(n):
    """HTML del contenido en línea de un nodo."""
    s = []
    for x in n.children:
        if isinstance(x, nodes.Text):
            s.append(esc(" ".join(x.astext().split("\n"))))
        elif isinstance(x, nodes.reference):
            # «?»: si es una página de la ayuda que el manual no tiene, queda el texto sin enlace
            s.append(_pendiente("?" + x["etiqueta"] if "etiqueta" in x else x["refuri"], _linea(x)))
        elif isinstance(x, (nodes.strong, nodes.emphasis, nodes.literal, nodes.superscript, nodes.subscript)):
            t = {"literal": "code", "emphasis": "em", "superscript": "sup", "subscript": "sub"}.get(x.tagname, x.tagname)
            s.append(f"<{t}>{_linea(x)}</{t}>")
        elif isinstance(x, nodes.target):
            continue
        else:
            raise ValueError(f"la ayuda usa «{x.tagname}» y no sé llevarlo a la web: {x.astext()[:60]}")
    return Html("".join(s))


def ayuda(sitio, ruta, nivel=3, omite=(), rubricas=None, referencias=None, negritas=False):
    """Escribe en la página en curso la ayuda de ``ruta``, sin su título.

    ``nivel``: el de sus apartados. ``omite``: títulos de apartados que no hacen falta.
    ``rubricas``: nivel de cada ``rubric`` según su clase; sin él, el nivel en curso.
    ``referencias``: solo para los ``:ref:`` a algo que en el manual se titula de otra forma que
    en la ayuda. Etiqueta → título (o número) en el manual, o (título, texto que se lee). Los
    demás se enlazan solos, y los que no están en el manual quedan como texto; ``escribe()``
    los enumera.
    ``negritas``: los párrafos que son solo una negrita salen como apartados.

    Se salta las imágenes que ya estén en la página. Una cita de Sphinx, ``[ABC]_``, se lee
    «(Pérez, 1965)», y sus referencias salen como lista. Una fórmula sangrada, como código.
    """
    with open(ruta, encoding="utf-8") as f:
        doc = publish_doctree(f.read(), source_path=ruta, settings_overrides=dict(
            report_level=3, halt_level=3, file_insertion_enabled=True, raw_enabled=False))
    faltan = set(omite)
    destinos = {" ".join(k.split()).casefold(): v for k, v in (referencias or {}).items()}
    titulos = _etiquetas(os.path.dirname(os.path.abspath(ruta)))
    bilingue = any("lang-es" in x["classes"] for x in doc.findall(nodes.container))
    _cita(doc)
    for x in doc.findall(nodes.reference):
        if "etiqueta" not in x:
            continue
        k = x["etiqueta"].casefold()
        if k in destinos:                   # si el manual no tiene ese título, será un error
            d = destinos[k]
            x["refuri"], texto = (d, d) if isinstance(d, str) else d
            del x["etiqueta"]
        elif k in titulos:                  # lo que pondría Sphinx: el título de esa página
            texto = titulos[k].split(" / ")[-1] if bilingue else titulos[k]
            x["etiqueta"] = texto
        else:
            texto = x["etiqueta"]
        if "etiqueta" in x:
            sitio.de_la_ayuda.add(clave(x["etiqueta"]))
        if not x["propio"]:
            x.children = [nodes.Text(texto)]

    def celda(n):
        """HTML de una celda o de un elemento de lista, que puede llevar de todo dentro."""
        hijos = [x for x in n.children if not isinstance(x, nodes.label)]       # la etiqueta de una cita
        if all(isinstance(x, nodes.paragraph) for x in hijos):
            return Html("<br>".join(_linea(x) for x in hijos))
        antes, sitio.pag.trozos = sitio.pag.trozos, []
        for x in hijos:
            if isinstance(x, nodes.paragraph):
                sitio.html(f"<div>{_linea(x)}</div>")
            else:
                recorre([x], 4)
        s, sitio.pag.trozos = Html("".join(sitio.pag.trozos)), antes
        return s

    def recorre(n, niv):
        hijos = n if isinstance(n, list) else n.children
        for i, x in enumerate(hijos):
            # los avisos leves de docutils no son texto; con uno serio (3 o más) ya se habría parado
            if isinstance(x, (nodes.title, nodes.comment, nodes.target, nodes.system_message)):
                continue
            if isinstance(x, nodes.container):
                if "lang-en" not in x["classes"]:
                    recorre(x, niv)
                continue
            if isinstance(x, nodes.section):
                entero = x.next_node(nodes.title).astext()
                t = entero.split(" / ")[-1] if bilingue else entero
                if {t, entero} & set(omite):
                    faltan.difference_update({t, entero})
                    continue
                sitio.h(niv, t, referencia=False)
                recorre(x, niv + 1)
            elif isinstance(x, nodes.rubric):
                niveles = [(rubricas or {})[c] for c in x["classes"] if c in (rubricas or {})]
                sitio.h(niveles[0] if niveles else niv, x.astext(), referencia=False)
            elif negritas and isinstance(x, nodes.paragraph) and len(x.children) == 1 and isinstance(x[0], nodes.strong):
                sitio.h(niv, x.astext().rstrip(":"), referencia=False)
            elif isinstance(x, nodes.paragraph):
                sitio.p(_linea(x))
            elif isinstance(x, nodes.bullet_list):
                sitio.puntos([celda(i) for i in x.children])
            elif isinstance(x, nodes.enumerated_list):
                sitio.pasos([celda(i) for i in x.children], desde=x.get("start", 1))
            elif isinstance(x, nodes.definition_list):
                sitio.ficha([(_linea(i.next_node(nodes.term)), celda(i.next_node(nodes.definition))) for i in x.children])
            elif isinstance(x, nodes.citation):
                if not i or not isinstance(hijos[i - 1], nodes.citation):       # las seguidas, en una lista
                    k = next((k for k in range(i, len(hijos)) if not isinstance(hijos[k], nodes.citation)), len(hijos))
                    # sin autor y año, en el texto queda la etiqueta: se deja también aquí
                    sitio.puntos([Html(("" if _autores(c.next_node(nodes.paragraph).astext()) else
                                        f"[{esc(c.next_node(nodes.label).astext())}] ") + celda(c)) for c in hijos[i:k]])
            elif isinstance(x, nodes.block_quote) and _formula(x):
                sitio.codigo(_formula(x))
            elif isinstance(x, nodes.literal_block):
                sitio.codigo(x.astext())
            elif isinstance(x, nodes.table):
                cuerpo = x.next_node(nodes.tbody)
                cab = x.next_node(nodes.thead)
                sitio.tabla([celda(c) for c in cab.children[0].children] if cab else None,
                            [[celda(c) for c in f.children] for f in cuerpo.children], primera=bool(cab))
            elif isinstance(x, (nodes.image, nodes.figure)):
                im = x if isinstance(x, nodes.image) else x.next_node(nodes.image)
                pie = x.next_node(nodes.caption) if isinstance(x, nodes.figure) else None
                fichero = os.path.realpath(os.path.join(os.path.dirname(ruta), im["uri"]))
                if fichero in sitio.pag.imagenes:
                    continue
                sitio.figura(fichero,
                             _linea(pie) if pie else im.get("alt", ""), alt=im.get("alt"), numerada=False)
            elif x.tagname in TONOS:
                sitio.caja(*TONOS[x.tagname], *[_linea(i) for i in x.children])
            else:
                raise ValueError(f"la ayuda usa «{x.tagname}» y no sé llevarlo a la web: {x.astext()}")

    # con un solo título, docutils lo asciende a título del documento
    raiz = doc
    secciones = [x for x in doc.children if isinstance(x, nodes.section)]
    if not doc.get("title") and len(secciones) == 1:
        raiz = secciones[0]
    recorre(raiz, nivel)
    if faltan:
        raise ValueError(f"apartados que no están en {ruta}: {sorted(faltan)}")

