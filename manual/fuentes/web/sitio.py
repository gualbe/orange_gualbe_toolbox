# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of the orange_gualbe_* add-ons. See the LICENSE and NOTICE files for details.

"""Manual de usuario en HTML: un sitio estático, sin compilación ni recursos externos.

Fichero común a los add-ons ``orange_gualbe_*``: no nombra ninguno. Cada manual lo usa
desde su adaptador, que recorre las mismas fuentes que el Word y va llamando a un
:class:`Sitio` (véase LEEME.md). El sitio funciona igual servido por GitHub Pages que
abierto con doble clic: todos los enlaces son relativos y acaban en ``index.html``, y el
índice del buscador es un script, no un ``fetch``.

En los textos valen ``**negrita**``, ``*cursiva*``, ```código```, ``[texto](destino)`` y
las URL sueltas. Destino es una URL o la clave de una página o apartado: «capítulo 3»,
«ejercicio 2», «4.1» o el título en minúsculas. «capítulo 3», «apartado 4.1» y
«ejercicio 2» se enlazan solos.
"""
import contextlib
import html
import json
import os
import re
import shutil
import unicodedata
import zipfile
from html.parser import HTMLParser

from PIL import Image

from .comprobar import datos_de_ows, ficheros_de

AQUI = os.path.dirname(os.path.abspath(__file__))
TONOS = ("verde", "rojo", "azul", "violeta", "acento", "gris")
ANCHO_MAX = 2000        # px: nada se guarda más ancho


class Html(str):
    """Texto que ya es HTML y no hay que volver a interpretar."""


# ------------------------------------------------------------------- texto
def esc(t):
    return html.escape(t, quote=True)


def clave(t):
    """Forma única de nombrar una página: minúsculas, sin acentos ni espacios de más."""
    t = unicodedata.normalize("NFD", t.lower())
    return " ".join("".join(c for c in t if not unicodedata.combining(c)).split())


def ruta_de(t):
    return re.sub(r"[^a-z0-9]+", "-", clave(t)).strip("-")[:60].strip("-")


_MARCAS = re.compile(r"(`[^`]+`|\[[^\]]+\]\([^)\s]+\)|\*\*.+?\*\*|\*[^*\s](?:[^*]*[^*\s])?\*|https?://[^\s<>«»]+)")
_REFERENCIA = re.compile(r"\b((?:cap[ií]tulo|apartado|ejercicio)s?) (\d+(?:\.\d+)*)(?:( (?:y|a|o) )(\d+(?:\.\d+)*))?",
                         re.I)
# Un enlace pendiente viaja como \0destino\1texto\2 hasta que se conocen todas las páginas.


def _pendiente(destino, texto):
    return f"\x00{esc(destino)}\x01{texto}\x02"


def _texto(t, enlaza):
    t = re.sub(r"(\d) %", "\\1\u00a0%", t)            # «30 %» no se parte
    if not enlaza:
        return esc(t)

    def una(m):
        tipo, a, nexo, b = m.groups()
        pre = "ejercicio " if clave(tipo).startswith("ejercicio") else ""
        s = _pendiente(pre + a, esc(f"{tipo} {a}"))
        return s + (nexo + _pendiente(pre + b, b) if b else "")

    return _REFERENCIA.sub(una, esc(t))


def rico(t, enlaza=True):
    if isinstance(t, Html):
        return t
    s = []
    for x in _MARCAS.split(t):
        if not x:
            continue
        if x[0] == "`" and x[-1] == "`" and len(x) > 2:
            s.append(f"<code>{esc(x[1:-1])}</code>")
        elif x.startswith("**") and x.endswith("**") and len(x) > 4:
            s.append(f"<strong>{rico(x[2:-2], enlaza)}</strong>")
        elif x[0] == "*" and x[-1] == "*" and len(x) > 2:
            s.append(f"<em>{rico(x[1:-1], enlaza)}</em>")
        elif x[0] == "[" and (m := re.fullmatch(r"\[([^\]]+)\]\(([^)\s]+)\)", x)):
            s.append(_pendiente(m[2].replace("_", " ") if "://" not in m[2] else m[2], rico(m[1], False)))
        elif x.startswith("http"):
            u = x.rstrip(".,;:)")
            s.append(_pendiente(u, esc(u)) + esc(x[len(u):]))
        else:
            s.append(_texto(x, enlaza))
    return Html("".join(s))


