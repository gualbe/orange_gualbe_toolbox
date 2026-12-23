# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_toolbox. See the LICENSE and NOTICE files for details.
"""Datos de los ejercicios: clientes y ventas ficticios (semilla fija) y la serie clásica de pasajeros aéreos.

Uso: crear_datos.py <carpeta>. La serie sale del add-on Timeseries de Orange.
"""
import csv, datetime as dt, os, sys
import numpy as np
rng = np.random.default_rng(2026)
OUT = sys.argv[1]
n = 400
nombres = "Ana Luis Marta Pedro Lucía Javier Carmen Diego Elena Raúl Sofía Andrés Irene Óscar Nuria Iván Begoña Tomás Inés Álvaro".split()
apellidos = "García López Martín Sánchez Romero Muñoz Núñez Ibáñez Vázquez Castaño Peña Jiménez Gómez Ortiz Molina Suárez".split()
ciudades = ["Sevilla", "Málaga", "Cádiz", "Córdoba", "Granada"]
sucias = {"Sevilla": ["sevilla", "SEVILLA", "Sevlla"], "Málaga": ["Malaga"], "Cádiz": ["Cadiz"], "Córdoba": ["Cordoba"], "Granada": ["granada"]}
antig = np.clip(rng.gamma(2.0, 14, n), 1, 84).round().astype(int)
contrato = np.where(antig < 12, rng.choice(["Mensual", "Anual"], n, p=[.75, .25]),
                    rng.choice(["Mensual", "Anual", "Dos años"], n, p=[.35, .4, .25]))
cuota = (rng.choice([19.9, 24.9, 29.9, 39.9, 49.9], n, p=[.2, .25, .25, .2, .1]) + rng.choice([0, 2.5, 5], n, p=[.6, .25, .15]))
llamadas = rng.poisson(1.6, n)
consumo = np.clip(rng.normal(22, 9, n), 0.5, None).round(1)
digital = rng.choice(["Sí", "No"], n, p=[.65, .35])
z = (-2.3 - 0.045 * antig + 1.5 * (contrato == "Mensual") - 0.7 * (contrato == "Dos años")
     + 0.05 * (cuota - 30) + 0.62 * llamadas - 0.03 * (consumo - 22))
abandono = np.where(rng.random(n) < 1 / (1 + np.exp(-z)), "Sí", "No")
corte = dt.date(2026, 9, 30)
filas = []
for i in range(n):
    c = rng.choice(ciudades, p=[.35, .25, .15, .15, .1])
    if rng.random() < .12:
        c = rng.choice(sucias[c])
    m = corte.year * 12 + corte.month - 1 - antig[i]
    alta = dt.date(m // 12, m % 12 + 1, int(rng.integers(1, 29)))
    filas.append([f"C{i + 1:04d}", f"{rng.choice(apellidos)}, {rng.choice(nombres)}", c, alta.strftime("%d/%m/%Y"), int(antig[i]),
                  contrato[i], f"{cuota[i]:.2f}".replace(".", ","), int(llamadas[i]),
                  "s/d" if rng.random() < .04 else f"{consumo[i]:.1f}".replace(".", ","), digital[i], abandono[i]])
with open(f"{OUT}/clientes_telecom.csv", "w", encoding="cp1252", newline="") as f:
    f.write("Exportación del programa de clientes (datos ficticios)\r\nFecha de corte: 30/09/2026\r\n")
    w = csv.writer(f, delimiter=";")
    w.writerow("código nombre ciudad alta antigüedad_meses contrato cuota llamadas_soporte consumo_gb factura_digital abandono".split())
    w.writerows(filas)
print("abandono Sí:", (abandono == "Sí").sum(), "de", n)

import openpyxl
from openpyxl.styles import Font
wb = openpyxl.Workbook(); p = wb.active; p.title = "Léeme"
p["A1"] = "Ventas ficticias para el manual de Toolbox Gualbe"; p["A2"] = "Los datos están en la hoja «Ventas 2025»"
s = wb.create_sheet("Ventas 2025"); s.append(["zona", "trimestre", "tienda", "unidades", "importe", "último_pedido"])
fila = 2
for zona, base in (("Norte", 120), ("Centro", 180), ("Sur", 150)):
    ini = fila
    for t in range(1, 5):
        for tienda in (101, 102):
            u = int(base + rng.normal(0, 18) + 12 * t); imp = round(u * float(rng.uniform(9, 12)), 2)
            s.append([zona if fila == ini else None, f"T{t}", {"Norte": 0, "Centro": 100, "Sur": 200}[zona] + tienda, u, imp if not (zona == "Sur" and t == 2 and tienda == 102) else "#N/A",
                      dt.date(2025, 3 * t, int(rng.integers(1, 29)))]); fila += 1
    s.merge_cells(start_row=ini, end_row=fila - 1, start_column=1, end_column=1)
for c in s[1]: c.font = Font(bold=True)
wb.save(f"{OUT}/ventas.xlsx")

from orangecontrib.timeseries import Timeseries
ts = Timeseries.from_file("airpassengers"); y = ts.Y.ravel(); f = ts.get_column(ts.time_variable)
with open(f"{OUT}/pasajeros_aereos.csv", "w", encoding="utf-8", newline="") as h:
    w = csv.writer(h); lags = [0, 1, 2, 9, 10, 11]
    w.writerow(["mes"] + [f"pasajeros t-{k}" if k else "pasajeros t" for k in lags] + [f"pasajeros t+{k}" for k in (1, 2, 3)])
    for t in range(11, len(y) - 3):
        w.writerow([dt.datetime.fromtimestamp(f[t], dt.timezone.utc).strftime("%Y-%m-%d")] + [int(y[t - k]) for k in lags] + [int(y[t + k]) for k in (1, 2, 3)])
    print("pasajeros filas", len(range(11, len(y) - 3)), len(y))
