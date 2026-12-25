# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_toolbox. See the LICENSE and NOTICE files for details.

"""Piezas visuales del widget Gualbe Datasets: tarjetas, galería y opciones de lectura."""
from collections import Counter

from AnyQt.QtCore import (
    QAbstractListModel, QByteArray, QBuffer, QElapsedTimer, QEvent, QIODevice, QModelIndex,
    QPointF, QRect, QRectF, QSize, Qt, pyqtSignal,
)
from AnyQt.QtGui import (
    QBrush, QColor, QFont, QFontMetrics, QIcon, QImage, QImageReader, QPainter, QPainterPath,
    QPalette, QPen, QPixmap, QPolygonF,
)
from AnyQt.QtWidgets import (
    QAbstractItemView, QApplication, QComboBox, QFormLayout, QFrame, QLabel, QLineEdit, QListView,
    QListWidget, QListWidgetItem, QSpinBox, QSplitter, QSplitterHandle, QStyle, QStyledItemDelegate,
    QToolButton, QWidget,
)

from orangecontrib.orange_gualbe_toolbox.widgets import _gds_engine as engine
from orangecontrib.orange_gualbe_toolbox.widgets._fileimport import (
    AUTO, HEADER_AUTO, HEADER_NONE, Options, format_int,
)
from orangecontrib.orange_gualbe_toolbox.widgets._gds_engine import ARCHIVE, IMAGES, TABLE

FOLDER = "folder"
KIND_COLORS = {TABLE: "#3F83C5", IMAGES: "#C2559A", ARCHIVE: "#CC8427", FOLDER: "#7B68EE"}
KIND_LABELS = {TABLE: "Tablas", IMAGES: "Conjuntos de imágenes", ARCHIVE: "ZIP con tablas"}
LOADED_COLOR = "#2E9E5B"
BOOK_COLOR = "#7B68EE"
CARD_HEIGHT = 74
CARD_WIDTH = 250
THUMBNAIL = 112


def draw_glyph(painter, rect, kind):
    """Un pictograma blanco sobre un cuadro del color de su tipo."""
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(Qt.NoPen)
    painter.setBrush(QColor(KIND_COLORS[kind]))
    painter.drawRoundedRect(rect, 7, 7)
    side = rect.width()
    painter.translate(rect.topLeft())
    painter.scale(side / 34, side / 34)
    white = QColor("white")
    painter.setBrush(white)
    if kind == TABLE:
        painter.drawRect(QRectF(8, 9, 18, 4))
        for row in range(3):
            for column in range(3):
                painter.setOpacity(0.95 if (row + column) % 2 else 0.65)
                painter.drawRect(QRectF(8 + column * 6.4, 14.4 + row * 4.2, 5.2, 3))
    elif kind == IMAGES:
        painter.setBrush(Qt.NoBrush)
        painter.setPen(QPen(white, 1.8))
        painter.drawRoundedRect(QRectF(7.5, 9, 19, 16), 2, 2)
        painter.setPen(Qt.NoPen)
        painter.setBrush(white)
        painter.drawEllipse(QPointF(13, 14.2), 2, 2)
        painter.drawPolygon(QPolygonF([QPointF(9, 23.6), QPointF(14.4, 17.6), QPointF(17.4, 20.6),
                                       QPointF(21, 15.6), QPointF(25.2, 23.6)]))
    elif kind == ARCHIVE:
        painter.drawRoundedRect(QRectF(8, 7.5, 18, 19), 2, 2)
        painter.setBrush(QColor(KIND_COLORS[kind]))
        for step in range(4):
            painter.drawRect(QRectF(15 + 2 * (step % 2), 8.5 + step * 2.4, 2, 2))
        painter.drawRoundedRect(QRectF(14.6, 18.6, 4.8, 4.6), 1, 1)
    else:
        path = QPainterPath()
        path.addRoundedRect(QRectF(7, 11.5, 20, 13.5), 2, 2)
        path.addRoundedRect(QRectF(7, 8.8, 9, 6), 2, 2)
        painter.drawPath(path.simplified())
    painter.restore()