def plano(t):
    """El mismo texto sin marcas, para los textos alternativos y las descripciones."""
    t = re.sub("\x00[^\x01]*\x01|\x02", "", rico(t))
    return " ".join(html.unescape(re.sub(r"<[^>]+>", "", t)).split())


# ----------------------------------------------------------------- colores
def _rgb(c):
    c = c.lstrip("#")
    return [int(c[i:i + 2], 16) for i in (0, 2, 4)]


def _hex(v):
    return "#" + "".join(f"{round(x):02x}" for x in v)


def contraste(a, b="#ffffff"):
    def luz(c):
        v = [x / 255 for x in _rgb(c)]
        v = [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in v]
        return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]
    x, y = sorted((luz(a), luz(b)), reverse=True)
    return (x + .05) / (y + .05)


def _tema(acento, texto=None):
    suave = _hex([255 - (255 - x) * .13 for x in _rgb(acento)])
    if texto is None:                       # se oscurece hasta que se lea bien
        v = _rgb(acento)
        while contraste(_hex(v), suave) < 5:
            v = [x * .96 for x in v]
        texto = _hex(v)
    if contraste(texto, suave) < 4.5:
        raise ValueError(f"acento_texto {texto} no contrasta lo suficiente sobre {suave}")
    return f":root {{ --accent: {acento}; --accent-text: {texto}; --accent-soft: {suave}; }}\n"


# ------------------------------------------------------------------ páginas
class _Pagina:
    def __init__(self, titulo, padre=None, resumen=None, icono=None):
        self.titulo, self.padre, self.resumen, self.icono = titulo, padre, resumen, icono
        self.trozos, self.apartados, self.hijas, self.ids, self.imagenes = [], [], [], set(), set()
        self.ruta = ruta_de(titulo)

    @property
    def url(self):
        return f"{self.ruta}/index.html"

    def ident(self, texto):
        base = i = ruta_de(texto) or "apartado"
        n = 1
        while i in self.ids:
            n += 1
            i = f"{base}-{n}"
        self.ids.add(i)
        return i


class _Lector(HTMLParser):
    """Reparte el texto de una página por apartados, para el índice del buscador."""

    def __init__(self):
        super().__init__()
        self.partes, self.titulo = [["", [], []]], False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("h1", "h2", "h3", "h4"):
            if tag != "h1":
                self.partes.append([a.get("id", ""), [], []])
            self.titulo = True
        elif tag in ("p", "li", "td", "th", "figcaption", "div", "pre", "dt", "dd"):
            self.handle_data(" ")

    def handle_endtag(self, tag):
        if tag in ("h1", "h2", "h3", "h4"):
            self.titulo = False

    def handle_data(self, d):
        self.partes[-1][1 if self.titulo else 2].append(d)


