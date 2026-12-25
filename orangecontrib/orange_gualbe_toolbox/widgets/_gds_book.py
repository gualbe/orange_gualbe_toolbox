# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_toolbox. See the LICENSE and NOTICE files for details.

"""El libro de datasets (https://gualbe.github.io/libro-datasets-orange/), sin Qt.

El add-on no lleva ninguna ficha: solo la lista de las que existen. La de cada dataset se
pide a la web al verla y se guarda en la carpeta de descargas, para que también se pueda leer sin
conexión.

`parse_page` saca de una ficha lo que el widget puede usar (archivos, columnas, diagrama y
pasos del flujo) y `compose` la adapta al panel: quita el menú de la web y pone enlaces
`gualbe:…`, que no llevan a ninguna página sino que son órdenes para el widget. Todo se
busca por separado: si el libro cambia y algo no se reconoce, solo falta ese botón.
"""
import html
import re
import time
import urllib.error
import urllib.parse
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from orangecontrib.orange_gualbe_toolbox.widgets import _gds_engine as engine
from orangecontrib.orange_gualbe_toolbox.widgets._fileimport import ImportFailure

SCHEME = "gualbe"
CHECK_EVERY = 6 * 3600
MAX_PAGE = 8 * engine.MB
# Los widgets con los que el libro abre los datos: aquí ese papel lo hace Gualbe Datasets.
TABLE_LOADERS = ("file", "datasets", "csvfileimport")
IMAGE_LOADERS = ("importimages",)
LOADERS = TABLE_LOADERS + IMAGE_LOADERS
SECTIONS = (("s0", "Radiografía"), ("s1", "Qué es"), ("s3", "Objetivo"), ("s4", "Columnas"),
            ("s5", "Al modelar"), ("s6", "Flujo"), ("s7", "Ideas"))


@dataclass
class BookFile:
    """Un archivo de la ficha. `paths` son sus rutas en el repositorio de datasets."""
    name: str
    shape: str
    paths: List[str]
    links: List[Tuple[str, str]]


@dataclass
class BookColumn:
    name: str
    target: bool = False


@dataclass
class Flow:
    """El diagrama de la ficha: widgets con su sitio y enlaces (origen, destino, canal)."""
    nodes: List[Tuple[str, float, float]] = field(default_factory=list)
    links: List[Tuple[int, int, str]] = field(default_factory=list)

    def sources(self):
        """Los widgets que abren datos."""
        return [number for number, (name, _, _) in enumerate(self.nodes)
                if plain_name(name) in LOADERS]


@dataclass
class Tutorial:
    slug: str
    url: str
    title: str
    number: str
    addon: str
    body: str
    files: List[BookFile] = field(default_factory=list)
    tables: List[Tuple[str, List[BookColumn]]] = field(default_factory=list)
    flow: Flow = field(default_factory=Flow)
    steps: List[str] = field(default_factory=list)


def plain_name(name):
    """«Test & Score» y «Test and Score» son el mismo widget."""
    return re.sub(r"[^a-z0-9]", "", name.lower().replace("&", "and"))


def to_text(fragment):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", fragment))).strip()


# ----------------------------------------------------------- índice y páginas ----

def page_url(server, slug):
    return f"{server.book}fichas/{urllib.parse.quote(slug)}/"


def fetch_slugs(server, progress):
    """Las fichas que hay en la web, según su mapa del sitio."""
    data, _ = engine.fetch_bytes(server.book + "sitemap.xml", progress, 4 * engine.MB)
    return sorted(set(re.findall(r"/fichas/([^/<\s]+)/", data.decode("utf-8", "replace"))))


def _cached(url, name, cache, progress, limit=MAX_PAGE):
    """Lo guardado, si lo hay, y después lo nuevo, si ha cambiado."""
    saved = cache.read_json(name)
    text = saved.get("text")
    if not isinstance(text, str) or not text:
        saved, text = {}, None
    if text is not None:
        yield text
        checked = saved.get("checked", 0)
        if isinstance(checked, (int, float)) and 0 <= time.time() - checked < CHECK_EVERY:
            return
    headers = {"If-None-Match": saved["etag"]} if saved.get("etag") else {}
    try:
        data, response = engine.fetch_bytes(url, progress, limit, headers)
    except urllib.error.HTTPError:  # 304: fetch_bytes traduce todos los demás
        cache.write_json(name, {**saved, "checked": time.time()})
        return
    except ImportFailure:
        if text is None:
            raise
        return
    fresh = data.decode("utf-8", "replace")
    cache.write_json(name, {"etag": response.get("ETag", ""), "checked": time.time(),
                            "text": fresh})
    if fresh != text:
        yield fresh


