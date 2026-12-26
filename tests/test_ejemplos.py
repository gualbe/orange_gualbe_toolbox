# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_toolbox. See the LICENSE and NOTICE files for details.

"""Los workflows de Help → Example Workflows, abiertos con los widgets de verdad.

La primera parte vale para cualquier add-on del grupo; ``comprueba_contenido`` contrasta
lo que dicen las notas de estos ejemplos con lo que calculan.
"""
import filecmp
import json
import os
import shutil
import sys
import tempfile
from xml.etree import ElementTree

ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets")
if not os.path.isdir(ASSETS):
    print("SALTADO: necesita assets/, que está en el repositorio y no en el sdist")
    sys.exit(0)
sys.path.insert(0, ASSETS)

import ejemplos_lienzo as lienzo  # noqa: E402  (antes que nada de Orange)
from generar_ejemplos import EJEMPLOS, VINO  # noqa: E402

from orangecanvas.preview.scanner import preview_parse, scheme_svg_thumbnail  # noqa: E402
from orangecanvas.registry import set_global_registry  # noqa: E402

def prepara_datasets():
    """El ejemplo 5 sin Internet: el dataset, ya en la caché; GitHub, inaccesible."""
    from orangecontrib.orange_gualbe_toolbox.widgets import owgualbedatasets as gds
    motor = gds.engine
    cache = motor.Cache(gds.OWGualbeDatasets.cache_folder)
    gds.OWGualbeDatasets.server = motor.Server("http://127.0.0.1:9/", "http://127.0.0.1:9/",
                                               motor.GITHUB.web)
    csv, libro = (f.blob for f in motor.stored_catalog(cache).datasets[VINO].files)
    datos = os.path.join(os.path.dirname(os.path.abspath(__file__)), "datos")
    os.makedirs(os.path.dirname(cache.file_path(csv)))
    shutil.copyfile(os.path.join(datos, "wine.csv"), cache.file_path(csv))
    with open(os.path.join(datos, "wine.ficha.json"), encoding="utf-8") as ficha:
        cache.write_json(f"index/{libro.sha}.ficha.json", json.load(ficha))
    return motor.git_sha(cache.file_path(csv)) == csv.sha


MAXIMO = 15         # segundos para abrir cada uno, con margen para un ordenador ocupado
fallos = 0


def check(bien, texto):
    global fallos
    print("  ✔" if bien else "  FAIL", texto, flush=True)
    fallos += not bien


def enviado(esquema, de, a):
    """Lo que un nodo recibe de otro."""
    (valor,) = [v for enlace in esquema.links
                if (enlace.source_node.title, enlace.sink_node.title) == (de, a)
                for v in esquema.signal_manager.link_contents(enlace).values()]
    return valor


def nodo(esquema, titulo):
    (n,) = [n for n in esquema.nodes if n.title == titulo]
    return esquema.widget_for_node(n)


