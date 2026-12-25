# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_toolbox. See the LICENSE and NOTICE files for details.

"""Widget Gualbe Datasets: explora y carga los datasets de github.com/gualbe/datasets.

Mirar y cargar son cosas distintas. Un clic en un dataset enseña una vista previa que
baja solo lo necesario; la salida no cambia hasta que se pulsa «Cargar» (o se hace doble
clic). Por eso hay dos hilos: el del propio widget carga, y `Worker` se ocupa de las
vistas previas, así que se puede seguir explorando durante una descarga larga.

A la derecha, el tutorial del dataset en el libro de datasets. Sus enlaces son órdenes para
el widget (`_on_book`): ver o cargar un archivo, localizar una columna, cambiar su rol o llevar
al lienzo el flujo de trabajo.

El catálogo, las descargas y la lectura están en _gds_engine.py (sin Qt) y las piezas
visuales, en _gds_view.py. Del libro se ocupan _gds_book.py (sin Qt), _gds_panel.py (el
panel) y _gds_canvas.py (el lienzo).
"""
import html
import os
import time
from collections import Counter
from dataclasses import dataclass
from typing import List

from AnyQt.QtCore import QObject, QSize, Qt, QTimer, QUrl, pyqtSignal
from AnyQt.QtGui import QColor, QCursor, QDesktopServices, QTextDocument
from AnyQt.QtWidgets import (
    QAbstractItemView, QButtonGroup, QComboBox, QFrame, QHBoxLayout, QHeaderView, QLabel, QLineEdit,
    QMenu, QMessageBox, QPushButton, QScrollArea, QSizePolicy, QSpinBox, QSplitter, QStackedWidget,
    QTableView, QTabWidget, QTextBrowser, QToolButton, QTreeWidget, QTreeWidgetItem,
    QVBoxLayout, QWidget,
)

from Orange.data import Table
from Orange.misc import environ
from Orange.widgets import gui
from Orange.widgets.settings import Setting
from Orange.widgets.utils.state_summary import format_summary_details
from Orange.widgets.utils.widgetpreview import WidgetPreview
from Orange.widgets.widget import Msg, Output, OWWidget

from orangecontrib.orange_gualbe_toolbox.widgets import _fileimport as reader
from orangecontrib.orange_gualbe_toolbox.widgets import _gds_book as book
from orangecontrib.orange_gualbe_toolbox.widgets import _gds_engine as engine
from orangecontrib.orange_gualbe_toolbox.widgets import _gds_view as view
from orangecontrib.orange_gualbe_toolbox.widgets._concurrent import ReleasingConcurrentMixin
from orangecontrib.orange_gualbe_toolbox.widgets._gds_canvas import Canvas
from orangecontrib.orange_gualbe_toolbox.widgets._gds_panel import BookPanel
from orangecontrib.orange_gualbe_toolbox.widgets._fileimport import (
    SKIP, ColumnChoice, ImportCancelled, ImportFailure, Options, Progress, format_int,
)
from orangecontrib.orange_gualbe_toolbox.widgets.owfileimport import (
    ROLE_LABELS, TYPE_COLORS, TYPE_LABELS, TYPE_PLURALS, TYPE_SINGULARS, ColumnsModel,
    ComboDelegate, MissingDelegate, PreviewModel, StatTile, TypeBar, _type_icon,
    apply_overrides, column_key,
)

MAX_SAVED_CONFIGS = 60
DEBOUNCE_MS = 300
SEARCH_MS = 180
CHECK_EVERY = 6 * 3600
BIG_TABLE = 300 * 1024 * 1024
SIZE_RANGES = (("Hasta 1 MB", 0, 1), ("De 1 a 10 MB", 1, 10), ("De 10 a 50 MB", 10, 50),
               ("Más de 50 MB", 50, float("inf")))
FOLDERS, CATEGORIES = range(2)
CARDS_SHARE = 0.45
MAIN_SHARE = 0.62
BIG_DOWNLOAD = 20 * engine.MB
PICTURE_COLUMNS = (engine.IMAGE_NAME, engine.IMAGE, engine.SIZE, engine.WIDTH, engine.HEIGHT)


def default_cache_folder():
    """Fuera de la carpeta de la versión: las descargas sobreviven a actualizar Orange."""
    return os.path.join(environ.data_dir(versioned=False), "gualbe_datasets")


# ------------------------------------------------------------------- tareas ----

def _progress(state):
    return Progress(report=state.set_progress_value,
                    is_cancelled=state.is_interruption_requested, status=state.set_status)


@dataclass
class Loaded:
    """Una carga terminada: lo que se envía y con qué se hizo."""
    content: engine.Content
    table: Table
    notes: List[str]
    overrides: dict


def task_refresh(server, cache, state):
    return engine.refresh_catalog(server, cache, _progress(state))


def task_preview(request, server, cache, state):
    """Enseña cada parte en cuanto la tiene: los datos, los documentos y las imágenes."""
    progress = _progress(state)
    content = engine.read_dataset(request, server, cache, progress, preview=True)
    state.set_partial_result(("content", content))
    _show_extras(request, content, server, cache, progress, state)


def task_extras(request, content, server, cache, state):
    _show_extras(request, content, server, cache, _progress(state), state)


def _show_extras(request, content, server, cache, progress, state):
    documents = engine.read_documents(request.catalog, request.dataset, server, progress)
    state.set_partial_result(("documents", documents))
    if content.pictures:
        _show_pictures(request, content.pictures, None, server, cache, progress, state)


def task_pictures(request, pictures, category, server, cache, state):
    _show_pictures(request, pictures, category, server, cache, _progress(state), state)


def _show_pictures(request, pictures, category, server, cache, progress, state):
    sample = engine.sample_pictures(pictures, category)
    state.set_partial_result(("expect", sample))
    try:
        for picture, data in engine.read_pictures(request, sample, server, cache, progress):
            state.set_partial_result(("picture", (picture.path, view.decode_thumbnail(data))))
    except (ImportFailure, engine.NoPartialRead):
        state.set_partial_result(("no pictures", None))  # la tabla ya se ha enseñado


def task_load(request, server, cache, overrides, state):
    progress = _progress(state)
    content = engine.read_dataset(request, server, cache, engine.stage(progress, 0, 90))
    progress.say("Creando la tabla…")
    choices = apply_overrides(content.loaded.columns, overrides)
    table, notes = engine.to_table(content, choices, progress)
    return Loaded(content, table, notes, overrides)


def task_convert(content, choices, overrides, state):
    progress = _progress(state)
    progress.say("Creando la tabla…")
    table, notes = engine.to_table(content, choices, progress)
    return Loaded(content, table, notes, overrides)


def task_tutorial(slug, server, cache, state):
    for page in book.fetch_tutorial(slug, server, cache, _progress(state)):
        state.set_partial_result((slug, *page))


class Worker(ReleasingConcurrentMixin, QObject):
    """Un segundo hilo de trabajo, sin barra de progreso ni efecto en el lienzo."""
    done = pyqtSignal(object)
    partial = pyqtSignal(object)
    failed = pyqtSignal(object)
    said = pyqtSignal(str)

    def __init__(self, parent):
        QObject.__init__(self, parent)
        ReleasingConcurrentMixin.__init__(self)

    def on_done(self, result):
        self.done.emit(result)

    def on_partial_result(self, result):
        self.partial.emit(result)

    def on_exception(self, ex):
        self.failed.emit(ex)

    def setStatusMessage(self, text):
        if text:
            self.said.emit(text)

    def progressBarInit(self):
        pass

    def progressBarSet(self, value):
        pass

    def progressBarFinished(self):
        pass

    def setInvalidated(self, state):
        pass


# ------------------------------------------------------------------ modelos ----

class DescribedColumnsModel(ColumnsModel):
    """La tabla de columnas de File Import Pro con lo que significa cada una."""
    HEADERS = ColumnsModel.HEADERS + ("Significado",)
    MEANING = len(HEADERS) - 1

    def __init__(self, parent=None):
        super().__init__(parent)
        self.meanings = {}

    def data(self, index, role=Qt.DisplayRole):
        if index.isValid() and index.column() == self.MEANING:
            if role in (Qt.DisplayRole, Qt.ToolTipRole):
                return self.meanings.get(self.columns[index.row()].source.strip(), "")
            if role != Qt.ForegroundRole:
                return None
        return super().data(index, role)


class LazyCells:
    """Los textos de la vista previa, calculados al enseñar cada columna.

    Hay tablas con más de 30.000 columnas: prepararlas todas tardaría mucho.
    """

    def __init__(self, loaded, choices):
        self.loaded = loaded
        self.choices = choices
        self.columns = {}

    def __len__(self):
        return len(self.choices)

    def __getitem__(self, index):
        if index not in self.columns:
            self.columns[index] = reader.preview_column(
                self.loaded, self.loaded.columns[index], self.choices[index])
        return self.columns[index]

    def __setitem__(self, index, values):
        self.columns[index] = values


