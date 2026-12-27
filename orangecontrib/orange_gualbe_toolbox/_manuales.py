# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_toolbox. See the LICENSE and NOTICE files for details.

"""El manual de usuario, en el menú de Orange: Help → Add-on User Manuals.

Fichero común a los add-ons ``orange_gualbe_*``: se copia igual en todos. Cada uno se apunta al
cargarse (``registra(NAME)`` en ``widgets/__init__.py``) y el primero añade el submenú, así que salen
los que estén instalados, sean los que sean. La lista vive en la clase de la ventana de Orange, con el
nombre ``LISTA`` y la forma ``{paquete: (nombre, destino)}``: no los cambies, porque los comparten las
versiones de add-ons distintos.

No modifica ningún fichero de Orange. Orange carga los add-ons antes de crear su ventana; fuera de
Orange (un programa, una prueba) no hace nada, y si Orange cambiase ese menú, solo faltaría el enlace.
"""
import functools
import logging
import os
import sys

MENU = "Add-on User Manuals"
LISTA = "_orange_gualbe_manuales"
PAQUETE = __name__.split(".")[-2]
AQUI = os.path.dirname(os.path.abspath(__file__))
log = logging.getLogger(__name__)


def destino():
    """El manual que va dentro del paquete, si lo lleva (add-ons sin web pública); si no, el de la web."""
    dentro = os.path.join(AQUI, "_manual", "index.html")
    return dentro if os.path.exists(dentro) else f"https://gualbe.github.io/{PAQUETE}/"


def registra(nombre):
    """Apunta el manual de este add-on, con el nombre de su categoría."""
    lienzo = sys.modules.get("orangecanvas.application.canvasmain")
    if lienzo is None:
        return
    try:
        ventana = lienzo.CanvasMainWindow
        if LISTA not in vars(ventana):
            _amplia(ventana)
        getattr(ventana, LISTA)[PAQUETE] = (nombre, destino())
    except Exception:  # pylint: disable=broad-except
        log.warning("No se ha podido añadir el manual al menú Help", exc_info=True)


def _amplia(ventana):
    manuales, original = {}, ventana.setup_menu

    @functools.wraps(original)
    def setup_menu(self):
        original(self)
        try:
            _pon_menu(self, manuales)
        except Exception:  # pylint: disable=broad-except
            log.warning("No se ha podido crear el menú %s", MENU, exc_info=True)

    ventana.setup_menu = setup_menu
    setattr(ventana, LISTA, manuales)


def _pon_menu(ventana, manuales):
    from AnyQt.QtWidgets import QAction, QMenu
    ayuda = ventana.help_menu
    menu = QMenu(MENU, ayuda, objectName="addon-user-manuals-menu")
    for nombre, donde in sorted(manuales.values(), key=lambda m: m[0].casefold()):
        accion = QAction(nombre.replace("&", "&&"), menu, statusTip=donde, toolTip=donde)
        accion.setMenuRole(QAction.NoRole)      # que macOS no se lo lleve a otro menú por su nombre
        accion.triggered.connect(functools.partial(_abre, donde))
        menu.addAction(accion)
    # Debajo de Example Workflows; si no está, al final
    acciones = ayuda.actions()
    ejemplos = getattr(ventana, "examples_action", None)
    sitio = acciones.index(ejemplos) + 1 if ejemplos in acciones else len(acciones)
    ayuda.insertMenu(acciones[sitio] if sitio < len(acciones) else None, menu)


def _abre(donde, *_):
    from AnyQt.QtCore import QUrl
    from AnyQt.QtGui import QDesktopServices
    QDesktopServices.openUrl(QUrl(donde) if donde.startswith("https://") else QUrl.fromLocalFile(donde))
