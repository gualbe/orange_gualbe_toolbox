# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_toolbox. See the LICENSE and NOTICE files for details.

"""Workflows de ejemplo: montarlos, abrirlos y revisarlos con los widgets de verdad.

Fichero común a los add-ons ``orange_gualbe_*``: no nombra ninguno. El paquete, sus
widgets y la carpeta de los ejemplos salen de ``pyproject.toml``. Lo usan
``generar_ejemplos.py`` (que describe los ejemplos) y ``tests/test_ejemplos.py``.

Se importa antes que nada de Orange: usa el código del repo aunque la app tenga el
add-on instalado, y aísla los ajustes, sin leer ni escribir los del usuario. Con
``EJEMPLOS_INSTALADO=1`` usa en cambio el paquete instalado y los puntos de entrada
reales (``tests/comprobar_wheel_ejemplos.py``).
"""
import atexit
import base64
import copy
import io
import logging
import os
import pickletools
import re
import shutil
import sys
import tempfile
import time
import tomllib
import traceback
import warnings
from importlib.metadata import EntryPoint, PackageNotFoundError, distribution
from xml.etree import ElementTree

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
warnings.simplefilter("ignore")

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INSTALADO = os.environ.get("EJEMPLOS_INSTALADO") == "1"
with open(os.path.join(REPO, "pyproject.toml"), "rb") as _f:
    _PROYECTO = tomllib.load(_f)["project"]
PAQUETE = _PROYECTO["name"]
_PUNTOS = _PROYECTO["entry-points"]
(_MODULO,) = _PUNTOS["orange.widgets.tutorials"].values()
CARPETA = os.path.join(REPO, *_MODULO.split("."))

if not INSTALADO:
    sys.path.insert(0, REPO)
    import orangecontrib
    orangecontrib.__path__ = [os.path.join(REPO, "orangecontrib")] + [
        p for p in orangecontrib.__path__ if not p.startswith(REPO)]

# --------------------------------------------------------------- aislamiento
from AnyQt.QtCore import QCoreApplication, QRectF, QSettings, Qt  # noqa: E402

_TEMPORALES = []


def temporal():
    """Una carpeta que se borra al terminar, también con ``termina``."""
    _TEMPORALES.append(tempfile.mkdtemp(prefix="ejemplos_"))
    return _TEMPORALES[-1]


@atexit.register
def _borra():
    for carpeta in _TEMPORALES:
        shutil.rmtree(carpeta, ignore_errors=True)


def termina(codigo=0):
    """Sale sin destruir el lienzo, que a veces cierra Python con un fallo. ``os._exit`` se
    salta ``atexit``: por eso borra antes las carpetas temporales."""
    _borra()
    sys.stdout.flush()
    os._exit(codigo)


_TEMPORAL = temporal()
# Los add-ons bilingües guardan el idioma en ~/.config/<paquete>
os.environ["XDG_CONFIG_HOME"] = _TEMPORAL
QSettings.setDefaultFormat(QSettings.Format.IniFormat)
QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, _TEMPORAL)
QCoreApplication.setOrganizationName("ejemplos")
QCoreApplication.setApplicationName("ejemplos")

from orangewidget.settings import set_widget_settings_dir_components  # noqa: E402

set_widget_settings_dir_components(_TEMPORAL, "aislado")

from AnyQt.QtWidgets import QApplication  # noqa: E402

app = QApplication.instance() or QApplication(["ejemplos"])
app.setQuitOnLastWindowClosed(False)

from Orange.canvas.config import Config  # noqa: E402
from Orange.widgets.utils.filedialogs import RecentPath  # noqa: E402
from orangecanvas import config  # noqa: E402
from orangecanvas.registry.qt import QtWidgetRegistry  # noqa: E402
from orangecanvas.registry import WidgetRegistry  # noqa: E402
from orangecanvas.utils import name_lookup  # noqa: E402
from orangecanvas.scheme import Scheme, SchemeLink, SchemeNode, SchemeTextAnnotation  # noqa: E402
from orangewidget.workflow.discovery import WidgetDiscovery  # noqa: E402
from orangewidget.workflow.widgetsscheme import WidgetsScheme  # noqa: E402

config.set_default(Config())
# El editor que usa ``dibuja`` crearía ahí ~/Library/Application Support/ejemplos
config.data_dir = lambda: _TEMPORAL
# File guarda objetos RecentPath, que solo caben en pickle: el aviso es normal
logging.getLogger("orangecanvas.scheme.readwrite").setLevel(logging.CRITICAL)

#: Excepciones que saltan dentro de los widgets: Orange las enseñaría en un diálogo.
EXCEPCIONES = []


def _anota_excepcion(*a):
    EXCEPCIONES.append("".join(traceback.format_exception(*a)))
    print(EXCEPCIONES[-1], file=sys.stderr, flush=True)