def fetch_tutorial(slug, server, cache, progress):
    """Da la ficha guardada, si la hay, y luego la de la web si es distinta."""
    style = ""
    try:
        for style in _cached(server.book + "assets/estilo.css", "book/estilo.json", cache,
                             progress, engine.MB):
            pass
    except ImportFailure:
        pass  # sin su estilo la ficha se lee igual
    url = page_url(server, slug)
    pages = _cached(url, f"book/{engine.safe_name(slug)}.json", cache, progress)
    try:
        for page in pages:
            yield parse_page(page, slug, url), style
    except ImportFailure as failure:
        cause = failure.__cause__
        if isinstance(cause, urllib.error.HTTPError) and cause.code == 404:
            raise ImportFailure("Esta ficha ya no está en el libro.") from failure
        if isinstance(cause, urllib.error.URLError) and not \
                isinstance(cause, urllib.error.HTTPError):
            raise ImportFailure("No se puede conectar con la web del libro. Comprueba la "
                                "conexión a Internet.") from failure
        raise


# --------------------------------------------------------- lectura de una ficha ----

def parse_page(page, slug, url):
    found = re.search(r"<article\b.*</article>", page, re.S)
    if found is None:
        raise ImportFailure("La página del libro no tiene el formato esperado.")
    body = found.group()
    tail = page[found.end():]
    for pattern in (r'<nav class="pn".*?</nav>', r'<footer class="pie".*?</footer>'):
        extra = re.search(pattern, tail, re.S)
        body += extra.group() if extra else ""
    body = re.sub(r"<(script|iframe|object|form)\b.*?</\1\s*>", "", body, flags=re.S | re.I)
    body = re.sub(r"\son\w+\s*=\s*(\"[^\"]*\"|'[^']*'|[^\s>]+)", "", body, flags=re.I)

    def first(pattern):
        match = re.search(pattern, body, re.S)
        return to_text(match.group(1)) if match else ""

    tutorial = Tutorial(
        slug, url, first(r"<h3[^>]*>(.*?)</h3>") or slug, first(r'class="fn[^"]*">(.*?)</div>'),
        first(r"<dt>Add-on de Orange</dt>\s*<dd>(.*?)</dd>"), body)
    tutorial.files = _files(body)
    tutorial.tables = _dictionaries(body)
    pipe = re.search(r'<div class="pipe">.*?</svg>', body, re.S)
    if pipe:
        tutorial.flow = parse_flow(pipe.group())
        tutorial.steps = [item for item, _, _ in _steps(body)]
    return tutorial


def _repository_path(url):
    match = re.match(r"https://(?:github\.com/[^/]+/[^/]+/(?:blob|raw)|"
                     r"raw\.githubusercontent\.com/[^/]+/[^/]+)/[^/]+/(.+)$", url)
    ours = f"/{engine.REPOSITORY}/" in url
    return urllib.parse.unquote(match.group(1)) if match and ours else None


def _files(body):
    table = re.search(r'<table class="files">.*?</table>', body, re.S)
    files = []
    for row in re.findall(r"<tr>(.*?)</tr>", table.group(), re.S) if table else ():
        cells = re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)
        if len(cells) < 3:
            continue
        links = [(to_text(text), html.unescape(link)) for link, text in
                 re.findall(r'<a [^>]*href="([^"]+)"[^>]*>(.*?)</a>', cells[2], re.S)]
        paths = [path for path in (_repository_path(link) for _, link in links) if path]
        if not links:
            links = [("Origen", html.unescape(link))
                     for link in re.findall(r'data-url="([^"]+)"', row)]
        files.append(BookFile(to_text(cells[0]), to_text(cells[1]), paths, links))
    return files


_CELL = re.compile(r'(<tr class="[^"]*">\s*<td class="c[^"]*">)(.*?)(</td>)', re.S)


def _column_name(cell):
    return to_text(re.sub(r'<span class="role">.*?</span>', "", cell, flags=re.S))


