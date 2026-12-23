# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_toolbox. See the LICENSE and NOTICE files for details.
"""Ejercicio 7: cuatro modelos con Test & Score Pro, y su informe."""
from ts import *
f = Flujo(); f.nodo("File", (80, 195)); f.nodo("Test & Score Pro", (440, 195))
L = ["Logistic Regression", "Random Forest", "Naive Bayes", "Tree"]
for i, l in enumerate(L): f.nodo(l, (260, (-40, 70, 270, 380)[i])); 
f.nodo("Confusion Matrix", (610, 195)); f.une("File", "Data", "Test & Score Pro", "Data")
for l in L: f.une(l, "Learner", "Test & Score Pro", "Learner")
f.une("Test & Score Pro", "Evaluation Results", "Confusion Matrix", "Evaluation Results")
for t in f.n: f.w(t)
rf(f); muestra(f, ("File", "heart_disease.tab")); w = f.w("Test & Score Pro"); f.espera()
print([w.tabs.tabText(i) for i in range(w.tabs.count())], [w.metric_combo.itemText(i) for i in range(w.metric_combo.count())], w.metric_combo.currentText())
franja(w); tabla(w); print(mensajes(w))
for tab, n in (("Puntuaciones", "e7_punt"), ("Comparación", "e7_comp"), ("Rangos", "e7_rangos"), ("Matriz", "e7_matriz"), ("Bayesiano", "e7_bayes")): pinta(f, "Test & Score Pro", tab, n)
w.tabs.setCurrentIndex(0); app.processEvents(); recta("e7_punt", w, muestreo=w.controls.resampling, comparar=w.metric_combo.parentWidget(), avanzadas=w.advanced_toggle, informe=w.report_button2, pest=w.tabs.tabBar(), tabla=w.tabs)
m = w.details_model if hasattr(w, "details_model") else None
if m: 
    print([m.headerData(i, 1) for i in range(m.columnCount())])
    for i in range(m.rowCount()): print("  ", [m.data(m.index(i, j)) for j in range(m.columnCount())])
for me in ("CA", "F1"):
    if w.metric_combo.findText(me) >= 0: metrica(w, me); f.espera(); print(me); franja(w)
f.lienzo("e7_flujo"); metrica(w, "Area under ROC curve"); f.espera(); w.export_report(CAP + "/informe.pdf"); f.espera(); os._exit(0)