sys.excepthook = _anota_excepcion


def _puntos_de_dependencias():
    """Los widgets de los add-ons de los que depende este (p. ej. Orange3-Timeseries)."""
    for requisito in _PROYECTO.get("dependencies", []):
        nombre = re.match(r"[\w.-]+", requisito).group()
        if nombre.lower() == "orange3":
            continue
        try:
            yield from distribution(nombre).entry_points.select(group="orange.widgets")
        except PackageNotFoundError:
            print(f"AVISO: falta {nombre}, del que depende {PAQUETE}", file=sys.stderr)


def _registro():
    registro = WidgetRegistry()
    if INSTALADO:
        puntos = config.default.widgets_entry_points()
    else:
        puntos = [EntryPoint("Orange Widgets", "Orange.widgets", "orange.widgets")] + [
            EntryPoint(nombre, modulo, "orange.widgets")
            for nombre, modulo in _PUNTOS["orange.widgets"].items()] \
            + list(_puntos_de_dependencias())
    WidgetDiscovery(registro).run(puntos)
    for w in registro.widgets():        # sin distribución, Orange no pone el proyecto
        if not w.project_name:
            w.project_name = "Orange3" if w.qualified_name.startswith("Orange.") else PAQUETE
    return registro


REGISTRO = QtWidgetRegistry(_registro())


def widget(clase):
    """La descripción de un widget por el nombre de su clase, completo o corto."""
    vistos = [w for w in REGISTRO.widgets()
              if clase in (w.qualified_name, w.qualified_name.rsplit(".", 1)[-1])]
    if len(vistos) != 1:
        raise LookupError(f"{clase}: {len(vistos)} widgets con ese nombre")
    return vistos[0]


def es_propio(nodo):
    return nodo.description.qualified_name.startswith(f"orangecontrib.{PAQUETE}.")


# ----------------------------------------------------------- ajustes de datos
def datos_de_orange(fichero):
    """Ajustes de File para un conjunto de los que trae Orange."""
    return dict(source=0, recent_paths=[RecentPath("", "sample-datasets", fichero)])


def datos_del_ejemplo(fichero):
    """Ajustes de File para un fichero que va junto al .ows, dentro del paquete.

    Decláralo también en ``package-data``."""
    return dict(source=0, recent_paths=[RecentPath("", "basedir", fichero)])


def elige_filas(variable, valor):
    """Para ``prepara``: Select Rows se queda con las filas de ese valor (discreto)."""
    def prepara(w):
        var = w.data.domain[variable]
        w.remove_all_rows()
        w.add_row(var, 0, (var.values.index(valor) + 1,))
        w.conditions_changed()
    return prepara


# -------------------------------------------------------------- abrir y esperar
def _ocupado(esquema):
    senales = esquema.signal_manager
    if senales.has_pending():
        return True
    for nodo in esquema.nodes:
        w = esquema.widget_for_node(nodo)
        if (w.isInvalidated() or not w.isReady() or nodo.processing_state
                or getattr(w, "task", None) is not None and hasattr(w, "on_done")):
            return True
    return False


def espera(esquema, segundos=60, calma=0.25):
    """Atiende a Qt hasta que nadie calcule durante ``calma`` segundos."""
    limite = time.monotonic() + segundos
    quieto = time.monotonic()
    while time.monotonic() < limite:
        vuelta = time.monotonic()
        app.processEvents()
        time.sleep(0.005)
        # Una vuelta larga es que alguien ha calculado dentro de ella: no cuenta como calma
        if _ocupado(esquema) or time.monotonic() - vuelta > calma / 2:
            quieto = time.monotonic()
        elif time.monotonic() - quieto > calma:
            return
    raise TimeoutError(f"el flujo sigue calculando tras {segundos} s")


def _esquema(basedir):
    esquema = WidgetsScheme()
    esquema.set_runtime_env("basedir", basedir)
    esquema.widget_manager.set_creation_policy(esquema.widget_manager.Immediate)
    return esquema


def abre(ruta, segundos=60):
    """Abre un .ows como el lienzo. Devuelve el esquema, los errores de carga y el tiempo."""
    inicio = time.monotonic()
    esquema, errores = _esquema(os.path.dirname(os.path.abspath(ruta))), []
    with open(ruta, "rb") as f:
        esquema.load_from(f, registry=REGISTRO, error_handler=errores.append)
    espera(esquema, segundos)
    return esquema, errores, time.monotonic() - inicio


def cierra(esquema):
    esquema.clear()
    app.processEvents()


# -------------------------------------------------------------------- revisar
def mensajes(w, *clases):
    """Mensajes activos del widget: ``("Error", "texto")``… Sin clases, todos."""
    return [(type(g).__name__, str(m)) for g in w.message_groups for m in g.active
            if not clases or type(g).__name__ in clases]