check(prepara_datasets(), "la copia del dataset es la del catálogo")
# ------------------------------------------------------- común a los add-ons
set_global_registry(lienzo.REGISTRO)
ficheros = sorted(f for f in os.listdir(lienzo.CARPETA) if f.endswith(".ows"))
check(len(ficheros) >= 3, f"hay al menos tres ejemplos ({len(ficheros)})")
check(ficheros == sorted(e["fichero"] for e in EJEMPLOS), "son los del generador")
usados, titulos, abiertos = set(), set(), {}
for ejemplo in EJEMPLOS:
    print(ejemplo["fichero"])
    ruta = os.path.join(lienzo.CARPETA, ejemplo["fichero"])
    arbol = ElementTree.parse(ruta)
    titulo, descripcion, _ = preview_parse(ruta)
    check(titulo == ejemplo["titulo"] and descripcion == ejemplo["descripcion"],
          "título y descripción")
    titulos.add(titulo)
    check(len(arbol.findall(".//annotations/text")) == len(ejemplo["notas"]) > 0, "notas")
    miniatura = scheme_svg_thumbnail(ruta)
    check(miniatura.count("<path") > len(ejemplo["nodos"]), "Orange le genera la miniatura")
    personales = lienzo.rutas_personales(ruta)
    check(not personales, f"sin rutas personales {personales or ''}")

    esquema, errores, segundos = lienzo.abre(ruta)
    check(not errores, f"se carga entero {errores or ''}")
    check((len(esquema.nodes), len(esquema.links))
          == (len(ejemplo["nodos"]), len(ejemplo["enlaces"])), "están los nodos y los enlaces")
    check(all(e.enabled for e in esquema.links), "enlaces activos")
    problemas = lienzo.revisa(esquema, ejemplo.get("avisos", ()), ejemplo.get("vacios", ()))
    check(not problemas, f"salidas con datos y sin errores {problemas or ''}")
    faltan = {n.title: lienzo.ajustes_que_faltan(esquema).get(n.title)
              for n in esquema.nodes if lienzo.es_propio(n)}
    check(not any(faltan.values()), f"fija todos los ajustes del add-on {faltan if any(faltan.values()) else ''}")
    check(segundos < MAXIMO, f"se abre en {segundos:.1f} s")
    enviados = [id(v) for e in esquema.links
                for v in esquema.signal_manager.link_contents(e).values()]
    lienzo.espera(esquema, calma=1)
    check(enviados == [id(v) for e in esquema.links
                       for v in esquema.signal_manager.link_contents(e).values()],
          "al dar por abierto el flujo ya había acabado todo el cálculo")
    usados |= {n.description.qualified_name for n in esquema.nodes if lienzo.es_propio(n)}
    abiertos[ejemplo["fichero"]] = esquema
propios = {w.qualified_name for w in lienzo.REGISTRO.widgets()
           if w.qualified_name.startswith(f"orangecontrib.{lienzo.PAQUETE}.")}
check(usados == propios, f"entre todos usan todos los widgets {propios - usados or ''}")
check(len(titulos) == len(EJEMPLOS), "títulos distintos")


# ---------------------------------------------------------- lo de este add-on
MANUAL = os.path.join(lienzo.REPO, "manual", "datos")


def comprueba_carpeta_movida():
    print("En otra carpeta, con los datos al lado")
    if not os.path.isdir(MANUAL):
        print("  SALTADO: comparar los datos con los del manual necesita manual/, que está en el repositorio")
    for f in sorted(os.listdir(MANUAL)) if os.path.isdir(MANUAL) else ():
        if not f.startswith("."):
            check(filecmp.cmp(os.path.join(MANUAL, f), os.path.join(lienzo.CARPETA, f), shallow=False),
                  f"{f} es el del manual")
    with tempfile.TemporaryDirectory(prefix="movidos ñ ") as carpeta:
        for f in os.listdir(lienzo.CARPETA):
            if f.endswith((".ows", ".csv", ".xlsx")):
                shutil.copy(os.path.join(lienzo.CARPETA, f), carpeta)
        for e in EJEMPLOS:
            esquema, errores, _ = lienzo.abre(os.path.join(carpeta, e["fichero"]))
            problemas = errores + lienzo.revisa(esquema, e.get("avisos", ()))
            rutas = [esquema.widget_for_node(n).last_path() for n in esquema.nodes
                     if n.description.qualified_name.endswith(".OWFileImport")]
            importa = any(clase == "OWFileImport" for clase, *_ in e["nodos"].values())
            check(not problemas and bool(rutas) == importa and all(
                os.path.dirname(os.path.realpath(r)) == os.path.realpath(carpeta) for r in rutas),
                f"{e['fichero']} lee los datos de su carpeta {problemas or ''}")
            lienzo.cierra(esquema)


def tabla_de(w):
    """La tabla de puntuaciones de Test & Score Pro, por modelo y métrica."""
    m = w.scores_model
    from AnyQt.QtCore import Qt
    columnas = [m.headerData(j, Qt.Orientation.Horizontal, Qt.ItemDataRole.DisplayRole)
                for j in range(m.columnCount())]
    return {m.data(m.index(i, 0)): dict(zip(columnas, (
        m.data(m.index(i, j)) for j in range(m.columnCount())))) for i in range(m.rowCount())}