class Sitio:
    """Va recibiendo el manual en orden y, al final, ``escribe()`` la carpeta entera.

    config:
      nombre, titulo, version, autor, licencia  textos (licencia admite marcas)
      anio                                      el del copyright
      acento [, acento_texto]                   colores «#rrggbb»
      icono                                     SVG del add-on
      portada = dict(titulo, lema, imagen=(ruta, alt), datos=[…], empezar=clave)
      descargas = [(rótulo, ruta)]              se copian y salen como botones
      enlaces = [(rótulo, URL)]                 al pie de la barra lateral
      url_publica                               o None si no se publica en la web
    """

    def __init__(self, salida, config):
        self.final, self.c = os.path.abspath(salida), config
        self.salida = self.final + ".nuevo"         # si algo falla, lo que había sigue entero
        self.paginas, self.pag, self.nfig = [], None, 0
        self._destinos, self._alias, self._img = {}, {}, {}
        self.de_la_ayuda, self._sueltas = set(), set()       # claves de sus :ref:, y los que no enlazan
        # solo se sustituye una carpeta que haya escrito este mismo programa
        if os.path.isdir(self.final) and os.listdir(self.final) and not os.path.isfile(
                os.path.join(self.final, "assets", "indice.js")):
            raise SystemExit(f"{self.final} existe y no la ha creado este programa: no la toco")
        shutil.rmtree(self.salida, ignore_errors=True)
        for d in ("assets/img", "descargas"):
            os.makedirs(os.path.join(self.salida, d))

    # ------------------------------------------------------- estructura
    def _apunta(self, titulo, destino):
        claves = [clave(titulo)]
        if m := re.match(r"(?:(ejercicio) )?(\d+(?:\.\d+)*)\.? ", clave(titulo)):
            claves.append((m[1] + " " if m[1] else "") + m[2])
            if not m[1]:
                claves.append("capitulo " + m[2])
        for k in claves:
            self._destinos.setdefault(k, destino)
        if m:                               # «3.5. Título» se encuentra también como «Título»
            self._alias.setdefault(clave(titulo)[m.end():], []).append(destino)

    def _nueva(self, pagina):
        if pagina.ruta in {p.ruta for p in self.paginas} | {"assets", "descargas", ""}:
            raise ValueError(f"página repetida o sin nombre: {pagina.titulo}")
        self.paginas.append(pagina)
        self.pag = pagina
        self._apunta(pagina.titulo, (pagina, ""))

    def capitulo(self, titulo, resumen=None):
        self._nueva(_Pagina(titulo, None, resumen))

    def pagina(self, titulo, resumen=None, icono=None):
        """Página propia (un widget, un ejercicio…) dentro del capítulo en curso."""
        cap = self.pag.padre or self.pag
        p = _Pagina(titulo, cap, resumen, icono and self._copia(icono)[0])
        self._nueva(p)
        cap.hijas.append(p)

    def h(self, nivel, texto, indice=None, referencia=True):
        """Apartado (2 a 4). Los de nivel 2 salen en la barra lateral."""
        i = self.pag.ident(texto)
        self.html(f'<h{nivel} id="{i}">{rico(texto, False)}'
                  f'<a class="ancla" href="#{i}" aria-label="Enlace a este apartado">#</a></h{nivel}>')
        self.pag.apartados.append((nivel, plano(texto), i, nivel == 2 if indice is None else indice))
        if referencia:
            self._apunta(texto, (self.pag, "#" + i))

    # ------------------------------------------------------------- texto
    def html(self, trozo):
        self.pag.trozos.append(trozo)

    @contextlib.contextmanager
    def bloque(self, clase):
        """Lo que se escriba dentro va en un <div> con esa clase."""
        self.html(f'<div class="{clase}">')
        yield
        self.html("</div>")

    def p(self, texto, nota=False):
        self.html(f"<p{' class=nota' if nota else ''}>{rico(texto)}</p>")

    def _items(self, items):
        s = []
        for x in items:
            texto, sub = x if isinstance(x, (tuple, list)) else (x, ())
            s.append(f"<li>{rico(texto)}" + (f"<ul>{self._items(sub)}</ul>" if sub else "") + "</li>")
        return "".join(s)

    def puntos(self, items):
        """Lista. Un elemento puede ser (texto, [subelementos])."""
        self.html(f"<ul>{self._items(items)}</ul>")

    def pasos(self, items, desde=1):
        """Pasos numerados; devuelve el número con el que seguiría otra lista."""
        self.html(f'<ol class="pasos" start="{desde}" style="--n:{desde - 1}">{self._items(items)}</ol>')
        return desde + len(items)

    def codigo(self, texto):
        self.html(f"<pre><code>{esc(texto)}</code></pre>")

    def caja(self, tono, rotulo, *parrafos):
        """Recuadro. Un párrafo que sea una lista sale como puntos."""
        if tono not in TONOS:
            raise ValueError(f"tono desconocido: {tono}")
        s = [f"<ul>{self._items(x)}</ul>" if isinstance(x, (list, tuple)) else f"<p>{rico(x)}</p>"
             for x in parrafos]
        self.html(f'<div class="caja {tono}"><p class="rotulo">{rico(rotulo, False)}</p>{"".join(s)}</div>')

    def tabla(self, cabecera, filas, primera=True):
        """Con ``primera``, la primera columna da nombre a la fila. Sin cabecera (None), solo filas."""
        cab = [rico(x, False) for x in cabecera or [""] * len(filas[0])]
        nombres = [esc(plano(x)) for x in cab]
        s = ['<div class="tablewrap"><table role="table">']
        if cabecera:
            s.append('<thead role="rowgroup"><tr role="row">'
                     + "".join(f'<th role="columnheader" scope="col">{x}</th>' for x in cab) + "</tr></thead>")
        s.append('<tbody role="rowgroup">')
        for fila in filas:
            if len(fila) != len(cab):
                raise ValueError(f"fila de {len(fila)} celdas con {len(cab)} columnas: {fila}")
            s.append('<tr role="row">' + "".join(
                f'<th role="rowheader" scope="row" data-c="{n}">{rico(x)}</th>' if primera and not j
                else f'<td role="cell" data-c="{n}"><div>{rico(x)}</div></td>'
                for j, (n, x) in enumerate(zip(nombres, fila))) + "</tr>")
        self.html("".join(s) + "</tbody></table></div>")

    def ficha(self, filas):
        """Pares (nombre, valor) que resumen lo que viene detrás."""
        self.html('<dl class="ficha">' + "".join(
            f"<div><dt>{rico(a, False)}</dt><dd>{rico(b)}</dd></div>" for a, b in filas) + "</dl>")

    def descarga(self, ruta, texto, con=()):
        """Botón de descarga. Un .ows que use datos de su misma carpeta, o de una subcarpeta,
        sale en un zip con ellos, porque solo no se abriría. ``con``: otros ficheros o carpetas
        que deban ir en el zip."""
        junto = os.path.dirname(os.path.abspath(ruta))
        extra = {}                          # fichero → su sitio en el zip, el mismo que tiene junto al .ows
        for x in [*datos_de_ows(ruta), *con]:
            x = os.path.abspath(x)
            raiz = junto if x.startswith(junto + os.sep) else os.path.dirname(x)
            for f in ficheros_de(x) if os.path.isdir(x) else [x]:
                extra.setdefault(f, os.path.relpath(f, raiz).replace(os.sep, "/"))
        n = self._empaqueta(ruta, extra) if extra else self._descargable(ruta)
        self.html(f'<p class="cta"><a class="btn" href="../descargas/{esc(n)}" download>{rico(texto, False)}'
                  f"{self._peso(n)}</a></p>")
        if extra:
            nombres = list(dict.fromkeys(f"la carpeta `{x.split('/')[0]}`" if "/" in x else f"`{x}`" for x in extra.values()))
            lista = " y ".join(filter(None, [", ".join(nombres[:-1]), nombres[-1]]))
            self.p(f"Hay que descomprimir el zip entero antes de abrir `{os.path.basename(ruta)}`: lleva también {lista}.", nota=True)

    def _empaqueta(self, ruta, extra):
        base = os.path.splitext(os.path.basename(ruta))[0]
        dentro = {ruta: os.path.basename(ruta), **extra}
        if len({x.lower() for x in dentro.values()}) != len(dentro):
            raise ValueError(f"en el zip de {base} hay dos ficheros con el mismo nombre")
        destino = os.path.join(self.salida, "descargas", base + ".zip")
        # con fecha fija: si nada cambia, el zip sale idéntico
        with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as z:
            for x, sitio in dentro.items():
                i = zipfile.ZipInfo(f"{base}/{sitio}", (2020, 1, 1, 0, 0, 0))
                i.compress_type, i.external_attr = zipfile.ZIP_DEFLATED, 0o644 << 16
                with open(x, "rb") as f:
                    z.writestr(i, f.read())
        return base + ".zip"

    # ---------------------------------------------------------- imágenes
    def _copia(self, ruta):
        """Deja la imagen en assets/img, optimizada, y devuelve (nombre, ancho, alto)."""
        ruta = os.path.realpath(ruta)
        if ruta in self._img:
            return self._img[ruta]
        base, ext = os.path.splitext(os.path.basename(ruta))
        base = ruta_de(base)
        if any(os.path.splitext(v[0])[0] == base for v in self._img.values()):
            raise ValueError(f"dos imágenes distintas se llaman {base}")
        destino = os.path.join(self.salida, "assets", "img", base)
        if ext.lower() == ".svg":
            s = open(ruta, encoding="utf-8").read()
            cab = re.search(r"<svg[^>]*>", s)[0]
            if m := re.search(r'viewBox="[-\d.]+[ ,]+[-\d.]+[ ,]+([\d.]+)[ ,]+([\d.]+)"', cab):
                w, h = float(m[1]), float(m[2])
            else:
                w, h = (float(re.search(rf'\b{k}="([\d.]+)', cab)[1]) for k in ("width", "height"))
            shutil.copyfile(ruta, destino + ".svg")
            r = base + ".svg", round(w), round(h)
        else:
            with Image.open(ruta) as im:
                im = im.convert("RGBA" if "A" in im.mode or "transparency" in im.info else "RGB")
                if im.mode == "RGBA" and im.getextrema()[3][0] == 255:
                    im = im.convert("RGB")
                if im.width > ANCHO_MAX:
                    im = im.resize((ANCHO_MAX, round(im.height * ANCHO_MAX / im.width)), Image.LANCZOS)
                # sin pérdida, que en las capturas da letra nítida y ocupa poco; si no, a calidad 90
                im.save(destino + ".webp", lossless=True, quality=90, method=6)
                if os.path.getsize(destino + ".webp") > 150_000:
                    im.save(destino + "_.webp", quality=90, method=6)
                    a, b = destino + "_.webp", destino + ".webp"
                    if os.path.getsize(a) < .7 * os.path.getsize(b):
                        os.replace(a, b)
                    else:
                        os.remove(a)
                r = base + ".webp", im.width, im.height
        self._img[ruta] = r
        return r

    def _ampliable(self, ruta, alt, borde, estilo=""):
        n, w, h = self._copia(ruta)
        self.pag.imagenes.add(os.path.realpath(ruta))
        return (f'<a class="ampliar"{estilo} href="../assets/img/{n}">'
                f'<img src="../assets/img/{n}" width="{w}" height="{h}" loading="lazy" decoding="async"'
                f'{" class=borde" if borde else ""} alt="{esc(plano(alt))}"></a>')

    def _ancho(self, ruta):
        n, w, _ = self._copia(ruta)
        return w if n.endswith(".svg") else w / 2

    def figura(self, ruta, pie, alt=None, ancho=None, borde=True, numerada=True):
        """Imagen que se amplía al pulsarla. ``ancho``: en px de pantalla (por defecto, el
        de una captura de pantalla Retina: la mitad de sus píxeles).

        ``ruta`` puede ser una lista de (ruta, ancho[, alt]): varias imágenes lado a lado, con
        un solo pie y un solo número. Cada una se amplía por separado."""
        if isinstance(ruta, (list, tuple)):
            partes = [(r, a or self._ancho(r), x[0] if x else f"{plano(alt or pie)} (imagen {k} de {len(ruta)})")
                      for k, (r, a, *x) in enumerate(ruta, 1)]
            ancho = ancho or sum(a for _, a, _ in partes) + 16 * (len(partes) - 1)
            img = '<div class="pareja">' + "".join(
                self._ampliable(r, x, borde, f' style="--a:{round(a)}"') for r, a, x in partes) + "</div>"
        else:
            ancho = ancho or self._ancho(ruta)
            img = self._ampliable(ruta, alt or pie, borde)
        num = ""
        if numerada:
            self.nfig += 1
            num = f"<strong>Figura {self.nfig}.</strong> "
        self.html(f'<figure style="max-width:{round(ancho)}px">{img}'
                  f"<figcaption>{num}{rico(pie)}</figcaption></figure>")

    def iconos(self, filas):
        """Lista de (icono, nombre, descripción)."""
        self.html('<ul class="iconos">' + "".join(
            f'<li><span class="nodo"><img src="../assets/img/{self._copia(i)[0]}" alt="" width="30" height="30">'
            f"</span><div><strong>{rico(n)}</strong><br>{rico(d)}</div></li>" for i, n, d in filas) + "</ul>")

    def _descargable(self, ruta):
        n = os.path.basename(ruta)
        destino = os.path.join(self.salida, "descargas", n)
        if not os.path.exists(destino):
            shutil.copyfile(ruta, destino)
        elif open(ruta, "rb").read() != open(destino, "rb").read():
            raise ValueError(f"dos descargas distintas se llaman {n}")
        return n

    def _peso(self, n):
        b = os.path.getsize(os.path.join(self.salida, "descargas", n))
        t = f"{b / 1e6:.1f} MB".replace(".", ",") if b >= 1e5 else f"{max(1, round(b / 1e3))} KB"
        return f" <small>({n.rsplit('.', 1)[-1]}, {t})</small>"

    # ----------------------------------------------------------- salida
    def _resuelve(self, s, pagina, raiz):
        def uno(m):
            d, t = html.unescape(m[1]), m[2]
            if "://" in d:
                return f'<a href="{esc(d)}">{t}</a>'
            k = clave(d.lstrip("?"))
            x = self._destinos.get(k)
            if x is None and len(self._alias.get(k, ())) == 1:      # con dos, no se sabe cuál es
                x = self._alias[k][0]
            if x is None:
                if k in self.de_la_ayuda:
                    self._sueltas.add(f"{d[1:]} (en {pagina.titulo})")
                if d[0] == "?" or re.fullmatch(r"(ejercicio )?[\d.]+", d):
                    return t                # otra página de la ayuda, o un número que no es de este manual
                raise ValueError(f"enlace a «{d}», que no existe ({pagina.titulo})")
            otra, ancla = x
            if otra is pagina:
                return f'<a href="{ancla}">{t}</a>' if ancla else t
            return f'<a href="{raiz}{otra.url}{ancla}">{t}</a>'
        return re.sub(r"\x00([^\x01]*)\x01([^\x02]*)\x02", uno, s)

    @staticmethod
    def _numero(titulo):
        """«3. Título» → número aparte, para darle otro cuerpo."""
        m = re.match(r"((?:Ejercicio )?\d+\.) (.+)", titulo)
        return (m[1], m[2]) if m else ("", titulo)

    def _tarjetas(self, paginas, raiz, nivel):
        s = []
        for p in paginas:
            n, t = self._numero(p.titulo)
            img = (f'<span class="nodo"><img src="{raiz}assets/img/{p.icono}" alt="" width="30" height="30"></span>'
                   if p.icono else "")
            resumen = f'<span class="cr">{esc(plano(p.resumen))}</span>' if p.resumen else ""
            s.append(f'<li><a href="{raiz}{p.url}">{img}<span class="ct">'
                     f'{f"<b>{esc(n)}</b> " if n else ""}{esc(t)}</span>{resumen}</a></li>')
        return f'<ol class="cards">{"".join(s)}</ol>'

    def _barra(self, actual, raiz):
        c = self.c

        def li(p, clase=""):
            aqui = ' aria-current="page"' if p is actual else ""
            s = f'<li{clase}><a href="{raiz}{p.url}"{aqui}>{esc(p.titulo)}</a>'
            if p is actual and p.padre:
                s += apartados(p)
            return s + "</li>"

        def apartados(p):
            de = "" if p is actual else raiz + p.url
            x = "".join(f'<li><a href="{de}#{i}">{esc(t)}</a></li>' for _, t, i, ver in p.apartados if ver)
            return f"<ol>{x}</ol>" if x else ""

        s = []
        for p in self.paginas:
            if p.padre:
                continue
            abierto = " open" if actual and p in (actual, actual.padre) else ""
            aqui = ' aria-current="page"' if p is actual else ""
            s.append(f'<details{abierto}><summary>{esc(p.titulo)}</summary><ol><li class="caplink">'
                     f'<a href="{raiz}{p.url}"{aqui}>Ir al capítulo</a></li>'
                     + re.sub(r"^<ol>|</ol>$", "", apartados(p)) + "".join(li(h) for h in p.hijas) + "</ol></details>")
        extra = [f'<li><a href="{raiz}descargas/{esc(os.path.basename(r))}" download>{esc(t)}</a></li>'
                 for t, r in c.get("descargas", ())]
        extra += [f'<li><a href="{esc(u)}">{esc(t)}</a></li>' for t, u in c.get("enlaces", ())]
        inicio = ' aria-current="page"' if actual is None else ""
        return (f'<aside class="side"><div class="brand-row"><a class="brand" href="{raiz}index.html"{inicio}>'
                f'<span class="nodo"><img src="{raiz}assets/icono.svg" alt="" width="26" height="26"></span>'
                f'<span>{esc(c["titulo"])}<small>Manual de {esc(c["nombre"])} {esc(c["version"])}</small></span></a>'
                '<button class="menu" type="button" aria-expanded="false" aria-controls="sidemenu">Menú</button></div>'
                '<div class="sidemenu" id="sidemenu"><div role="search"><label for="q">Buscar en el manual</label>'
                '<input id="q" type="search" autocomplete="off" spellcheck="false">'
                '<p id="cuenta" role="status"></p><ol id="resultados" hidden></ol></div>'
                f'<nav aria-label="Contenido del manual">{"".join(s)}</nav>'
                f'<ul class="extra-links">{"".join(extra)}</ul></div></aside>')

    def _documento(self, titulo, descripcion, cuerpo, actual, clase):
        c, raiz = self.c, "../" if actual else ""
        url = c.get("url_publica")
        nombre = f"Manual de {c['nombre']}"
        completo = nombre if titulo is None else f"{titulo} · {nombre}"
        publica = ""
        if url:
            u = url.rstrip("/") + "/" + (actual.url[:-len("index.html")] if actual else "")
            publica = (f'<link rel="canonical" href="{esc(u)}">\n<meta property="og:url" content="{esc(u)}">\n')
        return self._resuelve(f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(completo)}</title>