def kind_icon(kind, size=16):
    pixmap = QPixmap(size * 2, size * 2)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    draw_glyph(painter, QRectF(1, 1, size * 2 - 2, size * 2 - 2), kind)
    painter.end()
    return QIcon(pixmap)


def draw_book(painter, rect, color):
    """Un libro abierto: la marca de los datasets con tutorial."""
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    painter.translate(rect.topLeft())
    painter.scale(rect.width() / 16, rect.height() / 12)
    painter.setPen(Qt.NoPen)
    painter.setBrush(QColor(color))
    for side in (1, -1):
        path = QPainterPath(QPointF(8 + side * 0.6, 2.4))
        path.cubicTo(8 + side * 2.5, 0.6, 8 + side * 5, 0.6, 8 + side * 7.6, 1.2)
        path.lineTo(8 + side * 7.6, 10)
        path.cubicTo(8 + side * 5, 9.4, 8 + side * 2.5, 9.6, 8 + side * 0.6, 11.4)
        path.closeSubpath()
        painter.drawPath(path)
    painter.restore()


def book_icon():
    pixmap = QPixmap(32, 32)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    draw_book(painter, QRectF(1, 5, 30, 22.5), BOOK_COLOR)
    painter.end()
    return QIcon(pixmap)


def _blend(first, second, share):
    return QColor(*(round(a * (1 - share) + b * share) for a, b in
                    zip((first.red(), first.green(), first.blue()),
                        (second.red(), second.green(), second.blue()))))


def plural(number, singular, many):
    return f"{format_int(number)} {singular if number == 1 else many}"


def dataset_lines(dataset):
    """Las dos líneas pequeñas de una tarjeta."""
    parts = []
    if dataset.title != dataset.name:
        parts.append(dataset.name)
    if dataset.shape:
        parts.append(dataset.shape)
    summary = dataset.summary
    if summary is not None and summary.get("images"):
        parts.append(plural(summary["images"], "imagen", "imágenes"))
        if summary.get("categories", 0) > 1:
            parts.append(plural(summary["categories"], "clase", "clases"))
    elif summary is not None:
        parts.append(plural(summary.get("tables", 0), "tabla", "tablas"))
    elif dataset.images:
        parts.append(plural(len(dataset.images), "imagen", "imágenes"))
    elif dataset.tasks and len(parts) < 2:
        parts.append(dataset.tasks[0])
    formats = " · ".join(item.label for item in dataset.files) or "Imágenes sueltas"
    return " · ".join(parts), f"{formats} — {engine.size_text(dataset.size)}"


class ShortLabel(QLabel):
    """Un texto que, si no cabe, acaba en puntos suspensivos en vez de cortarse."""

    def paintEvent(self, _):
        painter = QPainter(self)
        painter.setPen(self.palette().color(self.foregroundRole()))
        painter.drawText(self.rect(), int(self.alignment()), self.fontMetrics().elidedText(
            self.text(), Qt.ElideRight, self.width()))


class CardsModel(QAbstractListModel):
    """Carpetas y datasets del sitio que se está explorando."""
    ItemRole = Qt.UserRole + 1

    def __init__(self, parent=None):
        super().__init__(parent)
        self.items = []
        self.loaded_key = None
        self.local = frozenset()
        self.tutorials = {}

    def set_items(self, items, tutorials=None):
        self.beginResetModel()
        self.items = list(items)
        self.tutorials = tutorials or {}
        self.endResetModel()

    def set_marks(self, loaded_key, local):
        self.loaded_key, self.local = loaded_key, local
        if self.items:
            self.dataChanged.emit(self.index(0), self.index(len(self.items) - 1))

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.items)

    def row_of(self, key):
        for row, item in enumerate(self.items):
            if isinstance(item, engine.Dataset) and item.key == key:
                return row
        return -1

    def is_local(self, dataset):
        return any(item.blob.sha in self.local for item in dataset.files)

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid():
            return None
        item = self.items[index.row()]
        if role == self.ItemRole:
            return item
        if role == Qt.DisplayRole:
            return item.name if isinstance(item, engine.Folder) else item.title
        if role == Qt.ToolTipRole:
            return self._tooltip(item)
        return None

    def _tooltip(self, item):
        if isinstance(item, engine.Folder):
            return f"Abrir la carpeta «{item.path}»"
        lines = [item.key.rstrip("/")]
        if item.tasks:
            lines.append("Tareas: " + ", ".join(item.tasks))
        if item.tags:
            lines.append("Características: " + ", ".join(item.tags))
        if item.key in self.tutorials:
            lines.append("Tiene tutorial en el libro de datasets.")
        if item.key == self.loaded_key:
            lines.append("Es el que sale del widget.")
        elif self.is_local(item):
            lines.append("Ya está descargado en este ordenador.")
        lines.append("Clic: ver. Doble clic: cargar.")
        return "\n".join(lines)


