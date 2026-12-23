# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_toolbox. See the LICENSE and NOTICE files for details.
"""Ejercicio 9: nomograma exacto."""
from nm import *
f = Flujo(); f.nodo("File", (80, 130)); f.nodo("Logistic Regression", (230, 60)); f.nodo("Nomogram Pro", (390, 130)); f.nodo("Data Table", (550, 130), "Contribuciones")
f.une("File", "Data", "Logistic Regression", "Data"); f.une("Logistic Regression", "Model", "Nomogram Pro", "Model"); f.une("File", "Data", "Nomogram Pro", "Data"); f.une("Nomogram Pro", "Contributions", "Contribuciones", "Data")
for t in f.n: f.w(t)
muestra(f, ("File", "heart_disease.tab")); w = f.w("Nomogram Pro"); f.espera(); estado(w); w.controls.n_attributes.setValue(6); f.espera(); lee(w)
f.foto("Nomogram Pro", "e9_tipico", 1280, 760); recta("e9_tipico", w, izq=w.controlArea, vista=w.mainArea)
for v in ({"major vessels colored": 2}, {"max HR": 110}):
    pon(w, **v); f.espera(); print(v); lee(w)
f.foto("Nomogram Pro", "e9_mov", 1280, 760); contr(f); print(w.scale.__dict__.keys() if hasattr(w.scale,'__dict__') else '')
pon(w, **{"chest pain":"non-anginal"}); f.espera(); print("reto"); lee(w); f.lienzo("e9_flujo"); os._exit(0)
