# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_toolbox. See the LICENSE and NOTICE files for details.
"""Ayudas para Test & Score Pro: leer la tabla y la conclusión, elegir métrica y capturar una pestaña."""
from prep import *
import re
from orangecontrib.orange_gualbe_toolbox.widgets.owtestscorepro import OWTestScorePro as T
def rf(f, t="Random Forest"):
    w = f.w(t); w.controls.use_random_state.setChecked(True); w.settings_changed() if hasattr(w, "settings_changed") else None
def limpio(h): return re.sub("<[^>]+>", " ", h)
def tabla(w):
    m = w.scores_model if hasattr(w, "scores_model") else None
    if m is None: print([k for k in w.__dict__ if "model" in k or "banner" in k]); return
    c = [m.headerData(i, 1) for i in range(m.columnCount())]; print(c)
    for i in range(m.rowCount()): print("  ", [m.data(m.index(i, j)) for j in range(m.columnCount())])
def franja(w):
    for k, v in w.__dict__.items():
        if "banner" in k and hasattr(v, "text"): print("FRANJA:", limpio(v.text()))
def pinta(f, t, tab, nombre, ancho=1180, alto=680):
    w = f.w(t)
    def ir(w):
        w.tabs.setCurrentIndex([w.tabs.tabText(i) for i in range(w.tabs.count())].index(tab)); 
        for _ in range(20): app.processEvents(); time.sleep(.01)
        c = w.tabs.currentWidget(); c.redraw() if hasattr(c, "redraw") else None
    f.foto(t, nombre, ancho, alto, ir)
def metrica(w, m): i = w.metric_combo.findText(m); assert i >= 0, m; w.metric_combo.setCurrentIndex(i); w._metric_chosen(i)