def comprueba_contenido():
    from orangecontrib.orange_gualbe_toolbox.widgets import _fileimport as fi
    importar, nomograma, smote, serie, vinos = (abiertos[e["fichero"]] for e in EJEMPLOS)

    print("Lo que dicen las notas: 1")
    clientes = nodo(importar, "Clientes")
    opciones = clientes._options_from_controls()
    check(opciones.skip_rows == 2 and "s/d" in opciones.na_values, "salta dos líneas y conoce «s/d»")
    check(all(getattr(opciones, k) == fi.AUTO for k in ("format", "encoding", "delimiter", "decimal")),
          "lo demás lo detecta solo")
    tabla = enviado(importar, "Clientes", "Data Table Pro")
    cuota = tabla.get_column("cuota")
    check(len(tabla) == 400 and tabla.domain["cuota"].is_continuous and cuota.min() > 19
          and "antigüedad_meses" in tabla.domain, "400 clientes, comas decimales y tildes")
    ventas = nodo(importar, "Ventas")
    hojas = [ventas.sheet_combo.itemText(i) for i in range(ventas.sheet_combo.count())]
    check(hojas[1] == ventas.sheet_combo.currentText() == "Ventas 2025", f"segunda hoja de {hojas}")
    zonas = enviado(importar, "Ventas", "Data Table Pro")
    check([list(map(str, (f["zona"] for f in zonas))).count(z) for z in ("Norte", "Centro", "Sur")]
          == [8, 8, 8], "la zona se repite en todas sus filas")
    antes, despues = (nodo(importar, t) for t in ("Ciudades sin limpiar", "Ciudades limpias"))
    check(antes.var.name == despues.var.name == "ciudad", "las dos gráficas son de la ciudad")
    check([len({str(f["ciudad"]) for f in g.data}) for g in (antes, despues)] == [12, 5],
          "12 ciudades antes y 5 después")
    pro = nodo(importar, "Data Table Pro")
    check([pro.tabs.tabText(i) for i in range(pro.tabs.count())] == ["Clientes ✎", "Ventas"]
          and pro.tabs.currentIndex() == 0, "una pestaña por archivo, con lápiz en Clientes, abierta")
    pro.tabs.setCurrentIndex(1)
    lienzo.espera(importar)
    check(len(enviado(importar, "Data Table Pro", "Ciudades limpias")) == 24, "sale la pestaña abierta")

    print("2")
    w = nodo(nomograma, "Nomogram Pro")
    dominio = enviado(nomograma, "Clientes", "Nomogram Pro").domain
    check("ciudad" not in dominio, "la ciudad se omite")
    check(w.analysis.mode == "exact" and w.target_class_name == "Sí", "exacto y para la clase Sí")
    atributos = {v.name: i for i, v in enumerate(w.analysis.domain.attributes)}

    def riesgo(**valores):
        for nombre, valor in valores.items():
            i = atributos[nombre]
            var = w.analysis.domain.attributes[i]
            w.values[i] = float(var.values.index(valor) if var.is_discrete else valor)
        w._values_changed(True)
        lienzo.espera(nomograma)
        return round(100 * w.real[1])

    valores = {k: w.values[i] for k, i in atributos.items()}
    check((valores["antigüedad_meses"], valores["llamadas_soporte"]) == (3, 4)
          and w.analysis.domain["contrato"].values[int(valores["contrato"])] == "Mensual",
          "3 meses, contrato mensual y 4 llamadas")
    filas = [f for f in enviado(nomograma, "Nomogram Pro", "Contribuciones") if str(f["Mostrado"]) == "sí"]
    check(str(max(filas, key=lambda f: f[1])["Atributo"]) == "llamadas_soporte"
          and "log-odds" in filas[0].domain.attributes[1].name, "lo que más empuja son las llamadas")
    cifras = [riesgo(), riesgo(llamadas_soporte=1), riesgo(contrato="Dos años")]
    check(cifras == [76, 41, 8], f"riesgos {cifras}")

    print("3")
    apartadas = {i for t in ("Con SMOTE", "Sin SMOTE") for i in nodo(smote, t).test_data.ids}
    muestra = enviado(smote, "Apartar el 30 %", "Rellenar huecos")
    todas = enviado(smote, "Clientes", "Apartar el 30 %")
    check(len(apartadas) == 120 and not apartadas & set(muestra.ids)
          and apartadas <= set(todas.ids), "se apartan 120 clientes reales, los mismos para los dos")
    sinteticas = enviado(smote, "SMOTE", "Con SMOTE")
    check(set(muestra.ids) <= set(sinteticas.ids) and not apartadas & set(sinteticas.ids),
          "SMOTE no ve los apartados")
    cuenta = [[list(map(str, t.get_column("abandono").astype(int))).count(str(k)) for k in (0, 1)]
              for t in (muestra, sinteticas)]
    check(cuenta == [[224, 56], [224, 224]], f"de 56 bajas a 224 {cuenta}")
    real = nodo(smote, "Sin SMOTE").test_data
    check(int(real.get_column("abandono").sum()) == 24 and real.domain.class_var.values[1] == "Sí",
          "24 bajas entre los apartados")
    puntos = {}
    for t in ("Con SMOTE", "Sin SMOTE"):
        w = nodo(smote, t)
        check((w.resampling, w.class_selection, w.comparison_metric) == (w.ON_TEST, "Sí", "Recall"),
              f"{t}: Recall de Sí, sobre datos de test")
        puntos[t] = tabla_de(w)["Logistic Regression"]
    check([puntos[t]["Recall"] for t in ("Sin SMOTE", "Con SMOTE")] == ["0.125", "0.500"],
          "detecta 3 y 12 de 24")
    check([puntos[t]["CA"] for t in ("Sin SMOTE", "Con SMOTE")] == ["0.767", "0.725"], "aciertos")

    print("4")
    w = nodo(serie, "Test & Score Pro")
    datos = enviado(serie, "Pasajeros aéreos", "Test & Score Pro")
    y = [v.name for v in datos.domain.class_vars]
    check(y == ["pasajeros t+1", "pasajeros t+2", "pasajeros t+3"], "tres objetivos")
    plan = w._window_plan_used()
    check(len(plan.iterations) == 5 and all(i.n_test == 12 for i in plan.iterations),
          "5 iteraciones de 12 meses")
    check(all(i.test_lo - i.train_hi == 2 for i in plan.iterations),
          "con 2 meses de hueco: ningún objetivo del entrenamiento es posterior al primer mes de prueba")
    rmse = {}
    for f in enviado(serie, "Test & Score Pro", "Error por horizonte"):
        rmse.setdefault(str(f["Modelo"]), []).append(float(f["RMSE"]))
    check(all(len(v) == 3 for v in rmse.values()) and all(19 < v < 22 for v in rmse["Linear Regression"])
          and all(45 < v < 55 for v in rmse["Random Forest"]), f"errores {rmse}")
    for k in range(3):
        w.horizon_combo.setCurrentIndex(k)
        w._horizon_target_chosen(k)
        lienzo.espera(serie)
        texto = w.banner.text()
        check("Supera con evidencia (Diebold-Mariano" in texto and "Random Forest" in texto
              and "Constant" in texto and "No se puede" not in texto, f"{y[k]}: supera a los otros dos")

    print("5")
    tabla = enviado(vinos, "Gualbe Datasets", "Tres variedades")
    check(len(tabla) == 178 and len(tabla.domain.class_var.values) == 3
          and tabla.domain.class_var.name == "Wine", "178 vinos de tres variedades")
    modelo = nodo(vinos, "Qué los distingue").ranksView.model()
    check({modelo.index(i, 0).data() for i in (0, 1)} == {"Flavanoids", "Proline"},
          "los dos atributos que más separan")
    grafico = nodo(vinos, "Tres variedades")
    check((grafico.attr_x.name, grafico.attr_y.name) == ("Flavanoids", "Proline"), "ejes")


comprueba_carpeta_movida()
comprueba_contenido()
print("OK" if not fallos else f"FAIL: {fallos}", flush=True)
lienzo.termina(1 if fallos else 0)
