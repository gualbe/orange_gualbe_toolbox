# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_toolbox. See the LICENSE and NOTICE files for details.

"""El manual sale en Help → Add-on User Manuals, en la ventana de verdad de Orange.

Fichero común a los add-ons ``orange_gualbe_*``. Uso: python tests/test_manuales.py
"""
import importlib.util
import logging
import os
import sys
import tempfile
import traceback

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAQUETE = os.path.basename([d.path for d in os.scandir(os.path.join(RAIZ, "orangecontrib"))
                            if d.name.startswith("orange_gualbe_")][0])
sys.path.insert(0, RAIZ)
import orangecontrib  # noqa: E402
orangecontrib.__path__ = [os.path.join(RAIZ, "orangecontrib")] + list(orangecontrib.__path__)

from AnyQt.QtCore import QSettings  # noqa: E402
from AnyQt.QtGui import QDesktopServices  # noqa: E402
# Los ajustes, en una carpeta temporal: la prueba no toca los de quien use este equipo
QSettings.setDefaultFormat(QSettings.IniFormat)
QSettings.setPath(QSettings.IniFormat, QSettings.UserScope, tempfile.mkdtemp())

MODULO = f"orangecontrib.{PAQUETE}._manuales"
assert "orangecanvas.application.canvasmain" not in sys.modules
manuales = importlib.import_module(MODULO)
manuales.registra("Fuera de Orange")                 # sin el lienzo cargado, ni hace nada ni lo carga
assert "orangecanvas.application.canvasmain" not in sys.modules

from Orange.canvas import config  # noqa: E402
from Orange.canvas.mainwindow import MainWindow  # noqa: E402
from orangecanvas import config as config_lienzo  # noqa: E402
from orangecanvas.application.application import CanvasApplication  # noqa: E402
from orangecanvas.application.canvasmain import CanvasMainWindow  # noqa: E402
from orangecanvas.utils.overlay import NotificationServer  # noqa: E402

config_lienzo.set_default(config.Config())
app = CanvasApplication(["prueba"])
original = CanvasMainWindow.setup_menu


def limpia():
    CanvasMainWindow.setup_menu = original
    if manuales.LISTA in vars(CanvasMainWindow):
        delattr(CanvasMainWindow, manuales.LISTA)


def carga():
    """Como al arrancar Orange: se importa el paquete de widgets."""
    nombre = f"orangecontrib.{PAQUETE}.widgets"
    sys.modules.pop(nombre, None)
    return importlib.import_module(nombre)


def otro_addon(paquete, nombre):
    """Otro orange_gualbe_*, con su propia copia del módulo."""
    spec = importlib.util.spec_from_file_location(f"orangecontrib.{paquete}._manuales", manuales.__file__)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    modulo.registra(nombre)


def submenus(ventana):
    return [a.menu() for a in ventana.help_menu.actions() if a.menu() and a.text() == manuales.MENU]


def test_sale_el_manual_y_se_abre():
    widgets = carga()
    ventana = MainWindow()
    menu, = submenus(ventana)
    accion, = menu.actions()
    assert accion.text().replace("&&", "&") == widgets.NAME, accion.text()
    textos = [a.text() for a in ventana.help_menu.actions()]
    assert textos.index(manuales.MENU) == textos.index("Example Workflows") + 1, textos
    abiertos, QDesktopServices.openUrl = [], staticmethod(lambda url: abiertos.append(url) or True)
    accion.trigger()
    url, = abiertos
    if url.isLocalFile():
        assert os.path.exists(url.toLocalFile()), url
    else:
        assert url.toString() == f"https://gualbe.github.io/{PAQUETE}/", url


def test_un_solo_submenu_con_todos_por_orden():
    for primero in (True, False):
        limpia()
        if primero:
            nombre = carga().NAME
        otro_addon("orange_gualbe_zz", "zz & último")
        otro_addon("orange_gualbe_aa", "AA primero")
        if not primero:
            nombre = carga().NAME
        carga()                                      # cargarlo dos veces no lo repite
        ventana = MainWindow()
        ventana.set_notification_server(NotificationServer())
        for v in (ventana, ventana.create_new_window()):
            menu, = submenus(v)
            assert [a.text() for a in menu.actions()] == ["AA primero", nombre.replace("&", "&&"), "zz && último"]


def test_si_orange_cambia_su_menu_se_abre_igual():
    def cambiado(self):
        original(self)
        self.help_menu = None
    CanvasMainWindow.setup_menu = cambiado
    carga()
    logging.disable(logging.WARNING)                 # el aviso que deja en el registro es el esperado
    try:
        assert MainWindow().menuBar().actions()
    finally:
        logging.disable(logging.NOTSET)


if __name__ == "__main__":
    fallos = 0
    for nombre_test, prueba in [(k, v) for k, v in list(globals().items()) if k.startswith("test_")]:
        limpia()
        try:
            prueba()
            print("  ✔", nombre_test)
        except Exception:  # pylint: disable=broad-except
            fallos += 1
            print("  FAIL", nombre_test)
            traceback.print_exc()
    print("Todo en verde" if not fallos else f"FAIL: {fallos}")
    sys.stdout.flush()
    os._exit(1 if fallos else 0)                     # sin destruir las ventanas: PyQt puede caerse al salir