class CardDelegate(QStyledItemDelegate):
    def sizeHint(self, option, index):
        view = self.parent()
        room = view.viewport().width() - 4
        columns = max(1, room // CARD_WIDTH)
        return QSize(room // columns, CARD_HEIGHT)

    def paint(self, painter, option, index):
        item = index.data(CardsModel.ItemRole)
        model = index.model()
        palette = option.palette
        base, text = palette.color(QPalette.Base), palette.color(QPalette.Text)
        is_folder = isinstance(item, engine.Folder)
        kind = FOLDER if is_folder else item.kind
        accent = QColor(KIND_COLORS[kind])
        selected = bool(option.state & QStyle.State_Selected) and not is_folder
        hover = bool(option.state & QStyle.State_MouseOver)
        loaded = not is_folder and item.key == model.loaded_key

        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)
        card = QRectF(option.rect).adjusted(4, 4, -4, -4)
        fill = _blend(base, accent, 0.16 if selected else 0.08 if hover else 0.0)
        border = accent if selected else QColor(LOADED_COLOR) if loaded else _blend(base, text, 0.18)
        painter.setPen(QPen(border, 2 if selected or loaded else 1))
        painter.setBrush(QBrush(fill))
        painter.drawRoundedRect(card, 8, 8)
        draw_glyph(painter, QRectF(card.left() + 10, card.center().y() - 17, 34, 34), kind)

        if is_folder:
            count = len(item.all_datasets())
            title = item.name
            second = plural(count, "dataset", "datasets")
            folders = len(item.shown_folders())
            if folders:
                second = f"{plural(folders, 'carpeta', 'carpetas')} · {second}"
            third = ""
        else:
            title = item.title
            second, third = dataset_lines(item)
        left = int(card.left() + 54)
        width = int(card.right() - left - 8)
        font = QFont(option.font)
        font.setBold(True)
        small = QFont(option.font)
        small.setPointSizeF(max(font.pointSizeF() * 0.86, 8))
        lines = [(title, font, text)] + [(line, small, _blend(text, base, 0.35))
                                         for line in (second, third) if line]
        heights = [QFontMetrics(face).height() for _, face, _ in lines]
        top = int(card.center().y() - sum(heights) / 2)
        badge = "✓ cargado" if loaded else "↓" if not is_folder and model.is_local(item) else ""
        for number, ((line, face, color), height) in enumerate(zip(lines, heights)):
            room = width
            if number == 0 and not is_folder and item.key in model.tutorials:
                draw_book(painter, QRectF(left + width - 14, top + height / 2 - 5.5, 14, 10.5),
                          BOOK_COLOR)
                room -= 20
            painter.setFont(face)
            if badge and number == len(lines) - 1:
                metrics = QFontMetrics(face)
                painter.setPen(QColor(LOADED_COLOR))
                painter.drawText(QRect(left, top, width, height),
                                 int(Qt.AlignRight | Qt.AlignVCenter), badge)
                room -= metrics.horizontalAdvance(badge) + 6
            painter.setPen(color)
            shown = QFontMetrics(face).elidedText(line, Qt.ElideRight, room)
            painter.drawText(QRect(left, top, room, height),
                             int(Qt.AlignLeft | Qt.AlignVCenter), shown)
            top += height
        painter.restore()


class CardsView(QListView):
    """Rejilla de tarjetas que se ajusta al ancho. Un clic abre; dos cargan."""
    opened = pyqtSignal(object)
    load_requested = pyqtSignal(object)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setViewMode(QListView.IconMode)
        self.setResizeMode(QListView.Adjust)
        self.setMovement(QListView.Static)
        self.setUniformItemSizes(True)
        self.setSelectionMode(QAbstractItemView.SingleSelection)
        self.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOn)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setMouseTracking(True)
        self.setMinimumHeight(CARD_HEIGHT + 2 * self.frameWidth() + 6)  # siempre cabe una fila
        self.setItemDelegate(CardDelegate(self))
        self.setModel(CardsModel(self))
        self._entered = QElapsedTimer()
        self.clicked.connect(self._on_click)
        self.doubleClicked.connect(self._on_double_click)

    def _just_entered(self):
        """Quien hace doble clic en una carpeta no debe abrir lo que aparece debajo."""
        return self._entered.isValid() and \
            self._entered.elapsed() < QApplication.doubleClickInterval()

    def _on_click(self, index):
        if self._just_entered():
            return
        item = index.data(CardsModel.ItemRole)
        if isinstance(item, engine.Folder):
            self._entered.start()
        self.opened.emit(item)

    def _on_double_click(self, index):
        item = index.data(CardsModel.ItemRole)
        if isinstance(item, engine.Dataset) and not self._just_entered():
            self.load_requested.emit(item)

    def keyPressEvent(self, event):
        before = self.currentIndex()
        if event.key() in (Qt.Key_Return, Qt.Key_Enter) and before.isValid():
            item = before.data(CardsModel.ItemRole)
            signal = self.load_requested if isinstance(item, engine.Dataset) else self.opened
            signal.emit(item)
            return
        super().keyPressEvent(event)
        after = self.currentIndex()
        if after.isValid() and after != before and \
                isinstance(after.data(CardsModel.ItemRole), engine.Dataset):
            self.opened.emit(after.data(CardsModel.ItemRole))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.scheduleDelayedItemsLayout()

    def show_key(self, key):
        """Selecciona la tarjeta de un dataset, si está a la vista."""
        row = self.model().row_of(key)
        if row < 0:
            self.clearSelection()
            return False
        index = self.model().index(row)
        self.setCurrentIndex(index)
        self.scrollTo(index)
        return True


