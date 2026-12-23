# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_toolbox. See the LICENSE and NOTICE files for details.
"""Capítulo 7: caso práctico completo."""
from nm import *
f = Flujo(); 
for k, v in {"File Import Pro": (60, 150), "Data Table Pro": (190, 150), "Impute": (320, 150), "Logistic Regression": (530, 0), "Random Forest": (520, 270), "Naive Bayes": (520, 380), "Test & Score Pro": (750, 270), "Nomogram Pro": (750, 90)}.items(): f.nodo(k, v)
for a, sa, b, sb in (("File Import Pro", "Data", "Data Table Pro", "Data"), ("Data Table Pro", "Data", "Impute", "Data"), ("Impute", "Data", "Logistic Regression", "Data"), ("Logistic Regression", "Model", "Nomogram Pro", "Model"), ("Impute", "Data", "Nomogram Pro", "Data"),
  ("Impute", "Data", "Test & Score Pro", "Data"), ("Logistic Regression", "Learner", "Test & Score Pro", "Learner"), ("Random Forest", "Learner", "Test & Score Pro", "Learner"), ("Naive Bayes", "Learner", "Test & Score Pro", "Learner")): f.une(a, sa, b, sb)
for t in f.n: f.w(t)
rf(f); clientes(f); limpia(f); w = f.w("Impute"); w.default_button_group.button(2).click(); f.espera()
t = f.w("Test & Score Pro"); franja(t); tabla(t); print(mensajes(t)); pinta(f, "Test & Score Pro", "Puntuaciones", "e11_ts", 1180, 600)
n = f.w("Nomogram Pro"); print([k for k in n.__dict__ if "combo" in k]); estado(n); lee(n)
pon(n, contrato="Mensual", llamadas_soporte=4, **{"antigüedad_meses": 3}); f.espera(); lee(n); f.foto("Nomogram Pro", "e11_riesgo", 1280, 780)
pon(n, contrato="Dos años"); f.espera(); lee(n)
pon(n, contrato="Mensual", llamadas_soporte=1); f.espera(); lee(n)
pon(n, contrato="Dos años", llamadas_soporte=1); f.espera(); lee(n)
f.lienzo("e11_flujo"); os._exit(0)
