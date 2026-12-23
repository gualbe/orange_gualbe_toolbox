# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_toolbox. See the LICENSE and NOTICE files for details.
"""Ejercicios 1 y 2: File Import Pro."""
from comun import *
from orangecontrib.orange_gualbe_toolbox.widgets import owfileimport as fi
print({k: getattr(fi, k) for k in ("NUMERIC","CATEGORICAL","TEXT","DATETIME","TYPE_LABELS","CLASS","META") if hasattr(fi, k)})
f = Flujo(); f.nodo("File Import Pro", (100, 100)); f.nodo("Data Table", (280, 100)); f.une("File Import Pro", "Data", "Data Table", "Data")
w = f.w("File Import Pro"); f.w("Data Table")
importa(f, "File Import Pro", "clientes_telecom.csv"); f.foto("File Import Pro", "e1_mal", 1100, 640)
w.advanced_toggle.setChecked(True); w.skip_spin.setValue(2); f.espera()
print("con saltar", mensajes(w))
importa_na = w.na_edit.text(); print("NA:", importa_na)
w.na_edit.setText(importa_na + ", s/d"); w.na_edit.editingFinished.emit(); f.espera(); print("con s/d", mensajes(w))
fija(w, "alta", rol=fi.META); fija(w, "abandono", rol=fi.CLASS); f.espera()
print([(c.name, c.type, c.role) for c in w.columns_model.choices]); print(w.missing_tile.__dict__.keys(), mensajes(w))
sc = w.columns_view.verticalScrollBar()
def baja(w): w.columns_view.scrollToBottom()
f.foto("File Import Pro", "e1_bien", 1100, 760, baja); f.lienzo("e1_flujo")
recta("e1_bien", w, origen=w.file_combo.parentWidget(), formato=w.format_combo.parentWidget(), avanzada=w.advanced_panel, resumen=w.type_bar, columnas=w.columns_view, previa=w.preview_view if hasattr(w,"preview_view") else w.columns_view)
t = f.w("Data Table"); print(t.dataset.table if hasattr(t,"dataset") else [k for k in t.__dict__ if "data" in k.lower() or "input" in k])
# ej 2
g = Flujo(); g.nodo("File Import Pro", (100, 100)); g.nodo("Data Table", (280, 100)); g.une("File Import Pro", "Data", "Data Table", "Data")
v = g.w("File Import Pro"); g.w("Data Table"); v.recent_paths.clear(); v.open_path(DATOS + "/ventas.xlsx"); g.espera()
v.advanced_toggle.setChecked(False)
print("hojas", [v.sheet_combo.itemText(i) for i in range(v.sheet_combo.count())], v.sheet_combo.currentText(), mensajes(v), v.status_label.text())
g.foto("File Import Pro", "e2_a", 1100, 560)
i = v.sheet_combo.findText("Ventas 2025"); v.sheet_combo.setCurrentIndex(i); v._on_sheet_selected(i); g.espera(); print(mensajes(v))
print([(c.name, c.type, c.role, m.n_missing, m.n_unique) for c, m in zip(v.columns_model.choices, v.columns_model.columns)])
fija(v, "tienda", tipo=fi.CATEGORICAL if hasattr(fi, "CATEGORICAL") else 1); g.espera(); g.foto("File Import Pro", "e2_b", 1100, 660)
print(mensajes(v), v.status_label.text())
os._exit(0)