# --------------------------------------------------------------- separador ----

class _Handle(QSplitterHandle):
    """Una línea con un asa en el centro, que se marca al pasar el ratón."""

    def __init__(self, orientation, parent):
        super().__init__(orientation, parent)
        self.setAttribute(Qt.WA_Hover)
        self.setToolTip("Arrastra para repartir el espacio. Doble clic: el reparto inicial.")

    def paintEvent(self, _event):
        palette = self.palette()
        window, text = palette.color(QPalette.Window), palette.color(QPalette.WindowText)
        active = self.underMouse()
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        middle = QRectF(self.rect()).center()
        painter.setPen(QPen(_blend(window, text, 0.18), 1))
        if self.orientation() == Qt.Vertical:
            painter.drawLine(QPointF(0, middle.y()), QPointF(self.width(), middle.y()))
            grip = QRectF(0, 0, 56, 5)
        else:
            painter.drawLine(QPointF(middle.x(), 0), QPointF(middle.x(), self.height()))
            grip = QRectF(0, 0, 5, 56)
        grip.moveCenter(middle)
        painter.setPen(Qt.NoPen)
        painter.setBrush(palette.color(QPalette.Highlight) if active else _blend(window, text, 0.4))
        painter.drawRoundedRect(grip, 2.5, 2.5)

    def mouseDoubleClickEvent(self, _event):
        self.splitter().reset()


