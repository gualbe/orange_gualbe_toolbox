# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_toolbox. See the LICENSE and NOTICE files for details.
"""Monta flujos de Orange por código y guarda capturas del lienzo y de los widgets. Lo lanza capturas.sh."""
import os, sys, time, tempfile
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen"); os.environ.setdefault("QT_SCALE_FACTOR", "2")
AQUI = os.path.dirname(os.path.abspath(__file__)); MANUAL = os.path.dirname(AQUI)
sys.path.insert(0, os.path.dirname(MANUAL))   # el add-on de este repositorio
import warnings; warnings.filterwarnings("ignore")
import logging; logging.disable(logging.WARNING)
from orangewidget import settings as _s
_s.set_widget_settings_dir_components(tempfile.mkdtemp(), "manual")   # nunca tocar los ajustes del usuario
from AnyQt.QtWidgets import QApplication
from AnyQt.QtGui import QPainter, QImage, QColor, QFont
from AnyQt.QtCore import QRectF, Qt, QPoint
import orangewidget.utils.webview   # el navegador de Qt, antes que la aplicación, como hace Orange
app = QApplication.instance() or QApplication(["manual"])
from Orange.canvas.config import Config
from orangewidget.workflow.discovery import WidgetDiscovery
from orangewidget.workflow.widgetsscheme import WidgetsScheme
from orangecanvas.registry.qt import QtWidgetRegistry
from orangecanvas.registry import WidgetRegistry
from orangecanvas.document.schemeedit import SchemeEditWidget
from importlib.metadata import EntryPoint
CAP = os.environ.get("SALIDA") or AQUI + "/cap"; DATOS = MANUAL + "/datos"; os.makedirs(CAP, exist_ok=True)
_reg = WidgetRegistry()
_d = WidgetDiscovery(_reg)
for paquete, nombre in (("Orange.widgets.data", "Data"), ("Orange.widgets.visualize", "V"), ("Orange.widgets.model", "Model"),
                        ("Orange.widgets.evaluate", "Evaluate"), ("Orange.widgets.unsupervised", "Unsupervised"), ("orangecontrib.orange_gualbe_toolbox.widgets", "Toolbox Gualbe")):
    _d.process_category_package(paquete)
REG = QtWidgetRegistry(_reg)
POR_NOMBRE = {w.name: w for w in _reg.widgets()}

class Flujo:
    def __init__(self):
        self.s = WidgetsScheme(); self.n = {}
        self.ed = SchemeEditWidget(); self.ed.setRegistry(REG); self.ed.resize(1200, 700); self.ed.setScheme(self.s)
    def nodo(self, widget, pos, titulo=None, **props):
        d = POR_NOMBRE[widget]
        node = self.s.new_node(d, title=titulo or widget, position=pos, properties=props or {})
        self.n[titulo or widget] = node; return node
    def une(self, a, sa, b, sb): return self.s.new_link(self.n[a], sa, self.n[b], sb)
    def w(self, t): return self.s.widget_for_node(self.n[t])
    def quieto(self):
        sm = self.s.signal_manager
        if sm.has_pending() or any(sm.is_blocking(x) for x in self.n.values()): return False
        for node in self.n.values():
            w = self.s.widget_for_node(node)
            if w is None: return False
            if getattr(w, "task", None) is not None or getattr(w, "_task", None) is not None: return False
            if any(getattr(getattr(w, t, None), "task", None) is not None for t in ("preview_worker", "catalog_worker", "book_worker")): return False
            for t in ("_after_preview", "_after_task", "_debounce", "_window_timer", "_filter_timer", "_preview_timer", "_search_timer", "_convert_timer", "_restore_timer"):
                q = getattr(w, t, None)
                if q is not None and hasattr(q, "isActive") and q.isActive(): return False
        return True
    def espera(self, maximo=180):
        t0 = time.time(); bien = 0
        while time.time() - t0 < maximo:
            app.processEvents(); time.sleep(.01)
            bien = bien + 1 if self.quieto() else 0
            if bien > 25: return
        raise SystemExit("no termina")
    def lienzo(self, nombre, escala=3):
        app.processEvents(); sc = self.ed.scene(); sc.clearSelection(); app.processEvents()
        r = sc.itemsBoundingRect().adjusted(-14, -10, 14, 10)
        im = QImage(int(r.width() * escala), int(r.height() * escala), QImage.Format_ARGB32); im.fill(QColor("white"))
        p = QPainter(im); p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing | QPainter.SmoothPixmapTransform)
        sc.render(p, QRectF(im.rect()), r); p.end(); im.save(f"{CAP}/{nombre}.png")
    def foto(self, t, nombre, ancho, alto, antes=None):
        w = self.w(t) if isinstance(t, str) else t
        w.show(); w.resize(ancho, alto)
        for _ in range(30): app.processEvents(); time.sleep(.01)
        if antes: antes(w)
        for _ in range(30): app.processEvents(); time.sleep(.01)
        w.grab().save(f"{CAP}/{nombre}.png")
def rect(w, hijo):
    """Rectángulo (en fracción de la ventana) de un control, para las llamadas numeradas."""
    p = hijo.mapTo(w, QPoint(0, 0)); return (p.x() / w.width(), p.y() / w.height(), hijo.width() / w.width(), hijo.height() / w.height())
def mensajes(w):
    return [str(m) for g in w.message_groups for m in g.active]