def _dictionaries(body):
    tables = []
    for table in re.findall(r'<table class="dic">.*?</table>', body, re.S):
        caption = re.search(r"<caption>.*?<code>(.*?)</code>", table, re.S)
        tables.append((to_text(caption.group(1)) if caption else "",
                       [BookColumn(_column_name(cell), 'class="role"' in cell)
                        for _, cell, _ in _CELL.findall(table)]))
    return tables


def _steps(body):
    """Los pasos del flujo, con su sitio en la página: (contenido, inicio, fin)."""
    start = body.find('<div class="pipe">')
    start = body.find("<ol>", start) if start >= 0 else -1
    if start < 0:
        return []
    steps, depth, opened = [], 0, 0
    for tag in re.finditer(r"<(/?)(ol|ul|li)\b[^>]*>", body[start:]):
        closing, name = tag.groups()
        if name == "li" and depth == 1:
            if closing:
                steps.append((body[opened:start + tag.start()], opened, start + tag.start()))
            else:
                opened = start + tag.end()
        elif name != "li":
            depth += -1 if closing else 1
            if depth == 0:
                break
    return steps


def parse_flow(svg):
    """Reconstruye el flujo a partir de las posiciones del dibujo."""
    number = r"(-?[\d.]+)"
    nodes = [(html.unescape(name).strip(), float(x), float(y)) for x, y, name in re.findall(
        rf'<circle cx="{number}" cy="{number}" r="22"[^>]*>\s*<title>([^<]*)</title>', svg)]
    if not nodes:
        return Flow()
    labels = [(float(x), float(y), html.unescape(text).strip()) for x, y, text in re.findall(
        rf'<text x="{number}" y="{number}" font-size="9\.5"[^>]*>([^<]*)', svg)]
    links = []
    for path in re.findall(r'<path d="(M[^"]+)"[^>]*marker-end', svg):
        values = [float(value) for value in re.findall(r"-?\d+(?:\.\d+)?", path)]
        if len(values) < 4:
            continue
        (x1, y1), (x2, y2) = values[:2], values[-2:]
        if x1 == x2:  # una flecha vertical
            down = y2 >= y1
            first = _closest(nodes, lambda x, y: abs(x - x1) if (y < y1) == down else 1e6,
                             lambda x, y: abs(y - y1))
            last = _closest(nodes, lambda x, y: abs(x - x2) if (y > y2) == down else 1e6,
                            lambda x, y: abs(y - y2))
        else:
            first = _closest(nodes, lambda x, y: abs(x + 24 - x1) + abs(y - y1))
            last = _closest(nodes, lambda x, y: abs(x - 26 - x2) + abs(y - y2))
        if first is None or last is None or first == last:
            continue
        middle = (x1 + x2) / 2, (y1 + y2) / 2
        near = [(abs(x - middle[0]) + abs(y - middle[1]), text) for x, y, text in labels]
        distance, text = min(near, default=(99, ""))
        links.append((first, last, text if distance < 22 else ""))
    return Flow(nodes, links)


def _closest(nodes, distance, then=lambda x, y: 0):
    best = min(range(len(nodes)), key=lambda n: (distance(*nodes[n][1:]), then(*nodes[n][1:])))
    return best if distance(*nodes[best][1:]) < 12 else None


# --------------------------------------------------------- adaptación al panel ----

