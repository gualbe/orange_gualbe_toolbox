# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_toolbox. See the LICENSE and NOTICE files for details.
"""Ejercicio 10: nomograma aproximado."""
from nm import *
f = Flujo(); f.nodo("File", (80, 130)); f.nodo("Random Forest", (230, 40)); f.nodo("Nomogram Pro", (420, 100)); f.nodo("Data Table", (230, 220))
f.une("File", "Data", "Random Forest", "Data"); f.une("Random Forest", "Model", "Nomogram Pro", "Model"); f.une("File", "Data", "Nomogram Pro", "Data"); f.une("File", "Data", "Data Table", "Data"); f.une("Data Table", "Selected Data", "Nomogram Pro", "Instance")
for t in f.n: f.w(t)
rf(f); muestra(f, ("File", "housing.tab")); f.espera(); d = f.w("Data Table"); 
from AnyQt.QtCore import QItemSelection, QItemSelectionModel
v = d.view
def fila(k):
    v.selectionModel().select(QItemSelection(v.model().index(k, 0), v.model().index(k, v.model().columnCount() - 1)), QItemSelectionModel.ClearAndSelect); d.commit.now(); f.espera()
w = f.w("Nomogram Pro"); w.controls.n_attributes.setValue(5)
for k in (0, 1, 2, 3, 4, 7, 40, 100, 162, 200, 280): fila(k); print("fila", k + 1, "MEDV", d.input.table[k].get_class(), "real", w.real, [m for m in mensajes(w) if "aleja" in m])
fila(0); estado(w); lee(w); f.foto("Nomogram Pro", "e10_a", 1280, 800)
for r in (5, 7, 8): pon(w, RM=r); f.espera(); print("RM", r, w.real, mensajes(w))
pon(w, RM=6.575)
for r in (5, 10, 20, 30): pon(w, LSTAT=r); f.espera(); print("LSTAT", r, w.real, mensajes(w))
fila(7); f.foto("Nomogram Pro", "e10_c", 1280, 800); f.lienzo("e10_flujo"); os._exit(0)
