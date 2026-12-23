# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_toolbox. See the LICENSE and NOTICE files for details.
"""Ejercicio 8: ventana deslizante."""
from ts import *
from orangecontrib.orange_gualbe_toolbox.widgets import _tsp_window as tw
f = Flujo(); f.nodo("File Import Pro", (80, 130)); f.nodo("Test & Score Pro", (420, 130)); L = ["Linear Regression", "Random Forest", "Constant"]
for i, l in enumerate(L): f.nodo(l, (250, (10, 215, 325)[i]))
f.une("File Import Pro", "Data", "Test & Score Pro", "Data")
for l in L: f.une(l, "Learner", "Test & Score Pro", "Learner")
for t in f.n: f.w(t)
rf(f); w = importa(f, "File Import Pro", "pasajeros_aereos.csv"); print([(c.name, c.type, c.role) for c in w.columns_model.choices], mensajes(w))
fija(w, "mes", rol=fi.META)
for k in (1, 2, 3): fija(w, f"pasajeros t+{k}", rol=fi.CLASS)
f.espera(); print(mensajes(w)); f.foto("File Import Pro", "e8_import", 1100, 720, lambda w: w.columns_view.scrollToBottom())
t = f.w("Test & Score Pro"); print("antes:", mensajes(t)); t.controls.resampling.buttons[6].click(); f.espera()
t.window_unit = tw.UNIT_TIME; t.window_time_unit = 5; t.window_test = 12; t.window_gap = 2; t._sync_window_values(); t._sync_window_controls(); t._window_changed(); f.espera(); 
print([t.metric_combo.itemText(i) for i in range(t.metric_combo.count())]); metrica(t, "Root mean square error"); f.espera(); franja(t); tabla(t); print(mensajes(t))
for k in range(t.horizon_combo.count()):
    t.horizon_combo.setCurrentIndex(k); t._horizon_target_chosen(k); f.espera(); print(t.horizon_combo.itemText(k)); franja(t); tabla(t)
t.horizon_combo.setCurrentIndex(0); t._horizon_target_chosen(0); f.espera()
pinta(f, "Test & Score Pro", "Ventanas", "e8_vent", 1240, 900); pinta(f, "Test & Score Pro", "Horizontes", "e8_horiz", 1180, 700)
print("filas ventanas"); m = t.windows_table.model() if hasattr(t, "windows_table") else None
if m: print([[m.data(m.index(i, j)) for j in range(m.columnCount())] for i in range(m.rowCount())])
f.lienzo("e8_flujo"); t.window_advance = tw.ROLLING; t._window_changed(); f.espera(); print("ROLLING"); franja(t); tabla(t); os._exit(0)
