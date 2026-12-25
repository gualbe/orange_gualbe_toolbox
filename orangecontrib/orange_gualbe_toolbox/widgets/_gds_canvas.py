# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_toolbox. See the LICENSE and NOTICE files for details.

"""Lleva al lienzo de Orange los flujos del libro, conectados al widget Gualbe Datasets.

Todo pasa por el editor del workflow (`SchemeEditWidget`), como si lo hiciera el usuario: un
solo «Deshacer» lo quita entero. Fuera del lienzo (en las pruebas o en otro programa)
`Canvas.find` devuelve None y el widget lo dice.
"""
from dataclasses import dataclass, field
from typing import List

from AnyQt.QtCore import QRectF
from AnyQt.QtGui import QTextDocument
from AnyQt.QtWidgets import QApplication

from orangecanvas.document.schemeedit import SchemeEditWidget
from orangecanvas.scheme import SchemeLink, SchemeTextAnnotation

from orangecontrib.orange_gualbe_toolbox.widgets._gds_book import plain_name

STEP_X, STEP_Y = 150, 116          # separación entre widgets en el lienzo
BOOK_X, BOOK_Y = 142.5, 86         # y en los dibujos del libro
NODE = QRectF(-55, -45, 110, 105)  # lo que ocupa un widget con su título
NOTE_WIDTH = 470
SEPARATION = 40
# Nombres del libro que en las versiones actuales de Orange son otros.
RENAMED = {"featureconstructor": "formula", "featurestatistics": "columnstatistics"}


@dataclass
class Added:
    """Lo que se ha añadido al lienzo."""
    nodes: List[object] = field(default_factory=list)
    links: int = 0
    unlinked: List[str] = field(default_factory=list)