class SharedSplitter(QSplitter):
    """Dos paneles, uno sobre otro o uno junto a otro, que conservan su proporción.

    La proporción solo la cambia el usuario. Al variar el tamaño de la ventana o lo que
    necesita un panel se vuelve a aplicar, así que un momento de estrechez no deja huella.
    """
    share_changed = pyqtSignal(float)

    def __init__(self, default, parent=None, orientation=Qt.Vertical):
        super().__init__(orientation, parent)
        self.default = self.share = default
        self.setHandleWidth(13)
        self.setChildrenCollapsible(False)
        self.splitterMoved.connect(self._on_moved)

    def createHandle(self):
        return _Handle(self.orientation(), self)

    def set_share(self, share):
        self.share = share
        self._apply()

    def reset(self):
        self.set_share(self.default)
        self.share_changed.emit(self.share)

    def _on_moved(self, *_):
        top, bottom = self.sizes()
        if top and bottom:  # con un panel oculto no hay nada que repartir
            self.share = top / (top + bottom)
            self.share_changed.emit(self.share)

    def _apply(self):
        room = (self.height() if self.orientation() == Qt.Vertical else self.width()) \
            - self.handleWidth()
        if self.count() == 2 and room > 0:
            top = round(room * self.share)
            self.setSizes([top, room - top])

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._apply()

    def event(self, event):
        done = super().event(event)
        if event.type() == QEvent.LayoutRequest:
            self._apply()
        return done


# ---------------------------------------------------------------- imágenes ----

def decode_thumbnail(data, side=2 * THUMBNAIL):
    """Una miniatura a partir del contenido de un archivo; None si no se entiende.

    Se puede llamar desde el hilo de la tarea: QImage no necesita el de la interfaz.
    """
    array = QByteArray(data)
    buffer = QBuffer(array)
    buffer.open(QIODevice.ReadOnly)
    image_reader = QImageReader(buffer)
    image_reader.setAutoTransform(True)
    size = image_reader.size()
    if size.isValid() and max(size.width(), size.height()) > side:
        image_reader.setScaledSize(size.scaled(side, side, Qt.KeepAspectRatio))
    image = image_reader.read()
    buffer.close()
    if image.isNull():
        return None
    return image if max(image.width(), image.height()) <= side else \
        image.scaled(side, side, Qt.KeepAspectRatio, Qt.SmoothTransformation)


