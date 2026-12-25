# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_toolbox. See the LICENSE and NOTICE files for details.
"""Ejercicios 11 y 12: Gualbe Datasets. Necesitan conexión a Internet."""
from comun import *
from orangecontrib.orange_gualbe_toolbox.widgets import _gds_panel, owgualbedatasets as gd
_gds_panel.BookPanel.view_class = _gds_panel.WebView   # con gráficos, aunque no haya pantalla (Orange 3.40)
VINO = "ciencia_de_datos/04_clasificacion_ciencias_naturales/wine/wine"
SENALES = "ciencia_de_datos/11_imagenes/traffic_signs/traffic_signs_imagenes.zip"
def cifras(w):
    print("  ", w.title_label.text(), "|", w.rows_tile.value.text(), "filas", w.columns_tile.value.text(), "columnas", w.missing_tile.value.text(),
          "|", [w.tabs.tabText(i) for i in range(w.tabs.count()) if w.tabs.isTabVisible(i)], "|", w.status_label.text(), mensajes(w))
# ej 11
f = Flujo(); f.nodo("Gualbe Datasets", (100, 100)); f.nodo("Rank", (280, 50)); f.nodo("Scatter Plot", (280, 160))
f.une("Gualbe Datasets", "Data", "Rank", "Data"); f.une("Gualbe Datasets", "Data", "Scatter Plot", "Data")
w = f.w("Gualbe Datasets"); f.w("Rank"); f.w("Scatter Plot"); f.espera()
print(w.repository_label.text())
w.mode_group.button(gd.CATEGORIES).click(); w.go_to(["task", "Clasificación multiclase"]); print("multiclase", w.count_label.text())
w.search_edit.setText("vino"); f.espera(); print("vino", w.count_label.text(), [i.key for i in w.cards.model().items])
w.search_edit.setText("wine"); f.espera(); print("wine", w.count_label.text(), [i.title for i in w.cards.model().items])
w._on_card(w.catalog.datasets[VINO]); f.espera(); cifras(w); w.show(); f.espera(); time.sleep(.5); f.espera(); f.foto("Gualbe Datasets", "gd_vista", 1500, 800)
recta("gd_vista", w, solo=w.only_button, tutorial=w.book_panel, boton=w.book_button, repositorio=w.repository_label, modos=w.mode_group.button(0), arbol=w.tree, busca=w.search_edit, tarjetas=w.cards, titulo=w.title_label, cargar=w.load_button, pestanas=w.tabs)
def ficha(nombre, seccion):
    w._on_book("ir", seccion)
    for _ in range(300): app.processEvents(); time.sleep(.01)   # el destello de la sección
    w.book_panel.grab().save(f"{CAP}/{nombre}.png")
print("ficha", w.book_panel.tutorial.number, w.book_panel.tutorial.title, w.book_panel.tutorial.steps); ficha("gd_tut_columnas", "s4"); ficha("gd_tut_flujo", "s6")
w.book_button.click(); w.tabs.setCurrentIndex(2); f.foto("Gualbe Datasets", "gd_columnas", 1180, 760); w.tabs.setCurrentIndex(1)
print([(c.name, c.type, c.role) for c in w.columns_model.choices][:3], w.columns_model.meanings)
w.load_button.click(); f.espera(); cifras(w); t = w._output.table; print(t.domain, len(t))
r = f.w("Rank"); f.espera(); f.foto("Rank", "gd_rank", 700, 460)
m = r.ranksModel; print([[r.ranksView.model().index(i, j).data() for j in range(4)] for i in range(4)], [r.ranksView.verticalHeader().model().headerData(i, Qt.Vertical) for i in range(4)])
s = f.w("Scatter Plot"); s.set_attr((t.domain["Flavanoids"], t.domain["Proline"])); f.espera(); f.foto("Scatter Plot", "gd_puntos", 900, 520); f.lienzo("gd_flujo")
# reto 11
print("salida", w._output.table.name, len(w._output.table)); w._on_card(next(i for i in w.cards.model().items if i.key.endswith("wine_quality_red"))); f.espera(); cifras(w)
print([(c.name, c.role) for c in w.columns_model.choices if c.role == "class"], w.load_button.text(), len(w._output.table))
# el flujo de la ficha
h = Flujo(); h.nodo("Gualbe Datasets", (100, 100)); u = h.w("Gualbe Datasets"); u.show(); h.espera(); u.show_dataset(u.catalog.datasets[VINO]); h.espera()
u._on_book("flujo", ""); [h.s.widget_for_node(n) for n in h.s.nodes]; h.espera(); print(u.book_panel.notice.text(), [(e.source_node.title, e.source_channel.name, e.sink_node.title) for e in h.s.links]); h.lienzo("gd_montado")
# ej 12
g = Flujo(); g.nodo("Gualbe Datasets", (100, 100)); g.nodo("Data Table", (280, 100)); g.une("Gualbe Datasets", "Data", "Data Table", "Data")
v = g.w("Gualbe Datasets"); v.book_button.click(); g.w("Data Table"); g.espera()
v.mode_group.button(gd.FOLDERS).click(); v.go_to(["folder", "ciencia_de_datos/11_imagenes"]); v._on_card(v.catalog.datasets[SENALES]); g.espera(); cifras(v)
print([v.label_combo.itemText(i) for i in range(v.label_combo.count())], v.label_combo.currentText())
g.foto("Gualbe Datasets", "gd_i_vista", 1180, 760)
print({c: sum(p.category == c for p in v.content.pictures) for c in sorted({p.category for p in v.content.pictures})})
v.label_combo.setCurrentIndex(1); v._on_label(1); g.espera(); cifras(v); print([(c.name, c.type, c.role) for c in v.columns_model.choices], v.columns_model.meanings, [v.preview_model.index(0, j).data() for j in range(5)]); v.label_combo.setCurrentIndex(0); v._on_label(0); g.espera()
v.class_spin.setValue(5); g.espera(); cifras(v); v.load_button.click(); g.espera(); cifras(v); t = v._output.table; print(len(t), t.domain, t.domain["image"].attributes if "image" in t.domain else ""); print(t[:3])
v.class_spin.setValue(0); g.espera(); v.load_button.click(); g.espera(); cifras(v); print(len(v._output.table)); print(v.info_browser.toPlainText()[:700])
os._exit(0)
