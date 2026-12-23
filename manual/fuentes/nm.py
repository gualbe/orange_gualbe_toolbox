# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_toolbox. See the LICENSE and NOTICE files for details.
"""Ayudas para Nomogram Pro: mover valores y leer la predicción."""
from ts import *
def pon(w, **v):
    a = w.analysis
    for i, var in enumerate(a.domain.attributes):
        if var.name in v: w.values[i] = float(var.values.index(v[var.name])) if var.is_discrete else float(v[var.name])
    w._values_changed(True)
def lee(w): 
    a = w.analysis; print("  valores", {var.name: (var.values[int(x)] if var.is_discrete else round(float(x), 3)) for var, x in zip(a.domain.attributes, w.values)}); print("  real", w.real)
def contr(f, t="Contribuciones"):
    x = f.w(t).input.table; print([v.name for v in x.domain.variables]); 
    for r in x: print("   ", [str(q) for q in r.list])
def estado(w): print([limpio(l.text()) for l in w.controlArea.findChildren(__import__("AnyQt.QtWidgets", fromlist=["QLabel"]).QLabel) if len(l.text()) > 30], mensajes(w))