class Gallery(QListWidget):
    """Muestra de las imágenes de un conjunto."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setViewMode(QListView.IconMode)
        self.setResizeMode(QListView.Adjust)
        self.setMovement(QListView.Static)
        self.setIconSize(QSize(THUMBNAIL, THUMBNAIL))
        self.setGridSize(QSize(THUMBNAIL + 18, THUMBNAIL + 30))
        self.setUniformItemSizes(True)
        self.setSelectionMode(QAbstractItemView.NoSelection)
        self.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.setTextElideMode(Qt.ElideRight)
        self.places = {}

    def expect(self, pictures):
        """Reserva un hueco para cada imagen; se rellenan según llegan."""
        self.clear()
        self.places = {}
        blank = QPixmap(THUMBNAIL * 2, THUMBNAIL * 2)
        blank.fill(Qt.transparent)
        painter = QPainter(blank)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(128, 128, 128, 45))
        painter.drawRoundedRect(QRectF(blank.rect()).adjusted(8, 8, -8, -8), 14, 14)
        painter.end()
        icon = QIcon(blank)
        for picture in pictures:
            item = QListWidgetItem(icon, picture.category or picture.stem)
            item.setToolTip(f"{picture.path}\n{engine.size_text(picture.size)}")
            item.setSizeHint(QSize(THUMBNAIL + 14, THUMBNAIL + 26))
            self.addItem(item)
            self.places[picture.path] = item

    def put(self, path, image):
        item = self.places.get(path)
        if item is None:
            return
        if image is None:
            item.setText("No se puede leer")
            return
        square = QImage(THUMBNAIL * 2, THUMBNAIL * 2, QImage.Format_ARGB32_Premultiplied)
        square.fill(Qt.transparent)
        if max(image.width(), image.height()) < square.width():
            image = image.scaled(square.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
        painter = QPainter(square)
        painter.drawImage((square.width() - image.width()) // 2,
                          (square.height() - image.height()) // 2, image)
        painter.end()
        item.setIcon(QIcon(QPixmap.fromImage(square)))


class _BarDelegate(QStyledItemDelegate):
    def paint(self, painter, option, index):
        share = index.data(Qt.UserRole + 1) or 0
        rect = QRectF(option.rect).adjusted(2, 2, -2, -2)
        rect.setWidth(max(rect.width() * share, 2))
        color = QColor(KIND_COLORS[IMAGES])
        color.setAlphaF(0.28)
        painter.fillRect(rect, color)
        super().paint(painter, option, index)


class CategoryList(QListWidget):
    """Cuántas imágenes hay de cada categoría; elegir una enseña las suyas."""
    category_chosen = pyqtSignal(object)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setItemDelegate(_BarDelegate(self))
        self.setSelectionMode(QAbstractItemView.SingleSelection)
        self.currentItemChanged.connect(self._on_changed)

    def set_pictures(self, pictures):
        counts = Counter(picture.category for picture in pictures if picture.category)
        blocked = self.blockSignals(True)
        self.clear()
        self._add("Todas", len(pictures), None, 0)
        top = max(counts.values(), default=1)
        for name in sorted(counts, key=lambda text: text.lower()):
            self._add(name, counts[name], name, counts[name] / top)
        self.setCurrentRow(0)
        self.blockSignals(blocked)
        self.setVisible(bool(counts))

    def _add(self, name, count, value, share):
        item = QListWidgetItem(f"{name}  ({format_int(count)})")
        item.setData(Qt.UserRole, value)
        item.setData(Qt.UserRole + 1, share)
        item.setToolTip(f"{name}: {plural(count, 'imagen', 'imágenes')}")
        self.addItem(item)

    def _on_changed(self, current, _previous):
        if current is not None:
            self.category_chosen.emit(current.data(Qt.UserRole))


# --------------------------------------------------------- opciones de lectura ----

class OptionsPanel(QFrame):
    """Cómo interpretar un archivo, cuando lo automático no acierta."""
    edited = pyqtSignal()

    CHOICES = (
        ("encoding", "Codificación:", [
            (AUTO, "Automática"), ("utf-8", "UTF-8"), ("utf-16", "UTF-16"),
            ("cp1252", "Windows-1252"), ("latin-1", "ISO-8859-1"), ("mac_roman", "Mac Roman")]),
        ("delimiter", "Separador:", [
            (AUTO, "Automático"), (",", "coma"), (";", "punto y coma"), ("\t", "tabulador"),
            ("|", "barra |"), (" ", "espacio"), (":", "dos puntos")]),
        ("quotechar", "Comillas:", [('"', "dobles"), ("'", "simples"), ("", "sin comillas")]),
        ("decimal", "Decimal:", [(AUTO, "Automático"), (".", "punto"), (",", "coma")]),
        ("thousands", "Miles:", [
            (AUTO, "Automático"), ("", "ninguno"), (".", "punto"), (",", "coma"),
            (" ", "espacio"), ("'", "apóstrofo")]),
        ("date_order", "Orden de las fechas:", [
            (AUTO, "Automático"), ("dmy", "día/mes/año"), ("mdy", "mes/día/año")]),
    )

    def __init__(self, parent=None):
        super().__init__(parent)
        form = QFormLayout(self)
        form.setFieldGrowthPolicy(QFormLayout.FieldsStayAtSizeHint)
        self.combos = {}
        self.header_combo = QComboBox(self)
        for value, label in ((HEADER_AUTO, "Automática"), (HEADER_NONE, "No hay: son datos"),
                             (1, "En la fila…")):
            self.header_combo.addItem(label, value)
        self.header_spin = QSpinBox(self, minimum=1, maximum=1000000)
        self.skip_spin = QSpinBox(self, minimum=0, maximum=100000000)
        self.rows_spin = QSpinBox(self, minimum=0, maximum=2000000000, specialValueText="Todas")
        self.rows_spin.setSingleStep(1000)
        self.missing_edit = QLineEdit(self)
        self.missing_edit.setMinimumWidth(260)
        self.missing_edit.setToolTip("Textos que cuentan como valor perdido, separados por comas.")
        form.addRow("Máximo de filas:", self.rows_spin)
        form.addRow("Fila de nombres:", self.header_combo)
        form.addRow("Número de esa fila:", self.header_spin)
        self.header_label = form.labelForField(self.header_spin)
        form.addRow("Saltar filas:", self.skip_spin)
        form.addRow("Valores perdidos:", self.missing_edit)
        for name, label, values in self.CHOICES:
            combo = QComboBox(self)
            for value, text in values:
                combo.addItem(text, value)
            combo.activated.connect(self._on_edited)
            form.addRow(label, combo)
            self.combos[name] = combo
        reset = QToolButton(self, text="Volver a lo automático")
        reset.clicked.connect(self.reset)
        form.addRow("", reset)
        note = QLabel("Estas opciones son para tablas. Si no cambias nada, el widget las deduce.")
        note.setStyleSheet("color: #808080;")
        note.setWordWrap(True)
        form.addRow(note)
        self.header_combo.activated.connect(self._on_edited)
        for spin in (self.header_spin, self.skip_spin, self.rows_spin):
            spin.setKeyboardTracking(False)
            spin.valueChanged.connect(self._on_edited)
        self.missing_edit.editingFinished.connect(self._on_edited)
        self.current = Options()
        self.set_options(self.current)

    def options(self):
        options = Options()
        for name, combo in self.combos.items():
            setattr(options, name, combo.currentData())
        header = self.header_combo.currentData()
        options.header = self.header_spin.value() if header == 1 else header
        options.skip_rows = self.skip_spin.value()
        options.max_rows = self.rows_spin.value()
        options.na_values = self.missing_edit.text()
        options.sheet = self.current.sheet
        return options

    def set_options(self, options):
        self.current = options
        widgets = [*self.combos.values(), self.header_combo, self.header_spin, self.skip_spin,
                   self.rows_spin, self.missing_edit]
        for widget in widgets:
            widget.blockSignals(True)
        for name, combo in self.combos.items():
            combo.setCurrentIndex(max(combo.findData(getattr(options, name)), 0))
        self.header_combo.setCurrentIndex(2 if options.header > 0 else
                                          max(self.header_combo.findData(options.header), 0))
        self.header_spin.setValue(max(options.header, 1))
        self.skip_spin.setValue(options.skip_rows)
        self.rows_spin.setValue(options.max_rows)
        self.missing_edit.setText(options.na_values)
        for widget in widgets:
            widget.blockSignals(False)
        self._sync()

    def set_text_format(self, is_text):
        """Las opciones propias de un archivo de texto no valen para Excel ni JSON."""
        for name, combo in self.combos.items():
            combo.setEnabled(is_text or name == "date_order")

    def reset(self):
        self.set_options(Options(sheet=self.current.sheet))
        self.edited.emit()

    def _sync(self):
        visible = self.header_combo.currentData() == 1
        self.header_spin.setVisible(visible)
        self.header_label.setVisible(visible)

    def _on_edited(self, *_):
        self._sync()
        options = self.options()
        if options != self.current:
            self.current = options
            self.edited.emit()


class Hint(QWidget):
    """Lo que se ve cuando no hay ningún dataset elegido."""

    def __init__(self, text, parent=None):
        super().__init__(parent)
        self.text = text

    def paintEvent(self, _event):
        painter = QPainter(self)
        middle = self.rect().center()
        for offset, kind in ((-44, TABLE), (0, IMAGES), (44, ARCHIVE)):
            painter.setOpacity(0.55)
            draw_glyph(painter, QRectF(middle.x() - 17 + offset, middle.y() - 44, 34, 34), kind)
        painter.setOpacity(1)
        painter.setPen(QColor(128, 128, 128))
        painter.drawText(QRect(0, middle.y() + 4, self.width(), 60),
                         int(Qt.AlignHCenter | Qt.AlignTop | Qt.TextWordWrap), self.text)
