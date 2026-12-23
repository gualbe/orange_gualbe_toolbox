# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_toolbox. See the LICENSE and NOTICE files for details.
"""Ejercicio 6: evaluar con y sin SMOTE."""
from ts import *
f = Flujo(); P = {"File Import Pro": (60, 160), "Data Table Pro": (200, 160), "Impute": (340, 160), "Data Sampler": (480, 160), "SMOTE": (680, 20)}
for k, v in P.items(): f.nodo(k, v)
f.nodo("Logistic Regression", (680, 400)); f.nodo("Random Forest", (680, 500))
f.nodo("Test & Score Pro", (920, 60), "Con SMOTE"); f.nodo("Test & Score Pro", (920, 260), "Sin SMOTE")
for a, sa, b, sb in (("File Import Pro", "Data", "Data Table Pro", "Data"), ("Data Table Pro", "Data", "Impute", "Data"), ("Impute", "Data", "Data Sampler", "Data"),
    ("Data Sampler", "Data Sample", "SMOTE", "Data"), ("SMOTE", "Data", "Con SMOTE", "Data"), ("Data Sampler", "Remaining Data", "Con SMOTE", "Test Data"),
    ("Data Sampler", "Data Sample", "Sin SMOTE", "Data"), ("Data Sampler", "Remaining Data", "Sin SMOTE", "Test Data"),
    ("Logistic Regression", "Learner", "Con SMOTE", "Learner"), ("Logistic Regression", "Learner", "Sin SMOTE", "Learner"), ("Random Forest", "Learner", "Con SMOTE", "Learner"), ("Random Forest", "Learner", "Sin SMOTE", "Learner")): f.une(a, sa, b, sb)
for t in f.n: f.w(t)
rf(f); w = f.w("Impute"); print([k for k in dir(w) if "default" in k][:8])
clientes(f); limpia(f)
w.default_method_index = 2 if hasattr(w, "default_method_index") else 0; w.default_button_group.button(w.default_method_index).click(); f.espera()
print("impute", w.default_method_index, w.default_button_group.checkedButton().text())
ds = f.w("Data Sampler"); print({k: getattr(ds, k) for k in ("sampling_type", "sampleSizePercentage", "use_seed", "stratify")}); ds.controls.stratify.setChecked(True); ds.commit.now() if hasattr(ds.commit, "now") else ds.commit(); f.espera()
s = f.w("SMOTE"); print(mensajes(s), s.data_label.text(), limpio(s.algorithm_label.text()), s.chart.headline(), s._counts)
f.foto("SMOTE", "e6_smote", 980, 520)
for t in ("Sin SMOTE", "Con SMOTE"):
    w = f.w(t); w.controls.resampling.buttons[T.TEST_ON_TEST if hasattr(T, "TEST_ON_TEST") else 5].click(); f.espera()
    i = [w.target_combo.itemText(k) for k in range(w.target_combo.count())]; print(i)
    if "Sí" in i: w.target_combo.setCurrentIndex(i.index("Sí")); w._target_chosen(i.index("Sí"))
    metrica(w, "Recall"); f.espera(); print("==", t); franja(w); tabla(w); print(mensajes(w)); pinta(f, t, "Puntuaciones", "e6_" + ("con" if t[0] == "C" else "sin"), 1120, 560)
f.lienzo("e6_flujo"); s.strategy_index = 3; s.target_percent = 50; s._on_settings_changed(); f.espera(); print("SMOTE 50", s.chart.headline(), s._targets); tabla(f.w("Con SMOTE")); os._exit(0)
