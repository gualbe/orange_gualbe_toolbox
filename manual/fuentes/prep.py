# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_toolbox. See the LICENSE and NOTICE files for details.
"""Datos de clientes ya importados y limpios, como quedan tras los ejercicios 1 y 3."""
from comun import *
from orangecontrib.orange_gualbe_toolbox.widgets import owfileimport as fi
def clientes(f, t="File Import Pro"):
    w = importa(f, t, "clientes_telecom.csv", 2, "s/d"); fija(w, "alta", rol=fi.META); fija(w, "abandono", rol=fi.CLASS); f.espera(); w.advanced_toggle.setChecked(False); return w
def limpia(f):
    d, p, col, r = limpia_clientes(f)
    col("nombre"); r(r"^(.+), (.+)$", r"\2 \1", True)
    col("ciudad"); r("^sev.*la$", "Sevilla", True); r("^granada$", "Granada", True)
    for a, b in (("Malaga", "Málaga"), ("Cadiz", "Cádiz"), ("Cordoba", "Córdoba")): r(a, b)
    f.espera(); return d, p, col
