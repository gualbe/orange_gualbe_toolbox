# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_toolbox. See the LICENSE and NOTICE files for details.
"""Ejercicio 3: limpiar los clientes con Data Table Pro."""
from prep import *
f = Flujo(); f.nodo("File Import Pro", (100, 100)); f.nodo("Data Table Pro", (260, 100)); f.nodo("Distributions", (420, 100))
f.une("File Import Pro", "Data", "Data Table Pro", "Data"); f.une("Data Table Pro", "Data", "Distributions", "Data")
for t in f.n: f.w(t)
clientes(f); d = f.w("Data Table Pro")
d, p, col, r = limpia_clientes(f)
col("nombre"); d.regex_check.setChecked(True); d.find_scope_combo.setCurrentIndex(1); d.find_scope = 1
d.find_edit.setText(r"^(.+), (.+)$"); d.replace_edit.setText(r"\2 \1"); d.find_all(); f.foto("Data Table Pro", "e3_busca", 1180, 760)
recta("e3_busca", d, tabs=d.tabs, buscar=d.find_edit.parentWidget(), prefijo=d.prefix_edit.parentWidget(), columna=d.name_edit.parentWidget(), vista=d.filter_edit.parentWidget(), cambios=d.undo_button.parentWidget(), info=d.info_label.parentWidget())
d, p, col = limpia(f)
c = [x.name for x in p.state.columns].index("cuota"); col("cuota"); d.name_edit.setText("cuota_mensual"); d.rename_column()
d.show_bars = True; d.controls.show_bars.setChecked(True); d.controls.color_categories.setChecked(True); d.color_categories = True
p.view.clearSelection(); d.find_edit.setText(""); d.replace_edit.setText(""); p.matches = []; p.model.matches = {}; p.model.current = None; d.find_status.setText("")
p.sort("llamadas_soporte", True) if hasattr(p, "sort") else None
f.espera(); f.foto("Data Table Pro", "e3_final", 1180, 760, lambda w: (p.view.scrollToTop(), p.view.horizontalScrollBar().setValue(0), w.setFocus())); f.lienzo("e3_flujo")
print([ (x.name) for x in p.state.columns], mensajes(d), d.info_label.text())
ci = [x for x in p.state.columns if x.name == "ciudad"][0]; print(vars(ci).keys() if hasattr(ci, "__dict__") else ci)
D = f.w("Distributions"); D.var = D.data.domain["ciudad"]; print(D.data.domain["ciudad"].values, len(D.data))
import numpy as np; print(np.bincount(D.data.get_column("ciudad").astype(int)))
print("filas con más llamadas", [[str(D.data[i][k]) for k in ("código","nombre","ciudad","contrato","llamadas_soporte","abandono")] for i in range(5)])
def pon(w):
    from AnyQt.QtCore import QItemSelectionModel
    m = w._variables_model if hasattr(w, "_variables_model") else w.controls.var.model()
    i = [k for k in range(m.rowCount()) if str(m[k]) == "ciudad"][0]; w._listview.setCurrentIndex(m.index(i, 0)) if hasattr(w,"_listview") else None; 
try: f.foto("Distributions", "e3_dist", 900, 560, pon)
except Exception as e: print("dist", repr(e))
col("cuota_mensual"); d.suffix_edit.setText(" €"); d.affix_scope_combo.setCurrentIndex(1); d.affix_scope = 1; d.apply_affix(); print("sufijo:", mensajes(d), d.find_status.text()); os._exit(0)