STYLE = """
@media all {
:root { --body: system-ui, sans-serif; --display: system-ui, sans-serif; --mono: ui-monospace, Menlo, Consolas, monospace; }
body { font-size: 14px; line-height: 1.5; background: #fff; }
main { padding: 0 14px 40px; margin: 0; max-width: none; }
.fhead { padding-top: 12px; }
.fhead h3, .p-ficha .fhead h3 { font-size: 24px; }
.fhead .res { font-size: 14.5px; }
.ftab .fn, .ftab .fn.long { font-size: 20px; }
.sec { grid-template-columns: minmax(0, 1fr); margin-top: 22px; }
.sec > .sn { display: none; } .sn-in { display: inline; color: #e3761b; margin-right: 7px; }
.sec h4 { font-size: 17px; }
nav.ir { position: sticky; top: 0; z-index: 9; display: flex; flex-wrap: wrap; margin: 0 -14px;
  padding: 4px 8px; background: #fff; border-bottom: 1px solid #d5dde3; }
nav.ir a { font-size: 12px; padding: 3px 6px; border-radius: 6px; text-decoration: none; white-space: nowrap; }
nav.ir a:hover { background: #eef3f6; }
a.gb, span.gb { display: inline-block; font-size: 12.5px; line-height: 1.3; padding: 4px 10px;
  border: 1px solid #b9c4cc; border-radius: 6px; background: #fff; color: #1f2d3a; text-decoration: none; }
a.gb:hover { background: #eef3f6; border-color: #7b68ee; }
a.gb.main { background: #7b68ee; border-color: #7b68ee; color: #fff; font-weight: 700; }
a.gb.main:hover { background: #6a57de; }
a.gb.done { border-color: #2e9e5b; color: #2e7d4b; background: #f0faf4; }
.gb.off { display: none; }
a.w, a.col { text-decoration: none; border-bottom: 1px dashed currentColor; }
a.w { color: #5b46d8; } a.w:hover, a.col:hover { background: #efecfd; }
a.col code, td.c a.col { color: #1d5fa8; }
.archivo { border-top: 1px solid #d5dde3; padding: 8px 0; }
.archivo .f { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 6px; align-items: center; }
.archivo .nota { color: #55636f; font-size: 12.5px; }
.montar { display: flex; flex-wrap: wrap; gap: 6px 10px; align-items: center; margin: 0 0 12px; }
.montar small { color: #55636f; flex: 1 1 180px; }
.pipe svg { width: 590px; max-width: none; }
.pipe svg a { cursor: pointer; } .pipe svg a:hover circle { stroke-width: 4; }
ol.pasos { list-style: none; padding-left: 0; } ol.pasos > li { position: relative; padding-left: 27px; margin: 7px 0; }
a.paso { position: absolute; left: 0; top: 2px; width: 17px; height: 17px; border: 1.5px solid #8c97a0; border-radius: 4px;
  text-align: center; line-height: 15px; font-size: 13px; font-weight: 700; color: #fff; text-decoration: none; }
a.paso.hecho { background: #2e9e5b; border-color: #2e9e5b; }
li:has(> a.paso.hecho) { color: #75828d; }
a.rol { font: 11.5px/1.2 sans-serif; display: inline-block; margin-left: 6px; padding: 2px 6px; border-radius: 9px;
  text-decoration: none; background: #eef3f6; color: #44515c; white-space: nowrap; }
a.rol:hover { outline: 1.5px solid #7b68ee; }
a.rol.clase { background: #e3761b; color: #fff; } a.rol.meta { background: #e8e4fd; color: #4a37b8; }
a.rol.omitir { text-decoration: line-through; color: #8c97a0; } a.rol.off { display: none; }
.marcado { animation: marca 1.6s; } @keyframes marca { from { background: #ffe9a8; } }
.pn { margin-top: 26px; }
}
@media (max-width: 640px) {
  table.dic thead { display: none; } table.dic, table.dic tbody, table.dic caption { display: block; }
  table.dic tr { display: block; border-bottom: 1px solid #d5dde3; padding: 7px 0; }
  table.dic td, table.dic td.c, table.dic td.c.lg { display: block; border: 0; padding: 0; width: auto; max-width: none;
    white-space: normal; overflow-wrap: anywhere; }
  table.dic td.t { display: none; } table.dic td.v { margin-top: 2px; }
  dl.facts { grid-template-columns: repeat(auto-fit, minmax(100px, 1fr)); }
}
"""
SCRIPT = """
function gualbeEstado(estado) {
  for (const id in estado) {
    const e = document.getElementById(id);
    if (e) { e.textContent = estado[id][0]; e.className = estado[id][1]; }
  }
}
function gualbeIr(id) {
  const e = document.getElementById(id);
  if (e) { const top = document.querySelector('nav.ir').offsetHeight + 8;
    window.scrollTo({top: e.getBoundingClientRect().top + window.scrollY - top});
    e.classList.remove('marcado'); void e.offsetWidth; e.classList.add('marcado'); }
}
"""


def order(kind, argument=""):
    """Una orden para el widget, escrita como enlace."""
    return f"{SCHEME}:{kind}/{urllib.parse.quote(str(argument), safe='')}"


