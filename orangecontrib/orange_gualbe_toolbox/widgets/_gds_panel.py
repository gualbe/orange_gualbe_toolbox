# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_toolbox. See the LICENSE and NOTICE files for details.

"""El panel de Gualbe Datasets con la ficha del libro.

Enseña la página con el navegador de Qt. Si la instalación de Orange no lo tiene, con un
QTextBrowser: se pierden los gráficos, pero el texto y los botones funcionan igual. Los enlaces
nunca se siguen aquí dentro: los `gualbe:…` salen por la señal `ordered` y los demás se abren
en el navegador del usuario.
"""
import json

from AnyQt.QtCore import Qt, QUrl, pyqtSignal
from AnyQt.QtGui import QDesktopServices, QGuiApplication
from AnyQt.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QPushButton, QSizePolicy, QStackedWidget, QTextBrowser,
    QToolButton, QVBoxLayout, QWidget,
)

try:  # tiene que importarse antes de crear la QApplication, o Qt se niega
    from AnyQt.QtWebEngineCore import QWebEnginePage
    from AnyQt.QtWebEngineWidgets import QWebEngineView
except ImportError:  # pragma: no cover
    try:  # Qt 5
        from AnyQt.QtWebEngineWidgets import QWebEnginePage, QWebEngineView
    except ImportError:
        QWebEnginePage = QWebEngineView = None

from orangecontrib.orange_gualbe_toolbox.widgets import _gds_book as book

MIN_WIDTH = 300


def follow(url, ordered):
    """Una orden va al widget y un enlace de verdad, al navegador del usuario."""
    text = url.toString(QUrl.FullyEncoded)
    found = book.read_order(text)
    if found is not None:
        ordered.emit(*found)
    elif url.scheme() in ("http", "https"):
        QDesktopServices.openUrl(url)


if QWebEngineView is not None:
    class _Page(QWebEnginePage):
        ordered = pyqtSignal(str, str)

        def acceptNavigationRequest(self, url, kind, main_frame):
            if kind == QWebEnginePage.NavigationTypeLinkClicked or \
                    url.scheme() == book.SCHEME:
                follow(url, self.ordered)
                return False
            # Lo único que se carga es lo que pone `setHtml`.
            return main_frame and url.scheme() == "data"

        def createWindow(self, _kind):
            return None

        def javaScriptConsoleMessage(self, *_):
            pass

    class WebView(QWebEngineView):
        """La ficha con sus gráficos."""
        rich = True
        ordered = pyqtSignal(str, str)

        def __init__(self, parent=None):
            super().__init__(parent)
            self._page = _Page(self)
            self._page.ordered.connect(self.ordered)
            self.setPage(self._page)
            self.setContextMenuPolicy(Qt.NoContextMenu)
            self._state = {}
            self.loadFinished.connect(lambda _: self.set_state(self._state))

        def show_page(self, page, url):
            self.setHtml(page, QUrl(url))

        def set_state(self, state):
            self._state = state
            self._page.runJavaScript(
                f"window.gualbeEstado && gualbeEstado({json.dumps(state)})")

        def go_to(self, name):
            self._page.runJavaScript(f"window.gualbeIr && gualbeIr({json.dumps(name)})")
else:  # pragma: no cover
    WebView = None


