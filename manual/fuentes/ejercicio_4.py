# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_toolbox. See the LICENSE and NOTICE files for details.
"""Ejercicio 4: dos tablas y una selección."""
from prep import *
f = Flujo(); f.nodo("File Import Pro", (100, 60), "Clientes"); f.nodo("File Import Pro", (100, 190), "Ventas"); f.nodo("Data Table Pro", (280, 125)); f.nodo("Data Table", (470, 60), "Tabla completa"); f.nodo("Data Table", (470, 190), "Selección")
f.une("Clientes", "Data", "Data Table Pro", "Data"); f.une("Ventas", "Data", "Data Table Pro", "Data"); f.une("Data Table Pro", "Data", "Tabla completa", "Data"); f.une("Data Table Pro", "Selected Data", "Selección", "Data")
for t in f.n: f.w(t)
clientes(f, "Clientes"); v = f.w("Ventas"); v.recent_paths.clear(); v.open_path(DATOS + "/ventas.xlsx"); f.espera(); i = v.sheet_combo.findText("Ventas 2025"); v.sheet_combo.setCurrentIndex(i); v._on_sheet_selected(i); f.espera(); fija(v, "tienda", tipo=fi.CATEGORICAL); f.espera()
d = f.w("Data Table Pro"); d.tabs.setCurrentIndex(1); f.espera(); p = d.current_page()
p.sort("importe", True); d.controls.show_bars.setChecked(True); d.show_bars = True
from AnyQt.QtCore import QItemSelection, QItemSelectionModel
p.view.selectionModel().select(QItemSelection(p.model.index(0, 0), p.model.index(4, p.model.columnCount() - 1)), QItemSelectionModel.ClearAndSelect)
f.espera(); f.foto("Data Table Pro", "e4_final", 1180, 720)
def tab(t): 
    w = f.w(t); return w.input.table if hasattr(w.input, "table") else w.input
for t in ("Tabla completa", "Selección"):
    x = tab(t); print(t, x.name, len(x)); print(x[:5])
print([str(x["importe"]) for x in tab("Tabla completa")])
d.tabs.setCurrentIndex(0); f.espera(); print("al cambiar:", tab("Tabla completa").name, len(tab("Tabla completa")), tab("Selección"))
d.tabs.setCurrentIndex(1); f.espera(); f.lienzo("e4_flujo")
os._exit(0)