def read_order(url):
    """('rol', '0-3') de «gualbe:rol/0-3», o None si es un enlace corriente."""
    if not url.lower().startswith(SCHEME + ":"):
        return None
    kind, _, argument = url[len(SCHEME) + 1:].partition("/")
    return kind, urllib.parse.unquote(argument)


def _button(identifier, link, text, style="gb"):
    return f'<a id="{identifier}" class="{style}" href="{link}">{html.escape(text)}</a>'


def compose(tutorial, style="", widgets=frozenset(), state=None, rich=True):
    """La página que se enseña en el panel.

    `widgets` son los nombres (`plain_name`) de los widgets instalados; `state`, el texto y
    la clase de cada control. Sin `rich` la leerá un QTextBrowser: sin gráficos ni scripts.
    """
    body = tutorial.body
    steps = _steps(body)
    for number, (item, start, end) in reversed(list(enumerate(steps))):
        mark = f'<a id="paso-{number}" class="paso" title="Marcar como hecho" ' \
               f'href="{order("paso", number)}"></a>' if rich else ""
        body = body[:start] + mark + item + body[end:]
    if steps:
        begin = body.find("<ol>", body.find('<div class="pipe">'))
        body = body[:begin] + '<ol class="pasos">' + body[begin + 4:]
    body = re.sub(r'<table class="files">.*?</table>', lambda _: _files_html(tutorial.files),
                  body, count=1, flags=re.S)
    body = _with_roles(body, tutorial)
    if tutorial.flow.nodes:
        body = _with_flow(body, tutorial, rich)
    body = _with_links(body, tutorial, widgets)
    body = re.sub(r'<div class="sec">(\s*<div class="sn">(\d+)</div>)',
                  r'<div class="sec" id="s\2">\1', body)
    body = re.sub(r'<div class="rx([^"]*)">', r'<div class="rx\1" id="s0">', body, count=1)
    if not rich:
        body = re.sub(r"<svg\b.*?</svg>", "", body, flags=re.S)
        body = re.sub(r'<div class="sn">\d+</div>', "", body)
        # Un QTextBrowser no entiende los márgenes de los botones ni de las etiquetas.
        body = re.sub(r'(<span class="sn-in">\d+)(</span>)', r"\1. \2", body)
        body = re.sub(r"</(a|span)>\s*<(a|span|small)\b", r"</\1> &nbsp; <\2", body)
    index = "".join(f'<a href="{order("ir", name)}">{text}</a> ' for name, text in SECTIONS
                    if f'id="{name}"' in body)
    page = f'<nav class="ir">{index}</nav>{body}'
    for identifier, (text, name) in (state or {}).items():
        page = re.sub(rf'(<a id="{re.escape(identifier)}" class=")[^"]*("[^>]*>)[^<]*',
                      lambda m, t=text, n=name: f"{m.group(1)}{n}{m.group(2)}{html.escape(t)}",
                      page, count=1)
    if not rich:
        return page
    style = re.sub(r"@font-face\s*{[^}]*}", "", style)
    style = re.sub(r"(@import|expression|</)[^;}]*", "", style)
    return (
        '<!DOCTYPE html><html lang="es"><head><meta charset="utf-8">'
        '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; '
        "style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src data: https:\">"
        f"<style>{style}{STYLE}</style><script>{SCRIPT}</script></head>"
        f'<body class="p-ficha"><main>{page}</main></body></html>')


def _files_html(files):
    parts = []
    for number, item in enumerate(files):
        links = " · ".join(f'<a href="{html.escape(link)}">{html.escape(text)}</a>'
                           for text, link in item.links)
        actions = ""
        if item.paths:
            actions = _button(f"ver-{number}", order("ver", number), "Ver") + \
                _button(f"cargar-{number}", order("cargar", number), "Cargar")
        parts.append(f'<div class="archivo"><code>{html.escape(item.name)}</code> '
                     f'<span class="nota">{html.escape(item.shape)}</span>'
                     f'<div class="f">{actions} <span class="nota">{links}</span></div></div>')
    return f'<div class="archivos">{"".join(parts)}</div>'