def revisa(esquema, avisos=(), vacios=()):
    """Problemas de un flujo abierto; una lista vacía si está bien.

    ``avisos``: trozos de los avisos que se esperan. ``vacios``: títulos de nodos que
    pueden recibir una entrada sin datos (p. ej. tras un widget que pide una selección).
    """
    problemas = ["excepción: " + e.strip().splitlines()[-1] for e in EXCEPCIONES]
    for nodo in esquema.nodes:
        for clase, texto in mensajes(esquema.widget_for_node(nodo), "Error", "Warning"):
            if clase == "Error" or not any(a in texto for a in avisos):
                problemas.append(f"{nodo.title}: {clase}: {texto}")
    for enlace in esquema.links:
        valores = list(esquema.signal_manager.link_contents(enlace).values())
        if (not valores or any(v is None for v in valores)) \
                and enlace.sink_node.title not in vacios:
            problemas.append(f"{enlace.source_node.title} → {enlace.sink_node.title}: sin datos")
        elif any(hasattr(v, "domain") and hasattr(v, "__len__") and not len(v) for v in valores):
            problemas.append(f"{enlace.source_node.title} → {enlace.sink_node.title}: tabla vacía")
    return problemas


_RUTA = re.compile(r"/Users/|/home/|/Applications/|/private/|/tmp/|/var/|[A-Za-z]:[\\/](?!/)|file:")


def textos(ruta):
    """Todo lo que guarda un .ows: el XML y las cadenas de los ajustes en pickle."""
    arbol = ElementTree.parse(ruta)
    for elemento in arbol.iter():
        yield from elemento.attrib.values()
        if elemento.get("format") == "pickle":
            datos = base64.b64decode(elemento.text)
            yield from (a for _, a, _ in pickletools.genops(datos) if isinstance(a, str))
        elif elemento.text:
            yield elemento.text


def rutas_personales(ruta):
    casa = os.path.expanduser("~")
    return [t for t in textos(ruta) if _RUTA.search(t) or casa in t]


def ajustes_que_faltan(esquema):
    """Ajustes que el .ows no fija: al abrirlo tomarían el último valor del usuario."""
    faltan = {}
    for nodo in esquema.nodes:
        w = esquema.widget_for_node(nodo)
        sobra = set(w.settingsHandler.pack_data(w)) - set(nodo.properties)
        if sobra:
            faltan[nodo.title] = sorted(sobra)
    return faltan


# -------------------------------------------------------------------- generar
def _limpia(ajustes, contextos=False):
    """Quita lo que depende del ordenador o del día en que se genera."""
    ajustes = dict(ajustes)
    if "savedWidgetGeometry" in ajustes:
        ajustes["savedWidgetGeometry"] = None
    if "context_settings" in ajustes:       # llevan la hora; se rehacen al llegar los datos
        ajustes["context_settings"] = ajustes["context_settings"][:1] if contextos else []
        for contexto in ajustes["context_settings"]:
            contexto.time = 0
    if "recent_paths" in ajustes:
        ajustes["recent_paths"] = [
            RecentPath("", r.prefix, r.relpath, sheet=r.sheet, file_format=r.file_format)
            for r in ajustes["recent_paths"][:1]]
    if "recent_urls" in ajustes:
        ajustes["recent_urls"] = []
    return ajustes


