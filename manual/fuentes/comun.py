# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_toolbox. See the LICENSE and NOTICE files for details.
"""Acciones comunes: importar un archivo, fijar tipos y roles, abrir una tabla de ejemplo y limpiar."""
from arnes import *
from Orange.data import Table
def importa(f, t, archivo, saltar=0, na=None, **cols):
    """cols: nombre=(tipo, rol)"""
    from orangecontrib.orange_gualbe_toolbox.widgets import owfileimport as fi
    w = f.w(t); w.recent_paths.clear(); w.open_path(DATOS + "/" + archivo); f.espera()
    if saltar: w.advanced_toggle.setChecked(True); w.skip_spin.setValue(saltar); f.espera()
    if na: w.na_edit.setText(w.na_edit.text() + ", " + na); w.na_edit.editingFinished.emit(); f.espera()
    return w
def fija(w, nombre, tipo=None, rol=None):
    m = w.columns_model
    fila = [c.name for c in m.choices].index(nombre)
    if tipo: m.setData(m.index(fila, m.TYPE), tipo)
    if rol: m.setData(m.index(fila, m.ROLE), rol)
def muestra(f, t):  # abre el archivo de ejemplo con el widget File
    w = f.w(t[0]); 
    for i, p in enumerate(w.recent_paths):
        if p.relpath == t[1] or os.path.basename(p.abspath or "") == t[1]: w.select_file(i); break
    else: raise SystemExit("no está " + t[1])
    w.set_file_list() if hasattr(w, "set_file_list") else None
    f.espera()
def recta(clave, w, **hijos):
    """Escribe dónde queda cada control, para colocar los números en imagenes.py."""
    print("posiciones", clave, {k: tuple(round(x, 3) for x in rect(w, h)) for k, h in hijos.items()})
def limpia_clientes(f, t="Data Table Pro", hasta=99):
    from orangecontrib.orange_gualbe_toolbox.widgets import _dtp_engine as E
    d = f.w(t); p = d.current_page(); st = p.state
    def col(nombre):
        c = [x.name for x in st.columns].index(nombre)
        p.view.setCurrentIndex(p.model.index(0, c)); p.view.selectColumn(c); app.processEvents(); return c
    def reemplaza(a, b, regex=False, caso=False):
        d.regex_check.setChecked(regex); d.case_check.setChecked(caso); d.find_scope_combo.setCurrentIndex(1); d.find_scope = 1
        d.find_edit.setText(a); d.replace_edit.setText(b); d.find_all(); hall = d.find_status.text(); d.replace_all()
        print("   ", a, "→", b, "|", hall, "|", d.find_status.text())
    return d, p, col, reemplaza
