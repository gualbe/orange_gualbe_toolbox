# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_toolbox. See the LICENSE and NOTICE files for details.
"""Ejercicio 5: SMOTE con zoo."""
from prep import *
f = Flujo(); f.nodo("File", (100, 100)); f.nodo("SMOTE", (250, 100)); f.nodo("Data Table", (400, 100)); f.une("File", "Data", "SMOTE", "Data"); f.une("SMOTE", "Data", "Data Table", "Data")
for t in f.n: f.w(t)
muestra(f, ("File", "zoo.tab")); s = f.w("SMOTE"); print(mensajes(s), s.data_label.text(), s.algorithm_label.text())
f.foto("SMOTE", "e5_error", 980, 560)
s.controls.k_neighbors.setValue(3); f.espera(); print(mensajes(s), s.chart.headline(), s._counts, s._targets); f.foto("SMOTE", "e5_final", 980, 600)
recta("e5_final", s, datos=s.data_label.parentWidget(), alg=s.algorithm_label.parentWidget(), estr=s.percent_spin.parentWidget().parentWidget(), par=s.controls.k_neighbors.parentWidget().parentWidget(), graf=s.chart)
x = f.w("Data Table").input.table; print(len(x), x[-1])
for i in range(1, 4):
    s.strategy_index = i; s._on_settings_changed(); f.espera(); print(i, s.chart.headline(), s._targets, mensajes(s))
s.strategy_index = 3; s.target_percent = 50; s._on_settings_changed(); f.espera(); print("50%", s.chart.headline(), s._targets)
f.lienzo("e5_flujo"); os._exit(0)