<meta name="description" content="{esc(descripcion)}">
<meta name="author" content="{esc(c['autor'])}">
<meta property="og:type" content="website">
<meta property="og:locale" content="es_ES">
<meta property="og:title" content="{esc(completo)}">
<meta property="og:description" content="{esc(descripcion)}">
{publica}<link rel="icon" type="image/svg+xml" href="{raiz}assets/icono.svg">
<link rel="stylesheet" href="{raiz}assets/estilo.css">
<script defer src="{raiz}assets/indice.js"></script>
<script defer src="{raiz}assets/buscar.js"></script>
<script defer src="{raiz}assets/app.js"></script>
</head>
<body class="{clase}" data-raiz="{raiz}">
<a class="skip" href="#contenido">Saltar al contenido</a>
<div class="layout">
{self._barra(actual, raiz)}
<main id="contenido">
{cuerpo}
<footer class="pie">
<p>{esc(nombre)}, versión {esc(c['version'])}. © {c['anio']} {esc(c['autor'])}.</p>
<p>{rico(c['licencia'], False)}</p>
</footer>
</main>
</div>
<dialog id="visor" aria-label="Imagen ampliada"><button type="button" class="cerrar">Cerrar</button><div class="lienzo"><img alt="" src="data:,"></div><p></p></dialog>
</body>
</html>
""", actual, raiz)

    def _cuerpo(self, i):
        p = self.paginas[i]
        migas = '<nav class="crumbs" aria-label="Dónde estás"><a href="../index.html">Inicio</a> › '
        if p.padre:
            migas += f'<a href="../{p.padre.url}">{esc(p.padre.titulo)}</a> › '
        n, t = self._numero(p.titulo)
        icono = (f'<span class="nodo grande"><img src="../assets/img/{p.icono}" alt="" width="44" height="44"></span>'
                 if p.icono else "")
        cab = f'<header>{icono}<h1>{f"<b>{esc(n)}</b> " if n else ""}{esc(t)}</h1></header>'
        s = [migas + f"<span>{esc(p.titulo)}</span></nav>", f"<article>{cab}", *p.trozos, "</article>"]
        if p.hijas:
            s.append(f'<section class="hijas" aria-label="Páginas de este capítulo">{self._tarjetas(p.hijas, "../", 2)}</section>')
        pn = []
        for j, rel, txt in ((i - 1, "prev", "Anterior"), (i + 1, "next", "Siguiente")):
            if 0 <= j < len(self.paginas):
                o = self.paginas[j]
                pn.append(f'<a class="{rel}" rel="{rel}" href="../{o.url}"><small>{txt}</small>{esc(o.titulo)}</a>')
            else:
                pn.append(f'<a class="{rel}" href="../index.html"><small>{txt}</small>Portada</a>')
        s.append(f'<nav class="pn" aria-label="Anterior y siguiente">{"".join(pn)}</nav>')
        return "\n".join(s)

    def _portada(self):
        c, o = self.c, self.c["portada"]
        botones = [f'<a class="btn primary" href="{self._destinos[clave(o["empezar"])][0].url}">Empezar</a>']
        for t, r in c.get("descargas", ()):
            n = self._descargable(r)
            botones.append(f'<a class="btn" href="descargas/{esc(n)}" download>{esc(t)}{self._peso(n)}</a>')
        img = ""
        if o.get("imagen"):
            n, w, h = self._copia(o["imagen"][0])
            img = (f'<a class="ampliar" href="assets/img/{n}"><img src="assets/img/{n}" width="{w}" height="{h}" '
                   f'alt="{esc(o["imagen"][1])}"></a>')
        s = [f'<article><header class="cover"><h1>{esc(o["titulo"])}</h1><p class="lead">{rico(o["lema"], False)}</p>'
             f'<p class="meta">{" · ".join(esc(x) for x in o["datos"])}</p><p class="cta">{"".join(botones)}</p>{img}</header>']
        caps = [p for p in self.paginas if not p.padre]
        s.append(f'<section class="intro"><h2>Capítulos</h2>{self._tarjetas(caps, "", 3)}</section>')
        for p in caps:
            if p.hijas:
                s.append(f'<section class="intro"><h2>{esc(self._numero(p.titulo)[1])}</h2>{self._tarjetas(p.hijas, "", 3)}</section>')
        return "\n".join(s) + "</article>"

    def _indice(self):
        paginas, partes = [], []
        for k, p in enumerate(self.paginas):
            paginas.append([p.url, p.titulo, p.padre.titulo if p.padre else ""])
            x = _Lector()
            x.feed(re.sub(r'<a class="ancla".*?</a>', "", self._resuelve("".join(p.trozos), p, "../")))
            for i, titulo, texto in x.partes:
                titulo, texto = (" ".join("".join(t).split()) for t in (titulo, texto))
                if titulo or texto or not i:
                    partes.append([k, i, titulo, unicodedata.normalize("NFC", texto)])
        return "window.INDICE = " + json.dumps(dict(paginas=paginas, partes=partes), ensure_ascii=False,
                                               separators=(",", ":")).replace("</", "<\\/") + ";\n"

    def _guarda(self, ruta, texto):
        ruta = os.path.join(self.salida, ruta)
        os.makedirs(os.path.dirname(ruta), exist_ok=True)
        with open(ruta, "w", encoding="utf-8") as f:
            f.write(texto)

    def escribe(self):
        for p in self.paginas:
            if not p.resumen:           # el primer párrafo de la página
                m = re.search(r"<p>(.*?)</p>", "".join(p.trozos), re.S)
                p.resumen = plano(Html(m[1])) if m else ""
        estatico = os.path.join(AQUI, "estatico")
        shutil.copytree(estatico, os.path.join(self.salida, "assets"), dirs_exist_ok=True)
        css = open(os.path.join(estatico, "estilo.css"), encoding="utf-8").read()
        self._guarda("assets/estilo.css", css + _tema(self.c["acento"], self.c.get("acento_texto")))
        shutil.copyfile(self.c["icono"], os.path.join(self.salida, "assets", "icono.svg"))
        self._guarda("index.html", self._documento(None, plano(self.c["portada"]["lema"]), self._portada(), None, "p-inicio"))
        for i, p in enumerate(self.paginas):
            self._guarda(p.url, self._documento(p.titulo, p.resumen, self._cuerpo(i), p, "p-pagina"))
        self._guarda("assets/indice.js", self._indice())
        self._guarda(".nojekyll", "")
        if not os.listdir(d := os.path.join(self.salida, "descargas")):
            os.rmdir(d)
        shutil.rmtree(self.final, ignore_errors=True)
        os.replace(self.salida, self.final)
        if self._sueltas:
            print("referencias de la ayuda sin enlace:", "; ".join(sorted(self._sueltas)))
        return self.final