class TextView(QTextBrowser):
    """La ficha sin gráficos, para un Orange sin navegador integrado."""
    rich = False
    ordered = pyqtSignal(str, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setOpenLinks(False)
        self.setFrameShape(QFrame.NoFrame)
        self.anchorClicked.connect(lambda url: follow(url, self.ordered))

    def show_page(self, page, _url):
        place = self.verticalScrollBar().value()
        self.setHtml(page)
        self.verticalScrollBar().setValue(place)

    def go_to(self, name):
        self.scrollToAnchor(name)


def default_view():
    """El navegador de Qt, si se puede. Sin pantalla no: el de Qt 6.8 cierra el programa."""
    if WebView is None or QGuiApplication.platformName() in ("offscreen", "minimal"):
        return TextView
    return WebView


class BookPanel(QWidget):
    """Cabecera, ficha y, cuando no hay ficha, una explicación."""
    ordered = pyqtSignal(str, str)
    closed = pyqtSignal()
    hint_clicked = pyqtSignal()
    view_class = None    # para elegir otro visor en las pruebas

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumWidth(MIN_WIDTH)
        self.view = None     # el navegador no se crea hasta que hace falta
        self.tutorial = None
        self._style = ""
        self._widgets = frozenset()
        self._state = {}
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        row = QHBoxLayout()
        self.title_label = QLabel("<b>Tutorial</b>")
        self.title_label.setTextFormat(Qt.RichText)
        self.title_label.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.web_button = QToolButton(self, text="Abrir en la web")
        self.web_button.setAutoRaise(True)
        self.web_button.setToolTip("Abre esta ficha del libro en tu navegador.")
        self.web_button.clicked.connect(self._open_web)
        self.close_button = QToolButton(self, text="✕")
        self.close_button.setAutoRaise(True)
        self.close_button.setToolTip("Ocultar el tutorial. Se vuelve a abrir con el botón "
                                     "«Tutorial».")
        self.close_button.clicked.connect(self.closed)
        row.addWidget(self.title_label, 1)
        row.addWidget(self.web_button)
        row.addWidget(self.close_button)
        layout.addLayout(row)
        self.notice = QLabel(wordWrap=True)
        self.notice.setStyleSheet("background: #EFECFD; color: #33286F; padding: 6px 8px; "
                                  "border-radius: 5px;")
        self.notice.hide()
        layout.addWidget(self.notice)

        self.stack = QStackedWidget(self)
        layout.addWidget(self.stack, 1)
        self.hint = QFrame(self)
        self.hint.setFrameShape(QFrame.StyledPanel)
        inner = QVBoxLayout(self.hint)
        inner.addStretch(1)
        self.hint_label = QLabel(wordWrap=True)
        self.hint_label.setAlignment(Qt.AlignCenter)
        self.hint_label.setStyleSheet("color: #808080;")
        self.hint_button = QPushButton(self, autoDefault=False)
        self.hint_button.clicked.connect(self.hint_clicked)
        inner.addWidget(self.hint_label)
        inner.addWidget(self.hint_button, 0, Qt.AlignHCenter)
        inner.addStretch(1)
        self.stack.addWidget(self.hint)
        self.show_hint("")

    def show_hint(self, text, button=""):
        self.tutorial = None
        self.title_label.setText("<b>Tutorial</b>")
        self.web_button.hide()
        self.say("")
        self.hint_label.setText(text)
        self.hint_button.setText(button)
        self.hint_button.setVisible(bool(button))
        self.stack.setCurrentWidget(self.hint)

    def show_tutorial(self, tutorial, style, widgets, state):
        if self.view is None:
            self.view = (self.view_class or default_view())(self)
            self.view.ordered.connect(self.ordered)
            self.stack.addWidget(self.view)
        self.tutorial, self._style, self._widgets = tutorial, style, widgets
        self._state = state
        self.title_label.setText(f"<b>Tutorial</b> · {tutorial.number}")
        self.title_label.setToolTip(tutorial.title)
        self.web_button.show()
        self.say("")
        self._render()
        self.stack.setCurrentWidget(self.view)

    def _render(self):
        page = book.compose(self.tutorial, self._style, self._widgets, self._state,
                            self.view.rich)
        if self.view.rich:
            self.view.set_state(self._state)
        self.view.show_page(page, self.tutorial.url)

    def set_state(self, state):
        """El texto y el aspecto de los controles de la ficha: {id: (texto, clase)}."""
        if self.tutorial is None or state == self._state:
            return
        self._state = state
        if self.view.rich:
            self.view.set_state(state)
        else:
            self._render()

    def go_to(self, name):
        if self.tutorial is not None:
            self.view.go_to(name)

    def say(self, text):
        """Un aviso corto sobre lo último que se ha hecho desde la ficha."""
        self.notice.setText(text)
        self.notice.setVisible(bool(text))

    def _open_web(self):
        if self.tutorial is not None:
            QDesktopServices.openUrl(QUrl(self.tutorial.url))