def genera(ejemplo, carpeta=CARPETA):
    """Escribe el .ows de un ejemplo y devuelve su ruta.

    ``ejemplo``: diccionario con ``fichero``, ``titulo``, ``descripcion``,
    ``nodos`` ``{id: (clase, título o None, (x, y), ajustes)}``,
    ``enlaces`` ``[(id, salida, id, entrada)]`` y ``notas`` ``[(x, y, ancho, alto, texto)]``;
    si hace falta, ``avisos`` y ``vacios`` como en ``revisa``, y ``prepara``
    ``{id: función(widget)}`` para lo que solo se puede elegir con los datos ya cargados
    (la clase objetivo, unas ediciones, los *contextos*: condiciones de Select Rows, ejes de
    un gráfico…): la función lo pone en el widget y solo de esos nodos se guarda el contexto.

    Primero lo monta con los widgets de verdad, para que un ajuste, un canal o un enlace
    mal puesto falle aquí, y para guardar **todos** los ajustes: los que faltan en un
    .ows los toma Orange de los últimos que usó cada usuario.
    Los que da ``nodos`` se guardan tal cual, aunque el widget los cambie al abrirse (p. ej.
    los que rellena con lo de cada ordenador si están vacíos).

    Hay que generarlos con la Orange más antigua que se use (hoy, Orange.app 3.40): la
    nueva entiende los ajustes de la vieja, pero no al revés. File, por ejemplo, guarda
    ``recent_paths`` en la 3.40 y ``active_path`` en la 3.41.
    """
    vivo, nodos = _esquema(carpeta), {}
    for clave, (clase, titulo, pos, ajustes) in ejemplo["nodos"].items():
        desc = widget(clase)
        # Sin versión, Orange los tomaría por ajustes de una versión antigua y los migraría
        version = getattr(name_lookup(desc.qualified_name), "settings_version", 1)
        nodos[clave] = SchemeNode(desc, title=titulo or desc.name, position=pos,
                                  properties={"__version__": version, **copy.deepcopy(ajustes)})
        vivo.add_node(nodos[clave])
        reales = vivo.widget_for_node(nodos[clave]).settingsHandler
        raros = set(ajustes) - set(reales.known_settings) - set(reales.provider.providers) \
            - {"__version__", "context_settings"}
        if raros:
            raise ValueError(f"{nodos[clave].title}: ajustes desconocidos: {sorted(raros)}. "
                             "¿Es una Orange más nueva que Orange.app?")
    for de, salida, a, entrada in ejemplo["enlaces"]:
        vivo.add_link(SchemeLink(nodos[de], nodos[de].output_channel(salida),
                                 nodos[a], nodos[a].input_channel(entrada)))
    espera(vivo)
    prepara = ejemplo.get("prepara", {})
    for clave in nodos:             # en orden: cada uno puede cambiar los datos del siguiente
        if clave in prepara:
            prepara[clave](vivo.widget_for_node(nodos[clave]))
            espera(vivo)
    problemas = revisa(vivo, ejemplo.get("avisos", ()), ejemplo.get("vacios", ()))
    if problemas:
        raise RuntimeError(ejemplo["fichero"] + ":\n  " + "\n  ".join(problemas))
    for nodo in vivo.nodes:         # no son fallos, pero se ven en el lienzo
        for clase, texto in mensajes(vivo.widget_for_node(nodo)):
            print(f"  {nodo.title}: {clase}: {texto!r}")

    # El que se guarda no tiene widgets: así nada reescribe los ajustes ya limpios
    esquema = Scheme(title=ejemplo["titulo"], description=ejemplo["descripcion"])
    copias = {}
    for clave, nodo in nodos.items():
        w = vivo.widget_for_node(nodo)
        copias[clave] = SchemeNode(nodo.description, title=nodo.title, position=nodo.position,
                                   properties=_limpia({**w.settingsHandler.pack_data(w),
                                                       **ejemplo["nodos"][clave][3]},
                                                      clave in prepara))
        esquema.add_node(copias[clave])
    for de, salida, a, entrada in ejemplo["enlaces"]:
        esquema.add_link(SchemeLink(copias[de], copias[de].output_channel(salida),
                                    copias[a], copias[a].input_channel(entrada)))
    for x, y, ancho, alto, texto in ejemplo["notas"]:
        esquema.add_annotation(SchemeTextAnnotation(
            (x, y, ancho, alto), texto, font={"family": "Helvetica", "size": 14}))
    salida = io.BytesIO()
    esquema.save_to(salida, pretty=True, pickle_fallback=True)
    cierra(vivo)
    ruta = os.path.join(carpeta, ejemplo["fichero"])
    with open(ruta, "wb") as f:
        f.write(salida.getvalue())
    return ruta


# -------------------------------------------------------------------- dibujar
_editores = []      # soltar el esquema de un editor vivo cierra Python


def dibuja(esquema, ruta, escala=2, margen=14):
    """Guarda en PNG el flujo tal y como lo pinta el lienzo."""
    from AnyQt.QtGui import QColor, QImage, QPainter
    from orangecanvas.document.schemeedit import SchemeEditWidget
    editor = SchemeEditWidget()
    _editores.append(editor)
    editor.setRegistry(REGISTRO)
    editor.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
    editor.resize(1200, 700)
    editor.setScheme(esquema)
    editor.show()
    for _ in range(30):
        app.processEvents()
        time.sleep(0.01)
    escena = editor.scene()
    escena.clearSelection()
    app.processEvents()
    r = escena.itemsBoundingRect().adjusted(-margen, -margen, margen, margen)
    imagen = QImage(int(r.width() * escala), int(r.height() * escala),
                    QImage.Format.Format_ARGB32)
    imagen.setDevicePixelRatio(escala)
    imagen.fill(QColor("white"))
    p = QPainter(imagen)
    p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing
                     | QPainter.RenderHint.SmoothPixmapTransform)
    escena.render(p, QRectF(0, 0, r.width(), r.height()), r)
    p.end()
    imagen.save(ruta)
    editor.hide()
