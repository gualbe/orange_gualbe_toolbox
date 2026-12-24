# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_toolbox. See the LICENSE and NOTICE files for details.
"""Iconos de los seis widgets y la ventana Edit Links."""
from arnes import *
from AnyQt.QtGui import QPixmap, QRadialGradient, QBrush
from AnyQt.QtSvg import QSvgRenderer
W = os.path.dirname(MANUAL) + "/orangecontrib/orange_gualbe_toolbox/widgets/icons/"
for n in ("owfileimport", "owdatatablepro", "owsmote", "owtestscorepro", "ownomogrampro", "owgualbedatasets"):
    im = QImage(480, 480, QImage.Format_ARGB32); im.fill(QColor(0, 0, 0, 0)); p = QPainter(im); p.setRenderHint(QPainter.Antialiasing)
    g = QRadialGradient(240, 240, 240); c = QColor("#7B68EE"); g.setColorAt(0, c.lighter(125)); g.setColorAt(1, c); p.setBrush(QBrush(g)); p.setPen(Qt.NoPen); p.drawEllipse(4, 4, 472, 472)
    QSvgRenderer(W + n + ".svg").render(p, QRectF(72, 72, 336, 336)); p.end(); im.save(f"{CAP}/icono_{n}.png")
f = Flujo(); f.nodo("Data Table Pro", (0, 0)); f.nodo("Impute", (200, 0))
from orangecanvas.document.editlinksdialog import EditLinksDialog
a, b = f.n["Data Table Pro"], f.n["Impute"]
d = EditLinksDialog(None, windowTitle="Edit Links"); d.setNodes(a, b)
o = [c for c in a.output_channels() if c.name == "Data"][0]; i = b.input_channels()[0]; d.setLinks([(o, i)]); d.show(); 
for _ in range(20): app.processEvents(); time.sleep(.01)
d.grab().save(CAP + "/dialogo_enlaces.png")
os._exit(0)