class Canvas:
    """El editor del workflow en el que está un widget."""

    def __init__(self, document, scheme, node):
        self.document = document
        self.scheme = scheme
        self.node = node
        self._names = None

    @classmethod
    def find(cls, widget):
        manager = getattr(widget, "signalManager", None)
        scheme = getattr(manager, "workflow", getattr(manager, "scheme", lambda: None))()
        if scheme is None or not hasattr(scheme, "node_for_widget"):
            return None
        node = scheme.node_for_widget(widget)
        if node is None:
            return None
        for window in QApplication.topLevelWidgets():
            editors = [window] if isinstance(window, SchemeEditWidget) else \
                window.findChildren(SchemeEditWidget)
            for editor in editors:
                if editor.scheme() is scheme:
                    return cls(editor, scheme, node)
        return None

    def descriptions(self):
        """Los widgets instalados, por su nombre simplificado."""
        if self._names is None:
            self._names = {}
            registry = self.document.registry()
            for description in registry.widgets() if registry is not None else ():
                if ".obsolete." in description.qualified_name:
                    continue
                # Si dos add-ons comparten un nombre, vale el de Orange.
                known = self._names.get(plain_name(description.name))
                if known is None or not known.qualified_name.startswith("Orange."):
                    self._names[plain_name(description.name)] = description
        return self._names

    def description(self, name):
        names = self.descriptions()
        plain = plain_name(name)
        return names.get(plain) or names.get(RENAMED.get(plain, ""))

    # ------------------------------------------------------------ añadir ----

    def add_widget(self, name):
        """Añade un widget y lo conecta a estos datos, si se puede."""
        description = self.description(name)
        x, y = self.node.position
        added = Added()
        with _Macro(self.document, f"Añadir {description.name}"):
            place = self._free(QRectF(NODE).translated(x + STEP_X, y))
            node = self.document.createNewNode(
                description, position=(place.x() - NODE.x(), place.y() - NODE.y()))
            added.nodes.append(node)
            self._connect(self.node, node, [], added)
        return added

    def add_flow(self, tutorial, note, extra=None):
        """Monta el flujo de una ficha.

        Los widgets que abren datos en el libro no se añaden: el que sea None en `extra`
        es este mismo widget y los demás, ajustes para otros Gualbe Datasets.
        """
        flow = tutorial.flow
        sources = flow.sources()
        extra = list(extra) if extra else [None]
        extra += [None] * (len(sources) - len(extra))
        own = next((number for number, settings in zip(sources, extra) if settings is None), None)
        origin = flow.nodes[own if own is not None else 0]
        x, y = self.node.position
        places = [(x + (left - origin[1]) * STEP_X / BOOK_X, y + (top - origin[2]) * STEP_Y / BOOK_Y)
                  for _, left, top in flow.nodes]
        text = QTextDocument()
        text.setMarkdown(note)
        text.setTextWidth(NOTE_WIDTH - 16)
        area = QRectF(x - 40, max(top for _, top in places) + 85, NOTE_WIDTH,
                      text.size().height() + 24)
        # Este widget ya está puesto: lo que tiene que caber es lo demás.
        block = QRectF(area)
        for number, (left, top) in enumerate(places):
            if number != own:
                block = block.united(NODE.translated(left, top))
        free = self._free(block)
        dx, dy = free.x() - block.x(), free.y() - block.y()

        added = Added()
        nodes = {}
        with _Macro(self.document, f"Montar el flujo de {tutorial.title}"):
            for number, (name, _, _) in enumerate(flow.nodes):
                left, top = places[number][0] + dx, places[number][1] + dy
                if number in sources:
                    settings = extra[sources.index(number)]
                    if settings is None:
                        nodes[number] = self.node
                        continue
                    node = self.document.newNodeHelper(self.node.description, position=(left, top))
                    node.properties = settings
                    self.document.addNode(node)
                else:
                    description = self.description(name)
                    if description is None:
                        continue
                    node = self.document.createNewNode(description, position=(left, top))
                nodes[number] = node
                added.nodes.append(node)
            # Si dos widgets compiten por una misma entrada, ganan los datos de la ficha.
            for first, last, channel in sorted(flow.links, key=lambda link: link[0] not in sources):
                if first in nodes and last in nodes:
                    # El libro rotula cada canal una vez: las demás flechas del mismo widget lo heredan.
                    channels = [channel] if channel else \
                        [other for start, _, other in flow.links if start == first and other]
                    fed = any(end == first for _, end, _ in flow.links)
                    self._connect(nodes[first], nodes[last], channels, added, fed, bool(channel))
            # Al conectar puede haberse añadido algún widget más: la nota va debajo de todo.
            place = self._free(area.translated(dx, dy), around=False)
            self.document.addAnnotation(SchemeTextAnnotation(
                (place.x(), place.y(), place.width(), place.height()), note,
                "text/markdown", {"size": 12}))
        return added

    def _connect(self, source, sink, channels, added, fed=False, explicit=False):
        """Une dos widgets por el canal que dice el libro o, si no, por el que elegiría Orange.

        `explicit`: el canal está escrito en esa misma flecha, así que vale aunque Orange no lo
        proponga, como Data Subset. `fed`: el origen recibe datos. Entonces Preprocess da los
        datos preparados y no solo la receta, que dejaría sin modelo a lo que viene detrás.
        """
        proposed = self.scheme.propose_links(source, sink)
        order = [item for channel in map(plain_name, channels) for item in proposed
                 if channel in (plain_name(item[0].name), plain_name(item[1].name))
                 and (explicit or item[2] >= 0)]
        rest = [item for item in proposed if item[2] >= 0]
        if fed:
            rest.sort(key=lambda item: item[0].name == "Preprocessor")
        for output, sink_input, _ in order + rest:
            link = SchemeLink(source, output, sink, sink_input)
            if self.scheme.can_connect(link):
                self.document.addLink(link)
                added.links += 1
                return
        if not self._connect_with_distances(source, sink, added):
            added.unlinked.append(f"{source.title} → {sink.title}")

    def _connect_with_distances(self, source, sink, added):
        """El libro abrevia: dibuja «datos → Hierarchical Clustering» sin el Distances de en medio."""
        description = self.descriptions().get("distances")
        if description is None or not any(plain_name(item.name) == "distances"
                                          for item in sink.input_channels()):
            return False
        x, y = source.position[0], sink.position[1]
        taken = [NODE.translated(*node.position) for node in self.scheme.nodes]
        while any(rect.intersects(NODE.translated(x, y)) for rect in taken):
            y += STEP_Y
        node = self.document.newNodeHelper(description, position=(x, y))
        first = self.scheme.propose_links(source, node)
        last = self.scheme.propose_links(node, sink)
        if not first or not last:
            return False
        self.document.addNode(node)
        self.document.addLink(SchemeLink(source, first[0][0], node, first[0][1]))
        self.document.addLink(SchemeLink(node, last[0][0], sink, last[0][1]))
        added.nodes.append(node)
        added.links += 2
        return True

    def _free(self, block, around=True):
        """El mismo rectángulo, más abajo si choca con algo que ya está en el lienzo.

        `around`: lo que se pone rodea a este widget, que no cuenta como estorbo.
        """
        taken = [NODE.translated(*node.position) for node in self.scheme.nodes]
        taken += [_annotation_rect(item) for item in self.scheme.annotations]
        block = QRectF(block)
        own = NODE.translated(*self.node.position)
        if around and block.contains(own.center()):
            taken.remove(own)  # queda dentro del dibujo, en su hueco
        while True:
            hit = [rect.bottom() for rect in taken if rect.intersects(block)]
            if not hit:
                return block
            block.moveTop(max(hit) + SEPARATION)

    def show(self, nodes):
        """Pone delante el lienzo con lo añadido a la vista."""
        window = self.document.window()
        if window.isMinimized():
            window.showNormal()
        window.raise_()
        window.activateWindow()
        view = self.document.view()
        area = QRectF(NODE.translated(*self.node.position))
        for node in nodes:
            area = area.united(NODE.translated(*node.position))
        view.ensureVisible(area, 20, 20)


def _annotation_rect(annotation):
    if isinstance(annotation, SchemeTextAnnotation):
        return QRectF(*annotation.rect)
    (x1, y1), (x2, y2) = annotation.start_pos, annotation.end_pos
    return QRectF(min(x1, x2), min(y1, y2), abs(x2 - x1) + 1, abs(y2 - y1) + 1)


class _Macro:
    """Agrupa los cambios en un solo «Deshacer»."""

    def __init__(self, document, text):
        self.stack = document.undoStack()
        self.text = text

    def __enter__(self):
        self.stack.beginMacro(self.text)

    def __exit__(self, *_):
        self.stack.endMacro()