def _with_roles(body, tutorial):
    """Cada columna del diccionario lleva a los datos y enseña su rol en el widget."""
    numbers = iter(range(len(tutorial.tables)))

    def table(match):
        number = next(numbers)
        rows = iter(range(len(tutorial.tables[number][1])))

        def cell(found):
            row = next(rows)
            name = html.escape(tutorial.tables[number][1][row].name)
            key = f"{number}-{row}"
            return (f'{found.group(1)}<a class="col" href="{order("columna", key)}" '
                    f'title="Verla en los datos">{name}</a> '
                    f'<a id="rol-{key}" class="rol off" title="Cambiar su rol" '
                    f'href="{order("rol", key)}"></a>{found.group(3)}')
        return _CELL.sub(cell, match.group())
    return re.sub(r'<table class="dic">.*?</table>', table, body, flags=re.S)


def _with_flow(body, tutorial, rich):
    start = body.find('<div class="pipe">')
    end = body.find("</svg>", start)
    if start < 0 or end < 0:
        return body
    drawing = re.sub(
        r'<circle [^>]*r="22"[^>]*>\s*<title>([^<]*)</title></circle>(?:<circle [^>]*r="13"[^>]*/>)?',
        lambda m: f'<a href="{order("widget", html.unescape(m.group(1)))}">{m.group()}</a>',
        body[start:end])
    count = len(tutorial.flow.nodes) - len(tutorial.flow.sources())
    bar = ('<div class="montar">'
           + _button("flujo", order("flujo"), "Montar este flujo en el lienzo", "gb main")
           + f"<small>Añade {count} widget{'s' if count != 1 else ''} conectados a estos datos y "
           "una nota con los pasos."
           + (" También puedes pulsar uno del dibujo." if rich else "") + "</small></div>")
    return body[:start] + bar + drawing + body[end:]


def _with_links(body, tutorial, widgets):
    places = {column.name: f"{number}-{row}"
              for number, (_, columns) in reversed(list(enumerate(tutorial.tables)))
              for row, column in enumerate(columns)}

    def link(match):
        target = html.unescape(match.group(2))
        if target.startswith((SCHEME + ":", "#")):
            return match.group()
        target = urllib.parse.urljoin(tutorial.url, target)
        base = tutorial.url.rsplit("fichas/", 1)[0]
        page = re.match(re.escape(base) + r"fichas/([^/]+)/?$", target)
        if page:
            target = order("ficha", urllib.parse.unquote(page.group(1)))
        elif not target.startswith(("http://", "https://")):
            target = tutorial.url
        return f"{match.group(1)}{html.escape(target)}{match.group(3)}"

    def word(match):
        code, tag, name = match.group(1), match.group(2), match.group(3)
        if code is not None:
            place = places.get(to_text(code))
            return match.group() if place is None else \
                f'<a class="col" href="{order("columna", place)}">{match.group()}</a>'
        if tag is None:
            return match.group()
        plain = plain_name(html.unescape(name))
        if plain not in widgets or plain in LOADERS:
            return match.group()
        return f'<a class="w" title="Añadirlo al lienzo" ' \
               f'href="{order("widget", html.unescape(name))}">{match.group()}</a>'

    body = re.sub(r"<table\b.*?</table>|<svg\b.*?</svg>|<a\b.*?</a>|"
                  r"<code>([^<]*)</code>|<(strong|em)>([^<]*)</\2>", word, body, flags=re.S)
    return re.sub(r'(<a\b[^>]*?\bhref=")([^"]*)(")', link, body)


def steps_markdown(tutorial):
    """Los pasos del flujo como nota para el lienzo."""
    lines = [f"**{tutorial.number} {tutorial.title}**".replace("** ", "**"), ""]
    for number, step in enumerate(tutorial.steps, 1):
        step = re.sub(r"</?(strong|b)>", "**", step)
        step = re.sub(r"</?(em|i)>", "*", step)
        lines.append(f"{number}. {to_text(step)}")
    return "\n".join(lines + ["", tutorial.url])


def files_of(tutorial, catalog):
    """Los datasets del repositorio de esta ficha, en el orden del libro."""
    found: Dict[str, Optional[engine.Dataset]] = {}
    for item in tutorial.files:
        for path in item.paths:
            dataset = catalog.dataset_of(path)
            if dataset is not None:
                found.setdefault(dataset.key, dataset)
    for key, slug in catalog.tutorials.items():
        if slug == tutorial.slug:
            found.setdefault(key, catalog.datasets[key])
    return list(found.values())