class OWGualbeDatasets(OWWidget, ReleasingConcurrentMixin):
    name = "Gualbe Datasets"
    description = ("Explora los datasets del repositorio gualbe/datasets de GitHub, míralos "
                   "por dentro y cárgalos: tablas en muchos formatos, imágenes y ZIP.")
    icon = "icons/owgualbedatasets.svg"
    priority = 25
    keywords = ["gualbe datasets", "datasets", "data sets", "github", "repository", "images",
                "zip", "repositorio", "conjuntos de datos", "imágenes", "descargar", "cargar"]

    class Outputs:
        data = Output("Data", Table)

    class Error(OWWidget.Error):
        failed = Msg("{}")
        unexpected = Msg("Error inesperado al cargar: {}")

    class Warning(OWWidget.Warning):
        notes = Msg("{}")

    class Information(OWWidget.Information):
        catalog = Msg("{}")
        details = Msg("{}")

    # Ojo: ningún Setting puede llamarse como un método de QWidget/OWWidget.
    loaded_source = Setting(None, schema_only=True)
    source_configs = Setting({}, schema_only=True)
    shown_key = Setting("", schema_only=True)
    place = Setting(["folder", ""])
    tree_mode = Setting(FOLDERS)
    cards_share = Setting(CARDS_SHARE)  # parte del alto para las tarjetas
    main_share = Setting(MAIN_SHARE)    # parte del ancho que no es del tutorial
    show_book = Setting(True)
    only_book = Setting(False)
    steps_done = Setting({}, schema_only=True)

    want_main_area = True
    server = engine.GITHUB
    cache_folder = None     # las pruebas usan una suya

    def __init__(self):
        super().__init__()
        ReleasingConcurrentMixin.__init__(self)
        self.cache = engine.Cache(self.cache_folder or default_cache_folder())
        self.catalog = engine.build_catalog([])
        self.explored = self.catalog  # el catálogo entero o solo lo que tiene tutorial
        self.request = None           # lo que se está viendo
        self.content = None
        self._documents = []
        self._output_request = None   # lo que ha salido o se está cargando
        self._output = None
        self._converting = False
        self._waiting_catalog = False  # lo guardado no está en la lista: falta actualizarla
        self._status = ""

        self.preview_worker = Worker(self)
        self.preview_worker.partial.connect(self._on_preview_part)
        self.preview_worker.failed.connect(self._on_preview_failed)
        self.preview_worker.said.connect(self._say)
        self.catalog_worker = Worker(self)
        self.catalog_worker.done.connect(self._on_catalog_done)
        self.catalog_worker.failed.connect(self._on_catalog_failed)
        self.book_worker = Worker(self)
        self.book_worker.partial.connect(self._on_tutorial)
        self.book_worker.failed.connect(self._on_tutorial_failed)
        self._preview_timer = QTimer(self, singleShot=True, interval=DEBOUNCE_MS)
        self._preview_timer.timeout.connect(self._start_preview)
        self._search_timer = QTimer(self, singleShot=True, interval=SEARCH_MS)
        self._search_timer.timeout.connect(self._show_place)
        # Orange prohíbe arrancar una tarea desde on_done.
        self._convert_timer = QTimer(self, singleShot=True, interval=0)
        self._convert_timer.timeout.connect(self._convert)

        self._build_control_area()
        self._build_main_area()
        self._set_catalog(engine.stored_catalog(self.cache))
        self._show_loaded_state()
        self.info.set_output_summary(self.info.NoOutput)
        self._restore_timer = QTimer(self, singleShot=True, interval=0)
        self._restore_timer.timeout.connect(self._restore)
        self._restore_timer.start()

    # ------------------------------------------------------ construcción ----

    def sizeHint(self):
        room = self.screen().availableSize() if self.screen() is not None else QSize(1500, 800)
        return QSize(1500 if self.show_book else 1240, 800).boundedTo(room * 0.95)

    def _build_control_area(self):
        box = gui.vBox(self.controlArea, "Repositorio")
        self.repository_label = QLabel(wordWrap=True, openExternalLinks=True)
        self.repository_label.setTextFormat(Qt.RichText)
        box.layout().addWidget(self.repository_label)
        row = QHBoxLayout()
        self.refresh_button = QPushButton("Actualizar", self, autoDefault=False)
        self.refresh_button.setToolTip("Pide a GitHub la lista actual de archivos.")
        self.refresh_button.clicked.connect(self.refresh_catalog)
        self.cache_button = QPushButton("Descargas", self, autoDefault=False)
        menu = QMenu(self.cache_button)
        self.cache_info = menu.addAction("")
        self.cache_info.setEnabled(False)
        menu.addAction("Abrir la carpeta", self._open_cache)
        menu.addAction("Borrar lo descargado…", self._ask_clear_cache)
        menu.aboutToShow.connect(lambda: self.cache_info.setText(
            f"Ocupan {engine.size_text(self.cache.size())}"))
        self.cache_button.setMenu(menu)
        row.addWidget(self.refresh_button, 1)
        row.addWidget(self.cache_button)
        box.layout().addLayout(row)

        box = gui.vBox(self.controlArea, "Explorar por")
        box.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Expanding)
        row = QHBoxLayout()
        row.setSpacing(0)
        self.mode_group = QButtonGroup(self)
        for number, text in ((FOLDERS, "Carpetas"), (CATEGORIES, "Categorías")):
            button = QPushButton(text, self, checkable=True, autoDefault=False)
            self.mode_group.addButton(button, number)
            row.addWidget(button)
        self.mode_group.button(self.tree_mode if self.tree_mode in (0, 1) else 0).setChecked(True)
        self.mode_group.idClicked.connect(self._on_tree_mode)
        box.layout().addLayout(row)
        self.only_button = QPushButton("Solo con tutorial", self, checkable=True,
                                       autoDefault=False)
        self.only_button.setIcon(view.book_icon())
        self.only_button.setChecked(bool(self.only_book))
        self.only_button.toggled.connect(self._on_only_book)
        box.layout().addWidget(self.only_button)
        self.tree = QTreeWidget(self)
        self.tree.setHeaderHidden(True)
        self.tree.setMinimumWidth(290)
        self.tree.setColumnCount(2)
        self.tree.setIndentation(14)
        header = self.tree.header()
        header.setStretchLastSection(False)
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.tree.setTextElideMode(Qt.ElideRight)
        self.tree.itemClicked.connect(self._on_tree_clicked)
        self.tree.itemActivated.connect(self._on_tree_clicked)
        box.layout().addWidget(self.tree)

    def _build_main_area(self):
        self.splitter = view.SharedSplitter(CARDS_SHARE, self)
        self.book_splitter = view.SharedSplitter(MAIN_SHARE, self, Qt.Horizontal)
        self.mainArea.layout().addWidget(self.book_splitter)
        self.book_splitter.addWidget(self.splitter)
        self.book_panel = BookPanel(self)
        self.book_panel.ordered.connect(self._on_book)
        self.book_panel.closed.connect(lambda: self.book_button.setChecked(False))
        self.book_panel.hint_clicked.connect(self._on_book_hint)
        self.book_splitter.addWidget(self.book_panel)
        if isinstance(self.main_share, float) and 0 < self.main_share < 1:
            self.book_splitter.set_share(self.main_share)
        self.book_splitter.share_changed.connect(self._on_main_share)

        explorer = QWidget(self)
        layout = QVBoxLayout(explorer)
        layout.setContentsMargins(0, 0, 0, 0)
        row = QHBoxLayout()
        self.search_edit = QLineEdit(self)
        self.search_edit.setPlaceholderText("Buscar aquí por nombre, tarea, etiqueta o formato…")
        self.search_edit.setClearButtonEnabled(True)
        self.search_edit.textChanged.connect(lambda _: self._search_timer.start())
        self.count_label = QLabel("")
        self.count_label.setStyleSheet("color: #808080;")
        self.documents_button = QPushButton("Documentos", self, autoDefault=False)
        self.documents_button.setMenu(QMenu(self.documents_button))
        self.path_label = QLabel()
        self.path_label.setTextFormat(Qt.RichText)
        self.path_label.linkActivated.connect(self._on_path_link)
        self.path_label.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        row.addWidget(self.path_label, 3)
        row.addWidget(self.count_label)
        row.addWidget(self.documents_button)
        self.book_button = QPushButton("Tutorial", self, checkable=True, autoDefault=False)
        self.book_button.setToolTip("Muestra u oculta el tutorial del dataset, a la derecha.")
        self.book_button.setChecked(bool(self.show_book))
        self.book_button.toggled.connect(self._on_show_book)
        row.addWidget(self.search_edit, 2)
        row.addWidget(self.book_button)
        layout.addLayout(row)
        self.cards = view.CardsView(self)
        self.cards.opened.connect(self._on_card)
        self.cards.load_requested.connect(self._on_card_load)
        layout.addWidget(self.cards)
        self.splitter.addWidget(explorer)

        self.pages = QStackedWidget(self)
        self.pages.addWidget(view.Hint("Elige un dataset para ver qué contiene. Hasta que "
                                       "no lo cargues, la salida no cambia.", self))
        self.pages.addWidget(self._build_details())
        self.splitter.addWidget(self.pages)
        if isinstance(self.cards_share, float) and 0 < self.cards_share < 1:
            self.splitter.set_share(self.cards_share)
        self.splitter.share_changed.connect(self._on_share)
        self.book_panel.setVisible(bool(self.show_book))
        self._show_tutorial()

    def _on_share(self, share):
        self.cards_share = share

    def _on_main_share(self, share):
        self.main_share = share

    def _build_details(self):
        page = QWidget(self)
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 4, 0, 0)

        header = QHBoxLayout()
        titles = QVBoxLayout()
        titles.setSpacing(0)
        self.title_label = QLabel()
        font = self.title_label.font()
        font.setPointSizeF(font.pointSizeF() * 1.35)
        font.setBold(True)
        self.title_label.setFont(font)
        self.title_label.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.source_label = QLabel(openExternalLinks=True)
        self.source_label.setTextFormat(Qt.RichText)
        self.source_label.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        titles.addWidget(self.title_label)
        titles.addWidget(self.source_label)
        header.addLayout(titles, 1)
        self.load_button = QPushButton("Cargar", self, autoDefault=False)
        self.load_button.setMinimumWidth(130)
        self.load_button.setMinimumHeight(32)
        self.load_button.clicked.connect(self._on_load_button)
        header.addWidget(self.load_button)
        layout.addLayout(header)

        def combo(tip, slot):
            widget = QComboBox(self)
            widget.setToolTip(tip)
            widget.setSizeAdjustPolicy(QComboBox.AdjustToContents)
            widget.setMaximumWidth(320)
            widget.activated.connect(slot)
            return widget

        choices = QHBoxLayout()
        self.format_combo = combo("El mismo dataset puede estar en varios formatos.",
                                  self._on_format)
        self.member_combo = combo("Qué parte del ZIP quieres cargar.", self._on_member)
        self.sheet_combo = combo("Qué hoja del libro quieres cargar.", self._on_sheet)
        self.label_combo = combo("De dónde sale la clase de cada imagen.", self._on_label)
        self.class_spin = QSpinBox(self, minimum=0, maximum=1000000, specialValueText="Todas")
        self.class_spin.setToolTip("Cuántas imágenes se cargan de cada categoría, repartidas "
                                   "por toda la lista. Sirve para probar con pocas.")
        self.class_spin.setKeyboardTracking(False)
        self.class_spin.valueChanged.connect(self._on_per_class)
        self.choice_rows = {}
        for key, text, widget in (
                ("format", "Formato:", self.format_combo), ("member", "Contenido:", self.member_combo),
                ("sheet", "Hoja:", self.sheet_combo), ("label", "Etiquetas:", self.label_combo),
                ("class", "Imágenes por categoría:", self.class_spin)):
            pair = QWidget(self)
            pair_layout = QHBoxLayout(pair)
            pair_layout.setContentsMargins(0, 0, 8, 0)
            pair_layout.addWidget(QLabel(text))
            pair_layout.addWidget(widget)
            choices.addWidget(pair)
            pair.hide()  # si no, cuenta para el ancho mínimo antes de elegir nada
            self.choice_rows[key] = pair
        self.status_label = view.ShortLabel()
        self.status_label.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.status_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        choices.addWidget(self.status_label, 1)
        layout.addLayout(choices)

        strip = QHBoxLayout()
        strip.setContentsMargins(2, 0, 0, 0)
        self.rows_tile = StatTile("filas")
        self.columns_tile = StatTile("columnas")
        self.missing_tile = StatTile("perdidos")
        for tile in (self.rows_tile, self.columns_tile, self.missing_tile):
            strip.addWidget(tile)
        self.types_label = QLabel()
        self.types_label.setTextFormat(Qt.RichText)
        strip.addWidget(self.types_label, 1)
        layout.addLayout(strip)
        self.type_bar = TypeBar(self)
        layout.addWidget(self.type_bar)

        self.tabs = QTabWidget(self)
        # Menos de lo que piden: deja sitio a las tarjetas y al tutorial.
        self.tabs.setMinimumSize(380, 90)
        layout.addWidget(self.tabs, 1)
        self.gallery_page = QSplitter(Qt.Horizontal, self)
        self.categories = view.CategoryList(self)
        self.categories.category_chosen.connect(self._on_category)
        self.gallery = view.Gallery(self)
        self.gallery_page.addWidget(self.categories)
        self.gallery_page.addWidget(self.gallery)
        self.gallery_page.setSizes([210, 700])
        self.gallery_page.setStretchFactor(1, 1)
        self.tabs.addTab(self.gallery_page, "Imágenes")

        self.preview_model = PreviewModel(self)
        self.preview_view = QTableView(self)
        self.preview_view.setModel(self.preview_model)
        self.preview_view.setWordWrap(False)
        self.preview_view.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.preview_view.verticalHeader().setDefaultSectionSize(22)
        self.preview_view.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
        self.tabs.addTab(self.preview_view, "Vista previa")
        self.tabs.addTab(self._build_columns(), "Columnas")
        self.options_panel = view.OptionsPanel(self)
        self.options_panel.edited.connect(self._on_options)
        self.info_browser = QTextBrowser(self)
        self.info_browser.setOpenExternalLinks(True)
        self.tabs.addTab(self.info_browser, "Información")
        # Con barra de desplazamiento: si no, su alto sería el mínimo de todo el panel.
        self.options_page = QScrollArea(self, widgetResizable=True)
        self.options_page.setFrameShape(QFrame.NoFrame)
        self.options_page.setWidget(self.options_panel)
        self.tabs.addTab(self.options_page, "Opciones de lectura")
        self.tabs.setTabVisible(0, False)
        return page

    def _build_columns(self):
        page = QWidget(self)
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 4, 0, 0)
        row = QHBoxLayout()
        row.addWidget(QLabel("Seleccionadas:"))
        self.bulk_type = QComboBox(self)
        self.bulk_type.addItem("Tipo…", None)
        for kind, label in TYPE_LABELS.items():
            self.bulk_type.addItem(_type_icon(kind), label, kind)
        self.bulk_type.activated.connect(lambda i: self._on_bulk(self.bulk_type, "type", i))
        self.bulk_role = QComboBox(self)
        self.bulk_role.addItem("Rol…", None)
        for role, label in ROLE_LABELS.items():
            self.bulk_role.addItem(label, role)
        self.bulk_role.activated.connect(lambda i: self._on_bulk(self.bulk_role, "role", i))
        restore = QToolButton(self, text="Restaurar lo propuesto")
        restore.clicked.connect(self.reset_columns)
        row.addWidget(self.bulk_type)
        row.addWidget(self.bulk_role)
        row.addWidget(restore)
        row.addStretch(1)
        layout.addLayout(row)
        self.columns_model = DescribedColumnsModel(self)
        self.columns_model.edited.connect(self._on_columns_edited)
        table = self.columns_view = QTableView(self)
        table.setModel(self.columns_model)
        table.setSelectionBehavior(QAbstractItemView.SelectRows)
        table.setSelectionMode(QAbstractItemView.ExtendedSelection)
        table.setEditTriggers(QAbstractItemView.CurrentChanged | QAbstractItemView.SelectedClicked)
        table.verticalHeader().setVisible(False)
        table.setWordWrap(False)
        table.verticalHeader().setDefaultSectionSize(24)
        table.setItemDelegateForColumn(ColumnsModel.TYPE,
                                       ComboDelegate(TYPE_LABELS, _type_icon, table))
        table.setItemDelegateForColumn(ColumnsModel.ROLE, ComboDelegate(ROLE_LABELS, None, table))
        table.setItemDelegateForColumn(ColumnsModel.MISSING, MissingDelegate(table))
        table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(table)
        return page

    # -------------------------------------------------------------- catálogo ----

    def _set_catalog(self, catalog):
        self.catalog = catalog
        count, size = len(catalog.datasets), engine.size_text(catalog.size)
        origin = {"saved": "", "online": "",
                  "embedded": "Lista incluida en el add-on. "}.get(catalog.origin, "")
        date = ""
        if catalog.date:
            year, month, day = catalog.date.split("-")
            date = f"Última actualización: {day}/{month}/{year}."
        self.repository_label.setText(
            f'<a href="{self.server.page_url()}">{engine.REPOSITORY}</a> · '
            f'{view.plural(count, "dataset", "datasets")} · {size}<br>'
            f'<span style="color:#808080">{origin}{date}</span>')
        count = len(catalog.tutorials)
        self.only_button.setEnabled(count > 0 or self.only_button.isChecked())
        self.only_button.setToolTip("Muestra solo los datasets que tienen tutorial en el libro: "
                                    f"{format_int(count)}.")
        self._filter_catalog()
        if self.request is not None:
            self._show_tutorial()

    def _filter_catalog(self):
        """Lo que se explora: todo el repositorio o solo lo que tiene tutorial."""
        self.explored = self.catalog.only(self.catalog.tutorials) if self.only_book \
            else self.catalog
        self.only_button.setText(("✓ " if self.only_book else "") + "Solo con tutorial "
                                 f"({format_int(len(self.catalog.tutorials))})")
        kind, value = self.place
        if kind == "folder" and value not in self.explored.folders:
            self.place = ["folder", ""]
        elif self.only_book and kind != "folder" and not self._filtered(kind, value):
            self.place = ["folder", ""]
        if self.only_book and self.place == ["folder", ""]:
            # Casi todo cuelga de una carpeta: se entra ya en ella.
            folder = self.explored.root
            while len(folder.children) == 1 and not folder.datasets:
                folder = folder.children[0]
            if not folder.inline:
                self.place = ["folder", folder.path]
        self._fill_tree()
        self._show_place()

    def _on_only_book(self, checked):
        self.only_book = checked
        self._filter_catalog()

    def refresh_catalog(self):
        self.refresh_button.setEnabled(False)
        self.refresh_button.setText("Actualizando…")
        self.catalog_worker.start(task_refresh, self.server, self.cache)

    def _refresh_finished(self):
        self.refresh_button.setEnabled(True)
        self.refresh_button.setText("Actualizar")

    def _on_catalog_done(self, catalog):
        self._refresh_finished()
        self.Information.catalog.clear()
        if catalog is not None:
            self._set_catalog(catalog)
        if self._waiting_catalog:
            self._restore_timer.start()
            return
        if catalog is None:
            return
        if self.request is not None:
            fresh = catalog.datasets.get(self.request.dataset.key)
            if fresh is not None and self.content is None:
                self.show_dataset(fresh)

    def _on_catalog_failed(self, error):
        self._refresh_finished()
        if isinstance(error, ImportCancelled):
            return
        text = str(error) if isinstance(error, ImportFailure) else f"{type(error).__name__}: {error}"
        self.Information.catalog(f"No se ha podido actualizar la lista de datasets. {text}")
        if self._waiting_catalog:
            self._restore_timer.start()

    # ------------------------------------------------------------- exploración ----

    def _on_tree_mode(self, mode):
        self.tree_mode = mode
        self._fill_tree()

    def _fill_tree(self):
        self.tree.clear()
        if self.tree_mode == CATEGORIES:
            self._fill_categories()
        else:
            self._fill_folders()
        self._mark_tree()

    def _tree_item(self, parent, text, count, place, kind=None):
        item = QTreeWidgetItem(parent, [text, format_int(count)])
        item.setTextAlignment(1, int(Qt.AlignRight | Qt.AlignVCenter))
        item.setForeground(1, QColor("#808080"))
        item.setData(0, Qt.UserRole, place)
        item.setToolTip(0, f"{text}: {view.plural(count, 'dataset', 'datasets')}")
        if kind is not None:
            item.setIcon(0, view.kind_icon(kind))
        return item

    def _fill_folders(self):
        def add(parent, folder):
            for child in folder.shown_folders():
                add(self._tree_item(parent, child.name, len(child.all_datasets()),
                                    ["folder", child.path], view.FOLDER), child)
        top = self._tree_item(self.tree, "Todo el repositorio", len(self.explored.datasets),
                              ["folder", ""], view.FOLDER)
        add(top, self.explored.root)
        top.setExpanded(True)

    def _fill_categories(self):
        datasets = list(self.explored.datasets.values())
        groups = [
            ("Contenido", "kind", [(view.KIND_LABELS[kind], kind) for kind in engine.KINDS]),
            ("Tarea", "task", None), ("Características", "tag", None),
            ("Formato", "format", None),
            ("Tamaño", "size", [(item[0], item[0]) for item in SIZE_RANGES])]
        for title, kind, values in groups:
            if values is None:
                counts = Counter(value for dataset in datasets
                                 for value in self._category_values(kind, dataset))
                values = [(value, value) for value, _ in
                          sorted(counts.items(), key=lambda pair: (-pair[1], pair[0]))]
            top = QTreeWidgetItem(self.tree, [title])
            font = top.font(0)
            font.setBold(True)
            top.setFont(0, font)
            top.setFlags(Qt.ItemIsEnabled)
            for text, value in values:
                count = len(self._filtered(kind, value))
                if count:
                    self._tree_item(top, text, count, [kind, value],
                                    value if kind == "kind" else None)
            top.setExpanded(True)

    @staticmethod
    def _category_values(kind, dataset):
        if kind == "kind":
            return [dataset.kind]
        if kind == "task":
            return dataset.tasks
        if kind == "tag":
            return dataset.tags
        if kind == "format":
            return {item.label for item in dataset.files}
        megabytes = dataset.size / engine.MB
        return [name for name, low, high in SIZE_RANGES if low <= megabytes < high]

    def _filtered(self, kind, value):
        return [dataset for dataset in self.explored.datasets.values()
                if value in self._category_values(kind, dataset)]

    def _mark_tree(self):
        def find(item):
            if item.data(0, Qt.UserRole) == self.place:
                return item
            for number in range(item.childCount()):
                found = find(item.child(number))
                if found is not None:
                    return found
            return None
        found = find(self.tree.invisibleRootItem())
        if found is not None:
            self.tree.setCurrentItem(found)
            self.tree.scrollToItem(found)
        else:
            self.tree.setCurrentItem(None)

    def _on_tree_clicked(self, item, _column=0):
        place = item.data(0, Qt.UserRole)
        if place is not None:
            self.go_to(place)

    def go_to(self, place):
        """Va a una carpeta (["folder", ruta]) o a una categoría (["task", "Regresión"])."""
        self.place = list(place)
        blocked = self.search_edit.blockSignals(True)
        self.search_edit.clear()
        self.search_edit.blockSignals(blocked)
        self._show_place()
        self._mark_tree()

    def _on_path_link(self, link):
        self.go_to(["folder", QUrl.fromPercentEncoding(link.encode())[1:]])

    def _show_place(self):
        self._search_timer.stop()
        kind, value = self.place
        words = engine._plain(self.search_edit.text()).split()  # pylint: disable=protected-access
        folder = self.explored.folders.get(value, self.explored.root) if kind == "folder" else None
        if folder is None:
            items = sorted(self._filtered(kind, value), key=lambda item: item.title.lower())
        elif words:
            items = folder.all_datasets()
        else:
            items = folder.shown_folders() + folder.shown_datasets()
        if words:
            items = [item for item in items if item.matches(words)]
        self.cards.model().set_items(items, self.explored.tutorials)
        self.cards.scrollToTop()
        datasets = sum(isinstance(item, engine.Dataset) for item in items)
        folders = len(items) - datasets
        counts = [view.plural(folders, "carpeta", "carpetas")] if folders else []
        if datasets or words:
            counts.append(view.plural(datasets, "dataset", "datasets"))
        self.count_label.setText(" · ".join(counts))
        self._show_path(kind, value)
        self._show_folder_documents(folder)
        self._mark_cards()
        if self.request is not None:
            self.cards.show_key(self.request.dataset.key)

    def _show_path(self, kind, value):
        if kind != "folder":
            title = {"kind": "Contenido", "task": "Tarea", "tag": "Características",
                     "format": "Formato", "size": "Tamaño"}.get(kind, "")
            text = view.KIND_LABELS.get(value, value)
            self.path_label.setText(f"{title}: <b>{html.escape(str(text))}</b>")
            return
        parts = value.split("/") if value else []
        links = []
        for number in range(len(parts) + 1):
            text = html.escape(parts[number - 1]) if number else "datasets"
            if number == len(parts):
                links.append(f"<b>{text}</b>")
            else:
                target = QUrl.toPercentEncoding("/" + "/".join(parts[:number])).data().decode()
                links.append(f'<a href="{target}">{text}</a>')
        self.path_label.setText(" › ".join(links))

    def _show_folder_documents(self, folder):
        menu = self.documents_button.menu()
        menu.clear()
        for blob in folder.documents if folder is not None else ():
            action = menu.addAction(blob.name)
            action.triggered.connect(
                lambda _=False, path=blob.path: QDesktopServices.openUrl(
                    QUrl(self.server.page_url(path))))
        self.documents_button.setVisible(bool(menu.actions()))

    def _mark_cards(self):
        key = self._output_request.dataset.key if self._output is not None else None
        self.cards.model().set_marks(key, frozenset(self.cache.available()))

    def _on_card(self, item):
        if isinstance(item, engine.Folder):
            self.go_to(["folder", item.path])
        elif self.request is None or item.key != self.request.dataset.key or self.content is None:
            self.show_dataset(item)

    def _on_card_load(self, item):
        if self.request is None or item.key != self.request.dataset.key:
            self.show_dataset(item)
        self.load_shown()

    # --------------------------------------------------- configuración guardada ----

    def _config(self, key):
        value = self.source_configs.get(key)
        return value if isinstance(value, dict) else {}

    def _save_config(self, key, **changes):
        config = {**self._config(key), **changes}
        config = {name: value for name, value in config.items() if value}
        self.source_configs.pop(key, None)
        if config:
            self.source_configs[key] = config
        while len(self.source_configs) > MAX_SAVED_CONFIGS:
            del self.source_configs[next(iter(self.source_configs))]

    @staticmethod
    def _part_key(request):
        path = request.file.blob.path if request.file is not None else request.dataset.key
        return f"{path}|{request.member}"

    def _overrides(self, request):
        value = self._config(self._part_key(request)).get("columns")
        return value if isinstance(value, dict) else {}

    def _make_request(self, dataset, path=None, member=None):
        """Lo que hay que leer, con lo que el usuario eligió la última vez."""
        config = self._config(dataset.key)
        path = path or config.get("path")
        item = next((item for item in dataset.files if item.blob.path == path), None) or \
            (dataset.files[0] if dataset.files else None)
        if member is None:
            member = (config.get("members") or {}).get(item.blob.path if item else "", "")
        request = engine.Request(dataset, item, member, catalog=self.catalog)
        config = self._config(self._part_key(request))
        request.options = Options.from_dict(config.get("options"))
        request.label = str(config.get("label", ""))
        request.per_class = int(config.get("per_class", 0))
        return request

    @staticmethod
    def _signature(request):
        """Dos peticiones con la misma firma leen lo mismo."""
        blob = request.file.blob if request.file is not None else None
        return (request.dataset.key, blob.path if blob else "", blob.sha if blob else "",
                request.member, request.label, request.per_class, tuple(sorted(request.options.to_dict().items())))

    def _is_output(self, request):
        return self._output is not None and request is not None and \
            self._signature(request) == self._signature(self._output_request)

    # ------------------------------------------------------------ vista previa ----

    def show_dataset(self, dataset, path=None, member=None):
        """Enseña un dataset sin cargarlo."""
        self.request = self._make_request(dataset, path, member)
        self.shown_key = dataset.key
        self.cards.show_key(dataset.key)
        self.pages.setCurrentIndex(1)
        self.title_label.setText(dataset.title)
        self.title_label.setToolTip(dataset.title)
        self._fill_formats()
        self.options_panel.set_options(self.request.options)
        self._documents = []
        self._start_preview()
        self._show_tutorial()

    def _fill_formats(self):
        request = self.request
        combo = self.format_combo
        combo.clear()
        for item in request.dataset.files:
            combo.addItem(f"{item.label} ({engine.size_text(item.blob.size)})", item.blob.path)
        if request.file is not None:
            combo.setCurrentIndex(max(combo.findData(request.file.blob.path), 0))
        self._show_choice("format", combo.count() > 1)
        for name in ("member", "sheet", "label", "class"):
            self._show_choice(name, False)
        path = request.file.blob.path if request.file is not None else request.dataset.key.rstrip("/")
        url = self.server.page_url(path, folder=request.file is None)
        self.source_label.setText(f'<a href="{html.escape(url)}">{html.escape(path)}</a>')
        self.source_label.setToolTip("Verlo en GitHub")
        item_format = request.file.format if request.file is not None else ""
        self.options_panel.set_text_format(item_format in engine.TEXT_FORMATS + ("zip",))

    def _show_choice(self, name, visible):
        self.choice_rows[name].setVisible(visible)

    def _start_preview(self):
        """Lee lo mínimo para enseñar lo elegido."""
        self._preview_timer.stop()
        request = self.request
        if request is None:
            return
        self._clear_preview()
        self._show_loaded_state()
        if self._is_output(request):
            # Ya está cargado: se enseña entero, sin volver a leer nada.
            self._show_content(self._output.content)
            self.preview_worker.start(task_extras, request, self._output.content, self.server,
                                      self.cache)
            return
        self._say("Leyendo…")
        self.preview_worker.start(task_preview, request, self.server, self.cache)

    def _clear_preview(self):
        self.content = None
        self.columns_model.set_columns([], [], 0)
        self.preview_model.set_cells([], [])
        self.gallery.expect([])
        self.categories.set_pictures([])
        for tile in (self.rows_tile, self.columns_tile, self.missing_tile):
            tile.value.setText("—")
        self.types_label.setText("")
        self.type_bar.set_counts({})
        self.info_browser.clear()
        self._show_status("")

    def _say(self, text):
        """Un paso de la vista previa; lo que hace la carga se ve en la barra del widget."""
        if self.content is None:
            self._show_status(text)

    def _show_status(self, text, problem=False):
        self._status = text
        self.status_label.setText(text)
        self.status_label.setToolTip(text)
        self.status_label.setStyleSheet("color: #C0392B;" if problem else "color: #808080;")

    def _on_preview_part(self, part):
        kind, value = part
        if kind == "content":
            self._show_content(value)
        elif kind == "documents":
            self._documents = value
            self._show_information()
        elif kind == "expect":
            self.gallery.expect(value)
        elif kind == "picture":
            self.gallery.put(*value)
        elif kind == "no pictures":
            for path in list(self.gallery.places):
                if self.gallery.places[path].text() != "No se puede leer":
                    self.gallery.places[path].setToolTip("No se ha podido descargar la muestra.")

    def _on_preview_failed(self, error):
        if isinstance(error, ImportCancelled):
            return
        text = str(error) if isinstance(error, ImportFailure) else \
            f"Error inesperado: {type(error).__name__}: {error}"
        if self.content is not None:
            return
        self._show_status("No se puede ver.", problem=True)
        self._show_loaded_state()
        self.load_button.setEnabled(False)
        self.info_browser.setHtml(f"<h3>No se puede enseñar este dataset</h3>"
                                  f"<p>{html.escape(text)}</p>")
        self.tabs.setTabVisible(0, False)
        self.tabs.setCurrentWidget(self.info_browser)

    def _show_content(self, content):
        first = self.content is None
        self.content = content
        request = self.request
        loaded = content.loaded
        request.member = request.member or content.member
        pictures = bool(content.pictures)
        self.tabs.setTabVisible(0, pictures)
        self.tabs.setTabVisible(self.tabs.indexOf(self.options_page), not pictures)
        if first and (pictures or self.tabs.currentWidget() in (self.gallery_page, self.info_browser)):
            self.tabs.setCurrentIndex(0 if pictures else 1)
        self.categories.set_pictures(content.pictures)
        self._fill_members(content)
        self._fill_sheets(loaded)
        self._fill_labels(content)

        self.columns_model.meanings = {name.strip(): item.get("meaning", "") for name, item in
                                       content.declaration.columns.items()
                                       # En las imágenes, estas las hace el widget, no el dataset.
                                       if not (pictures and name.strip() in PICTURE_COLUMNS)}
        choices = apply_overrides(loaded.columns, self._overrides(request))
        self.columns_model.set_columns(loaded.columns, choices, loaded.n_rows)
        self.columns_view.setColumnHidden(DescribedColumnsModel.MEANING,
                                          not any(self.columns_model.meanings.values()))
        self.preview_model.set_cells(LazyCells(loaded, choices), list(choices))
        self._fit_columns()
        self._refresh_summary()
        self._show_information()
        self._show_loaded_state()
        self._describe()
        self._sync_tutorial()

    def _fit_columns(self):
        """Anchos según el contenido, sin que una columna de textos largos se lo coma todo."""
        self.columns_view.resizeColumnsToContents()
        for column, limit in ((ColumnsModel.NAME, 260), (ColumnsModel.SAMPLE, 240)):
            if self.columns_view.columnWidth(column) > limit:
                self.columns_view.setColumnWidth(column, limit)
        for column in range(min(self.preview_model.columnCount(), 60)):
            self.preview_view.resizeColumnToContents(column)
            width = self.preview_view.columnWidth(column)
            self.preview_view.setColumnWidth(column, min(max(width + 6, 60), 260))

    def _fill_members(self, content):
        archive = content.archive
        combo = self.member_combo
        combo.clear()
        if archive is None:
            self._show_choice("member", False)
            return
        if archive.pictures:
            combo.addItem(view.plural(len(archive.pictures), "imagen", "imágenes"),
                          engine.PICTURES)
        for name, size in archive.tables:
            combo.addItem(f"{name.rsplit('/', 1)[-1]} ({engine.size_text(size)})", name)
        combo.setCurrentIndex(max(combo.findData(content.member), 0))
        self._show_choice("member", combo.count() > 1)

    def _fill_sheets(self, loaded):
        combo = self.sheet_combo
        combo.clear()
        for sheet in loaded.sheets:
            combo.addItem(sheet, sheet)
        combo.setCurrentIndex(max(combo.findData(loaded.sheet), 0))
        self._show_choice("sheet", combo.count() > 1)

    def _fill_labels(self, content):
        combo = self.label_combo
        combo.clear()
        for key, text in content.labels:
            combo.addItem(text, key)
        combo.setCurrentIndex(max(combo.findData(content.label), 0))
        self._show_choice("label", combo.count() > 1)
        blocked = self.class_spin.blockSignals(True)
        self.class_spin.setValue(self.request.per_class)
        self.class_spin.blockSignals(blocked)
        self._show_choice("class", bool(content.pictures))

    def _exact(self, content):
        """Si el número de filas es el de verdad y no el de un trozo."""
        return bool(content.pictures) or content.loaded.complete or \
            (not content.partial and content.loaded.n_rows < reader.INFERENCE_ROWS)

    def _refresh_summary(self):
        content = self.content
        if content is None:
            return
        pairs = [(meta, choice) for meta, choice in
                 zip(self.columns_model.columns, self.columns_model.choices)
                 if choice.role != SKIP]
        rows = content.loaded.n_rows
        counts = Counter(choice.type for _, choice in pairs)
        self.type_bar.set_counts(counts)
        missing = sum(meta.n_missing for meta, _ in pairs)
        share = 100 * missing / max(rows * len(pairs), 1)
        exact = self._exact(content)
        self.rows_tile.value.setText(("" if exact else "≥ ") + format_int(rows))
        self.columns_tile.value.setText(format_int(len(pairs)))
        self.missing_tile.value.setText(("" if exact else "≈ ") + f"{share:.1f} %".replace(".", ","))
        self.types_label.setText("&nbsp;&nbsp;".join(
            f'<span style="color:{TYPE_COLORS[kind]}">■</span> {format_int(counts[kind])} '
            f'{(TYPE_SINGULARS if counts[kind] == 1 else TYPE_PLURALS)[kind]}'
            for kind in reader.TYPES if counts[kind]))

    def _describe(self):
        """Una línea sobre lo que se está viendo y lo que costará cargarlo."""
        content = self.content
        if content.unpacked >= BIG_TABLE and not self._is_output(self.request) \
                and not self.request.options.max_rows:
            self._show_status(f"Ocupa {engine.size_text(content.unpacked)} sin comprimir: cargarla "
                              "entera necesita mucha memoria.", problem=True)
        elif content.pictures and content.loaded.complete:
            self._show_status("Cargadas todas las imágenes elegidas.")
        elif content.pictures:
            self._show_status("Es solo una muestra.")
        elif self._exact(content):
            self._show_status(f"Se ven las primeras {reader.PREVIEW_ROWS} filas."
                              if content.loaded.n_rows > reader.PREVIEW_ROWS else "")
        else:
            self._show_status("Leído solo el principio: las cifras son de esa parte.")

    def _on_category(self, category):
        if self.content is None or not self.content.pictures:
            return
        self.preview_worker.start(task_pictures, self.request, self.content.pictures, category,
                                  self.server, self.cache)

    # ------------------------------------------------------------ información ----

    def _show_information(self):
        if self.request is None:
            return
        dataset = self.request.dataset
        parts = [f"<h2>{html.escape(dataset.title)}</h2>"]

        def table(rows):
            cells = "".join(
                f'<tr><td style="padding-right:14px;color:#808080">{html.escape(name)}</td>'
                f"<td>{value}</td></tr>" for name, value in rows if value)
            return f"<table>{cells}</table>"

        def text(value):
            value = html.escape(value)
            return reader.re.sub(r"(https?://[^\s;,]+)", r'<a href="\1">\1</a>', value)

        card = self.content.declaration.card if self.content is not None else []
        summary = next((value for name, value in card if name == "resumen"), "")
        if summary:
            parts.append(f"<p>{text(summary)}</p>")
        entry = dataset.entry
        rows = [("Tareas", text(", ".join(dataset.tasks))),
                ("Características", text(", ".join(dataset.tags)))]
        if entry is not None:
            rows += [("Objetivo", text(", ".join(entry.targets))), ("Notas", text(entry.notes))]
        if self.content is not None and self.content.archive is not None:
            archive = self.content.archive
            inside = [view.plural(len(archive.pictures), "imagen", "imágenes")] \
                if archive.pictures else []
            inside += [f"{name} ({engine.size_text(size)})" for name, size in archive.tables]
            rows.append(("Dentro del ZIP", text(", ".join(inside))))
        rows += [(name[:1].upper() + name[1:], text(value)) for name, value in card
                 if name not in ("resumen", "dataset", "fichero", "libro de fichas")]
        if entry is not None and entry.origin and not card:
            rows.append(("Origen", text(entry.origin)))
        parts.append(table(rows))
        for blob, content in self._documents:
            link = html.escape(self.server.page_url(blob.path))
            parts.append(f'<h3><a href="{link}">{html.escape(blob.name)}</a></h3>')
            if content is None:
                continue
            if blob.name.lower().endswith(".md"):
                document = QTextDocument()
                document.setMarkdown(content)
                body = document.toHtml()
                parts.append(body[body.find(">", body.find("<body")) + 1:body.rfind("</body>")])
            else:
                parts.append(f"<pre>{html.escape(content)}</pre>")
        self.info_browser.setHtml("".join(parts))

    # ----------------------------------------------------- elecciones del usuario ----

    def _on_format(self, index):
        path = self.format_combo.itemData(index)
        if self.request is None or path == self.request.file.blob.path:
            return
        self._save_config(self.request.dataset.key, path=path)
        self.show_dataset(self.request.dataset, path)

    def _on_member(self, index):
        request = self.request
        member = self.member_combo.itemData(index)
        if request is None or member == request.member:
            return
        members = dict(self._config(request.dataset.key).get("members") or {})
        members[request.file.blob.path] = member
        self._save_config(request.dataset.key, members=members)
        self.show_dataset(request.dataset, request.file.blob.path, member)

    def _on_sheet(self, index):
        options = Options.from_dict(self.request.options.to_dict())
        options.sheet = self.sheet_combo.itemData(index) or ""
        self.options_panel.set_options(options)
        self._on_options(at_once=True)

    def _on_options(self, at_once=False):
        if self.request is None:
            return
        self.request.options = self.options_panel.options()
        self._save_request_config()
        if at_once:
            self._start_preview()
        else:
            self._preview_timer.start()

    def _on_label(self, index):
        self.request.label = self.label_combo.itemData(index) or ""
        self._save_request_config()
        self._start_preview()

    def _on_per_class(self, value):
        if self.request is None:
            return
        self.request.per_class = value
        self._save_request_config()
        self._preview_timer.start()

    def _save_request_config(self):
        request = self.request
        options = request.options.to_dict()
        self._save_config(self._part_key(request),
                          options=options if request.options != Options() else None,
                          label=request.label, per_class=request.per_class)

    def _on_bulk(self, combo, attribute, index):
        value = combo.itemData(index)
        combo.setCurrentIndex(0)
        if value:
            rows = sorted({item.row() for item in
                           self.columns_view.selectionModel().selectedRows()})
            self.columns_model.apply_to(rows, attribute, value)

    def _on_columns_edited(self, rows):
        overrides = dict(self._overrides(self.request))
        for row in rows:
            meta, choice = self.columns_model.columns[row], self.columns_model.choices[row]
            changed = {name: getattr(choice, name) for name in ("name", "type", "role")
                       if getattr(choice, name) != getattr(meta, name)}
            overrides.pop(column_key(meta), None)
            if changed:
                overrides[column_key(meta)] = changed
        self._save_config(self._part_key(self.request), columns=overrides)
        for row in rows:
            self.preview_model.choices[row] = self.columns_model.choices[row]
            self.preview_model.set_column(row, reader.preview_column(
                self.content.loaded, self.columns_model.columns[row],
                self.columns_model.choices[row]))
        self._refresh_summary()
        self._columns_changed()
        self._sync_tutorial()

    def reset_columns(self):
        if self.content is None:
            return
        self._save_config(self._part_key(self.request), columns=None)
        loaded = self.content.loaded
        choices = reader.default_choices(loaded.columns)
        self.columns_model.set_columns(loaded.columns, choices, loaded.n_rows)
        self.preview_model.set_cells(LazyCells(loaded, choices), list(choices))
        self._refresh_summary()
        self._columns_changed()
        self._sync_tutorial()

    def _columns_changed(self):
        """Lo que ya ha salido del widget se rehace; lo que solo se mira, no."""
        if self._is_output(self.request):
            self._convert_timer.start()

    # ------------------------------------------------------------------- carga ----

    def _on_load_button(self):
        if self.task is not None and not self._converting:
            self.cancel_load()
        else:
            self.load_shown()

    def load_shown(self):
        """Carga el dataset que se está viendo y lo envía."""
        if self.request is not None:
            self._load(self.request)

    def _load(self, request):
        self._convert_timer.stop()
        self.Error.clear()
        self.Warning.clear()
        self.Information.details.clear()
        # Una copia: el usuario puede seguir cambiando lo que ve mientras se carga.
        self._output_request = engine.Request(
            request.dataset, request.file, request.member, Options.from_dict(
                request.options.to_dict()), request.label, request.per_class, request.catalog)
        self._output = None
        self._converting = False
        self._remember_source()
        self.start(task_load, self._output_request, self.server, self.cache,
                   dict(self._overrides(request)))
        self._show_loaded_state()

    def _remember_source(self):
        """Lo que hace falta para volver a cargar lo mismo al abrir el workflow."""
        self.loaded_source = self._source_of(self._output_request)

    @staticmethod
    def _source_of(request):
        blob = request.file.blob if request.file is not None else None
        return {
            "key": request.dataset.key, "path": blob.path if blob else "",
            "size": blob.size if blob else 0, "sha": blob.sha if blob else "",
            "member": request.member, "label": request.label, "per_class": request.per_class,
            "options": request.options.to_dict()}

    def cancel_load(self):
        self.cancel()
        self._forget_output()
        self.Information.details("Carga cancelada.")

    def _forget_output(self):
        self._output = self._output_request = None
        self.loaded_source = None
        self._converting = False
        self._send(None)
        self._show_loaded_state()

    def _convert(self):
        """Rehace la tabla con los tipos y roles nuevos, sin volver a leer."""
        if self._output is None:
            return
        overrides = dict(self._overrides(self._output_request))
        content = self._output.content
        choices = apply_overrides(content.loaded.columns, overrides)
        self.Error.clear()
        self._converting = True
        self.start(task_convert, content, [ColumnChoice(c.name, c.type, c.role) for c in choices],
                   overrides)

    def on_done(self, result):
        self._converting = False
        self._output = result
        request = self._output_request
        blob = result.content.blob
        if request.file is not None and blob is not None and blob.sha != request.file.blob.sha:
            self.Information.details("Este archivo ha cambiado en el repositorio desde que se hizo "
                                     "la lista: se ha cargado la versión actual.")
            old = request.file
            request.file = engine.File(blob, old.format, old.label)
            if self.request is not None and self.request.file == old:
                self.request.file = request.file
        request.member = result.content.member
        self._remember_source()
        self.Warning.clear()
        notes = list(dict.fromkeys(result.content.loaded.notes + result.notes))
        if notes:
            self.Warning.notes("\n".join(notes))
        self._send(result.table)
        if self.request is not None and self._is_output(self.request) \
                and self.content is not result.content:
            pictures = self.gallery.count() > 0
            if self.content is None or not pictures and result.content.pictures:
                QTimer.singleShot(0, self._start_preview)
            else:
                self._show_content(result.content)
        if dict(self._overrides(request)) != result.overrides:
            self._convert_timer.start()  # se cambiaron columnas durante la carga
        self._mark_cards()
        self._show_loaded_state()

    def on_exception(self, ex):
        self._converting = False
        if isinstance(ex, ImportCancelled):
            return
        if isinstance(ex, ImportFailure):
            self.Error.failed(str(ex))
        else:
            self.Error.unexpected(f"{type(ex).__name__}: {ex}")
        self._output = None
        self._send(None)
        self._mark_cards()
        self._show_loaded_state()

    def on_partial_result(self, _result):
        pass

    def _send(self, table):
        if table is None:
            self.info.set_output_summary(self.info.NoOutput)
        else:
            self.info.set_output_summary(len(table), format_summary_details(table))
        self.Outputs.data.send(table)

    def _show_loaded_state(self):
        """El botón dice qué pasará al pulsarlo."""
        button = self.load_button
        button.setEnabled(True)
        if self.task is not None and not self._converting and self._output is None \
                and self._output_request is not None:
            name = self._output_request.dataset.name
            button.setText("Cancelar la carga")
            button.setToolTip(f"Se está cargando «{name}».")
        elif self._is_output(self.request):
            button.setText("✓ Cargado")
            button.setToolTip("Es lo que sale del widget. Pulsa para volver a leerlo.")
        else:
            button.setText("Cargar")
            button.setToolTip("Descarga este dataset si hace falta y lo envía a la salida.")
        self._mark_cards()
        self._sync_tutorial()

    # -------------------------------------------------------------- tutorial ----

    def showEvent(self, event):
        super().showEvent(event)
        self._show_tutorial()

    def _on_show_book(self, checked):
        self.show_book = checked
        self.book_panel.setVisible(checked)
        if checked:
            self._show_tutorial()

    def _show_tutorial(self):
        """Enseña la ficha del dataset que se ve, si el panel está abierto.

        Con la ventana cerrada no hace nada: abrir un workflow no debe pedir páginas ni
        poner en marcha un navegador por cada widget.
        """
        if not self.show_book or not self.isVisible():
            return
        panel = self.book_panel
        if self.request is None:
            self.book_worker.cancel()
            panel.show_hint("Elige un dataset. Si tiene tutorial en el libro de datasets, "
                            "aparecerá aquí.\n\nLas tarjetas con un libro lo tienen.")
            return
        slug = self.catalog.tutorials.get(self.request.dataset.key)
        if slug is None:
            self.book_worker.cancel()
            panel.show_hint("Este dataset no tiene tutorial en el libro.",
                            "" if self.only_book or not self.catalog.tutorials
                            else "Ver los que sí lo tienen")
            return
        if panel.tutorial is not None and panel.tutorial.slug == slug:
            self._sync_tutorial()
            return
        panel.show_hint("Abriendo el tutorial…")
        self.book_worker.start(task_tutorial, slug, self.server, self.cache)

    def _on_tutorial(self, part):
        slug, tutorial, style = part
        if self.request is None or self.catalog.tutorials.get(self.request.dataset.key) != slug:
            return
        canvas = Canvas.find(self)
        installed = frozenset(canvas.descriptions()) if canvas is not None else frozenset()
        self.book_panel.show_tutorial(tutorial, style, installed, self._tutorial_state(tutorial))

    def _on_tutorial_failed(self, error):
        if isinstance(error, ImportCancelled) or self.book_panel.tutorial is not None:
            return
        text = str(error) if isinstance(error, ImportFailure) else \
            f"Error inesperado: {type(error).__name__}: {error}"
        self.book_panel.show_hint(f"No se puede abrir el tutorial. {text}", "Reintentar")

    def _on_book_hint(self):
        """El botón que acompaña a la explicación cuando no hay ficha."""
        if self.request is not None and self.request.dataset.key in self.catalog.tutorials:
            self._show_tutorial()
        else:
            self.only_button.setChecked(True)

    def _tutorial_dataset(self, tutorial, number):
        """El dataset del archivo número `number` de la ficha y su ruta."""
        if not 0 <= number < len(tutorial.files):
            return None, None
        for path in tutorial.files[number].paths:
            dataset = self.catalog.dataset_of(path)
            if dataset is not None:
                return dataset, path
        return None, None

    def _tutorial_rows(self, tutorial):
        """Qué columna del widget es cada una del diccionario: {(tabla, fila): columna}."""
        if self.content is None or self.request is None:
            return {}
        columns = {}
        for row, meta in enumerate(self.columns_model.columns):
            columns.setdefault(meta.source.strip(), row)
        found = {}
        names = {name for name, _ in tutorial.tables}
        for number, (table, items) in enumerate(tutorial.tables):
            # Con varias tablas, cada diccionario es solo de la suya.
            if self.request.dataset.name in names and table != self.request.dataset.name:
                continue
            for row, item in enumerate(items):
                if item.name in columns:
                    found[number, row] = columns[item.name]
        return found

    def _tutorial_state(self, tutorial):
        """Texto y aspecto de los controles de la ficha, según lo que se ve y lo que se carga."""
        state = {}
        output = self._output_request.dataset.key if self._output is not None else None
        for number in range(len(tutorial.files)):
            dataset, _ = self._tutorial_dataset(tutorial, number)
            if dataset is None:
                state[f"ver-{number}"] = state[f"cargar-{number}"] = ("", "gb off")
                continue
            shown = self.request is not None and dataset.key == self.request.dataset.key
            state[f"ver-{number}"] = ("A la vista", "gb done") if shown else ("Ver", "gb")
            state[f"cargar-{number}"] = ("✓ Cargado", "gb done") if dataset.key == output else \
                ("Cargar", "gb")
        rows = self._tutorial_rows(tutorial)
        classes = {reader.CLASS: "rol clase", reader.META: "rol meta", SKIP: "rol omitir"}
        for number, (_, items) in enumerate(tutorial.tables):
            for row in range(len(items)):
                column = rows.get((number, row))
                if column is None:
                    state[f"rol-{number}-{row}"] = ("", "rol off")
                else:
                    role = self.columns_model.choices[column].role
                    state[f"rol-{number}-{row}"] = (f"{ROLE_LABELS[role]} ▾",
                                                    classes.get(role, "rol"))
        done = self._steps_done(tutorial.slug)
        for number in range(len(tutorial.steps)):
            state[f"paso-{number}"] = ("✓", "paso hecho") if number in done else ("", "paso")
        return state

    def _sync_tutorial(self):
        tutorial = self.book_panel.tutorial
        if tutorial is not None:
            self.book_panel.set_state(self._tutorial_state(tutorial))

    def _steps_done(self, slug):
        done = self.steps_done.get(slug) if isinstance(self.steps_done, dict) else None
        return done if isinstance(done, list) else []

    def _on_book(self, kind, argument):
        """Una orden de la ficha."""
        tutorial = self.book_panel.tutorial
        if tutorial is None:
            return
        self.book_panel.say("")
        try:
            numbers = [int(part) for part in argument.split("-")]
        except ValueError:
            numbers = []
        if kind == "ir":
            self.book_panel.go_to(argument)
        elif kind == "ficha":
            self._open_tutorial(argument)
        elif kind == "flujo":
            self._build_flow(tutorial)
        elif kind == "widget":
            self._ask_widget(argument)
        elif kind in ("ver", "cargar") and len(numbers) == 1:
            dataset, path = self._tutorial_dataset(tutorial, numbers[0])
            if dataset is not None:
                self._show_from_book(dataset, path)
                if kind == "cargar" and not self._is_output(self.request):
                    self.load_shown()
        elif kind == "paso" and len(numbers) == 1:
            done = set(self._steps_done(tutorial.slug)) ^ set(numbers)
            others = self.steps_done if isinstance(self.steps_done, dict) else {}
            self.steps_done = {**others, tutorial.slug: sorted(done)}
            self._sync_tutorial()
        elif kind in ("columna", "rol") and len(numbers) == 2:
            self._on_book_column(tutorial, kind, tuple(numbers))

    def _show_from_book(self, dataset, path=None):
        if self.request is None or dataset.key != self.request.dataset.key:
            known = self._config(dataset.key).get("path")
            self.show_dataset(dataset, None if known else path)

    def _open_tutorial(self, slug):
        """Un enlace a otra ficha lleva a su dataset."""
        for key, other in self.catalog.tutorials.items():
            if other == slug:
                self.show_dataset(self.catalog.datasets[key])
                return
        QDesktopServices.openUrl(QUrl(book.page_url(self.server, slug)))

    def _on_book_column(self, tutorial, kind, place):
        column = self._tutorial_rows(tutorial).get(place)
        if column is None:
            table = tutorial.tables[place[0]][0] if place[0] < len(tutorial.tables) else ""
            self.book_panel.say(
                "Espera a que se lean los datos." if self.content is None else
                f"Esa columna es de «{table}», que no es lo que estás viendo."
                if table != self.request.dataset.name else
                "Esa columna no está en los datos que estás viendo.")
            return
        if kind == "columna":
            self._show_column(column)
            return
        menu = QMenu(self)
        choice = self.columns_model.choices[column]
        for role, label in ROLE_LABELS.items():
            action = menu.addAction(label)
            action.setCheckable(True)
            action.setChecked(role == choice.role)
            action.setEnabled(choice.type != reader.TEXT or role in (reader.META, SKIP))
            action.triggered.connect(
                lambda _=False, value=role: self._set_role(column, value))
        menu.setAttribute(Qt.WA_DeleteOnClose)
        menu.popup(QCursor.pos())

    def _set_role(self, column, role):
        if self.content is not None and column < self.columns_model.rowCount():
            self.columns_model.apply_to([column], "role", role)

    def _show_column(self, column):
        """La señala en la tabla de datos y en la de columnas."""
        self.columns_view.selectRow(column)
        self.columns_view.scrollTo(self.columns_model.index(column, ColumnsModel.NAME))
        if self.tabs.currentWidget() is not self.columns_view.parentWidget():
            self.tabs.setCurrentWidget(self.preview_view)
        self.preview_view.selectColumn(column)
        self.preview_view.scrollTo(self.preview_model.index(0, column),
                                   QAbstractItemView.PositionAtCenter)

    # ---------------------------------------------------------------- lienzo ----

    def _find_canvas(self):
        canvas = Canvas.find(self)
        if canvas is None:
            self.book_panel.say("Solo se puede montar dentro de un workflow de Orange.")
        return canvas

    def _ask_widget(self, name):
        """Al pulsar un widget de la ficha: un menú, para no añadir nada sin querer."""
        canvas = self._find_canvas()
        if canvas is None:
            return
        menu = QMenu(self)
        if book.plain_name(name) in book.LOADERS:
            menu.addAction(f"«{name}» no hace falta: los datos salen de este widget") \
                .setEnabled(False)
        elif canvas.description(name) is None:
            menu.addAction(self._missing_text([name])).setEnabled(False)
        else:
            title = canvas.description(name).name
            menu.addAction(f"Añadir «{title}» al lienzo, conectado a estos datos",
                           lambda: self._add_widget(name))
        menu.setAttribute(Qt.WA_DeleteOnClose)
        menu.popup(QCursor.pos())

    def _missing_text(self, names):
        tutorial = self.book_panel.tutorial
        addon = tutorial.addon if tutorial is not None else ""
        some = " y ".join([", ".join(names[:-1]), names[-1]] if len(names) > 1 else names)
        text = f"No está instalado {some}" if len(names) == 1 else f"No están instalados {some}"
        if addon and addon.lower() != "ninguno":
            text += f". Esta ficha usa el add-on {addon} (menú Options → Add-ons)"
        return text

    def _add_widget(self, name):
        canvas = self._find_canvas()
        if canvas is None:
            return
        added = canvas.add_widget(name)
        self._load_for_canvas(self.request.dataset)
        self._tell_added(added, [])
        canvas.show(added.nodes)

    def _load_for_canvas(self, dataset):
        """Lo que se monta en el lienzo necesita datos: los carga si no han salido ya."""
        self._show_from_book(dataset)
        loading = self.task is not None and self._output_request is not None and \
            self._output_request.dataset.key == dataset.key
        if not loading and (self._output is None or
                            self._output_request.dataset.key != dataset.key):
            self.load_shown()

    def _flow_datasets(self, tutorial):
        """Qué dataset abre cada widget de datos del flujo; None si no es de esta ficha."""
        shown = self.request.dataset
        available = [item for item in book.files_of(tutorial, self.catalog)
                     if item.key != shown.key]
        available.insert(0, shown)  # lo que se está viendo, lo primero
        chosen = []
        for number in tutorial.flow.sources():
            images = book.plain_name(tutorial.flow.nodes[number][0]) in book.IMAGE_LOADERS
            fitting = [item for item in available if (item.kind == engine.IMAGES) == images
                       or item is shown and not images]
            chosen.append(next((item for item in fitting if item not in chosen), None))
        return chosen if any(item is not None for item in chosen) else [shown] + chosen[1:]

    def _build_flow(self, tutorial):
        """Monta en el lienzo el flujo de la ficha, conectado a este widget."""
        canvas = self._find_canvas()
        if canvas is None:
            return
        chosen = self._flow_datasets(tutorial)
        # Este widget se queda con lo que ya enseña, si el flujo lo usa.
        own = chosen.index(self.request.dataset if self.request.dataset in chosen else
                           next(item for item in chosen if item is not None))
        # Un archivo que no es de esta ficha lo tiene que elegir el usuario.
        extra = [None if number == own else {} if dataset is None else self._settings_for(dataset)
                 for number, dataset in enumerate(chosen)]
        sources = tutorial.flow.sources()
        missing = list(dict.fromkeys(
            name for number, (name, _, _) in enumerate(tutorial.flow.nodes)
            if number not in sources and canvas.description(name) is None))
        asks = []
        if missing:
            if len(missing) + len(sources) >= len(tutorial.flow.nodes):
                self.book_panel.say(self._missing_text(missing) + ".")
                return
            asks.append(self._missing_text(missing) + ". Se montará el resto del flujo.")
        local = self.cache.available()
        size = sum(item.size for item in chosen if item is not None
                   if not (item.files and item.files[0].blob.sha in local))
        if size > BIG_DOWNLOAD:
            asks.append(f"Para tener los datos hay que descargar {engine.size_text(size)}.")
        if asks and QMessageBox.question(
                self, "Montar el flujo", "\n\n".join(asks + ["¿Continuar?"])) != QMessageBox.Yes:
            return
        added = canvas.add_flow(tutorial, book.steps_markdown(tutorial), extra)
        self._load_for_canvas(chosen[own])
        self._tell_added(added, missing, None in chosen)
        canvas.show(added.nodes)

    def _settings_for(self, dataset):
        """Los ajustes de otro Gualbe Datasets que carga este dataset al crearse."""
        request = self._make_request(dataset)
        return {"loaded_source": self._source_of(request), "shown_key": dataset.key}

    def _tell_added(self, added, missing, empty=False):
        text = "Añadido al lienzo: " + view.plural(len(added.nodes), "widget", "widgets") + \
            " y " + view.plural(added.links, "enlace", "enlaces") + "."
        if missing:
            text += f" Falta{'n' if len(missing) > 1 else ''} {', '.join(missing)}."
        if added.unlinked:
            text += f" Sin conectar: {', '.join(added.unlinked)}."
        if empty:
            text += " Hay otro Gualbe Datasets vacío: elige en él el archivo que piden los pasos."
        self.book_panel.say(text + " Para quitarlo, «Deshacer» en el lienzo.")

    # ------------------------------------------------------------- workflows ----

    def _restore(self):
        """Al abrir: vuelve a cargar lo que salía y a enseñar lo que se veía."""
        source = self.loaded_source
        if not isinstance(source, dict) or not isinstance(source.get("key"), str):
            source = None
        retried, self._waiting_catalog = self._waiting_catalog, False
        keys = {self.shown_key, source["key"] if source else ""} - {""}
        if not retried and not keys <= set(self.catalog.datasets):
            # Un dataset más nuevo que la lista de este ordenador: primero se actualiza.
            self._waiting_catalog = True
            self.setInvalidated(True)  # lo que sigue en el lienzo espera a estos datos
            self.refresh_catalog()
            return
        self.setInvalidated(False)
        shown = self.catalog.datasets.get(self.shown_key)
        if source and source["key"]:
            request = self._restored_request(source)
            if request is None:
                self.Error.failed(f"El dataset «{source['key'].rstrip('/')}» ya no está en el "
                                  "repositorio. Elige otro.")
                self._send(None)
            else:
                if shown is None:
                    shown = request.dataset
                self._load(request)
                current = self.catalog.files.get(source["path"])
                if current is not None and request.file is not None \
                        and current.sha != request.file.blob.sha:
                    self.Information.details(
                        "En el repositorio hay una versión más reciente de este archivo. Se usa "
                        "la que tenías descargada; pulsa «Cargar» para actualizarla.")
        if shown is not None:
            self.show_dataset(shown)
        if retried:
            return
        saved = self.cache.read_json("catalog.json")
        checked = saved.get("checked", 0)
        if not isinstance(checked, (int, float)) or time.time() - checked > CHECK_EVERY:
            self.refresh_catalog()

    def _restored_request(self, source):
        """La misma versión del archivo si sigue descargada; si no, la del repositorio.

        Vale también para lo que no está en la lista: con la ruta basta para bajarlo.
        """
        dataset = self.catalog.datasets.get(source["key"])
        try:
            saved = engine.Blob(str(source["path"]), int(source["size"]), str(source["sha"]))
            member, label = str(source["member"]), str(source["label"])
            per_class = int(source["per_class"])
        except (KeyError, TypeError, ValueError):
            return None
        available = saved.sha in self.cache.available()
        item = None
        if dataset is not None:
            item = next((item for item in dataset.files if item.blob.path == saved.path), None)
        if item is None and saved.path:
            extension = engine.split_name(saved.name)[1]
            item = engine.File(saved, engine.TABLE_FORMATS.get(extension, "zip"),
                               extension[1:].upper())
            if dataset is None:
                dataset = engine.Dataset(source["key"], saved.folder,
                                         engine.split_name(saved.name)[0], engine.TABLE, [item])
        elif item is not None and item.blob.sha != saved.sha and available:
            item = engine.File(saved, item.format, item.label)
        if dataset is None:
            return None
        return engine.Request(dataset, item, member, Options.from_dict(source.get("options")),
                              label, per_class, self.catalog)

    # -------------------------------------------------------------- descargas ----

    def _open_cache(self):
        os.makedirs(self.cache.root, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(self.cache.root))

    def _ask_clear_cache(self):
        size = engine.size_text(self.cache.size())
        answer = QMessageBox.question(
            self, "Borrar lo descargado",
            f"Se borrarán {size} de este ordenador, también las imágenes que usan los workflows "
            "ya abiertos o guardados. Al volver a cargar un dataset se descargará otra vez.")
        if answer == QMessageBox.Yes:
            self.cache.clear()
            self._mark_cards()

    # ----------------------------------------------------------------- varios ----

    def send_report(self):
        if self._output is None:
            return
        request, table = self._output_request, self._output.table
        path = request.file.blob.path if request.file is not None else request.dataset.key
        self.report_items("Dataset", [
            ("Nombre", request.dataset.title), ("Repositorio", engine.REPOSITORY),
            ("Archivo", path), ("Filas", format_int(len(table))),
            ("Versión (sha)", request.file.blob.sha if request.file is not None else "")])
        self.report_data("Datos", table)

    def onDeleteWidget(self):
        for timer in (self._preview_timer, self._search_timer, self._convert_timer,
                      self._restore_timer):
            timer.stop()
        self.preview_worker.shutdown()
        self.catalog_worker.shutdown()
        self.book_worker.shutdown()
        self.shutdown()
        super().onDeleteWidget()


if __name__ == "__main__":  # pragma: no cover
    WidgetPreview(OWGualbeDatasets).run()
