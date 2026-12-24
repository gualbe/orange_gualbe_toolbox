# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_toolbox. See the LICENSE and NOTICE files for details.

"""Genera los workflows de ejemplo de Help → Example Workflows.

Uso, con el Python de Orange.app (3.40; con la 3.41 no valdrían para la anterior):
    python assets/generar_ejemplos.py [--imagenes CARPETA]

``--imagenes`` guarda además una captura del lienzo de cada uno (en macOS, con
``QT_QPA_PLATFORM=cocoa`` para que salga con la letra del sistema).

Los datos de ``tutorials/`` son copias de los de ``manual/datos/``. El ejemplo 5 los baja de
GitHub: hace falta conexión, y deja en ``tests/datos/`` una copia para probarlo sin ella.
"""
import json
import os
import shutil
import sys

from ejemplos_lienzo import REPO, RecentPath, abre, dibuja, genera, temporal, termina

from orangecontrib.orange_gualbe_toolbox.widgets import owgualbedatasets  # noqa: E402

# Las descargas, aparte de las del usuario.
owgualbedatasets.OWGualbeDatasets.cache_folder = temporal()

IMPORTAR, TABLA, COMPARAR = "OWFileImport", "OWDataTablePro", "OWTestScorePro"
# Preprocess y no Impute, que también sustituiría la clase: ya no sería la de los datos de prueba
IMPUTAR = {"storedsettings": {"name": "", "preprocessors": [
    ("orange.preprocess.impute", {"method": 2})]}}          # media o valor más frecuente
BOSQUE = {"use_random_state": True}
SOBRE_TEST, VENTANA = 5, 6                                  # muestreos de Test & Score Pro
# Hueco de 2 meses: el objetivo a tres meses de la última fila de entrenamiento ya se conoce
# cuando empieza la prueba. Sin él, el modelo aprendería de meses que aún no han llegado.
VENTANA_DE_12_MESES = dict(resampling=VENTANA, window_unit=1, window_time_unit=5, window_test=12,
                           window_gap=2, window_step_same=True,
                           comparison_metric="RMSE")


def importar(fichero, columnas=None, **opciones):
    """Ajustes de File Import Pro para un fichero que va junto al .ows."""
    return dict(source_kind=0, recent_paths=[RecentPath("", "basedir", fichero)],
                source_configs={fichero: {"options": opciones, "columns": columnas or {}}})


def clientes(**columnas):
    """clientes_telecom.csv: dos líneas de título antes de la cabecera y «s/d» si falta el dato."""
    return importar("clientes_telecom.csv", skip_rows=2, na_values="?, NA, N/A, s/d",
                    columnas={"alta": {"role": "meta"}, "abandono": {"role": "class"}, **columnas})


def limpia_ciudades(w):
    """Las cinco ciudades mal escritas, con Buscar y reemplazar."""
    pagina = w.current_page()
    pagina.view.selectColumn([c.name for c in pagina.state.columns].index("ciudad"))
    w.find_scope_combo.setCurrentIndex(1)       # columnas seleccionadas
    w.find_scope = 1
    for buscar, poner, regex in (("^sev.*la$", "Sevilla", True), ("^granada$", "Granada", True),
                                 ("Malaga", "Málaga", False), ("Cadiz", "Cádiz", False),
                                 ("Cordoba", "Córdoba", False)):
        w.regex_check.setChecked(regex)
        w.find_edit.setText(buscar)
        w.replace_edit.setText(poner)
        w.find_all()
        w.replace_all()
    w.regex_check.setChecked(False)
    w.find_scope = 0


def elige_ciudad(w):
    w.var = w.data.domain["ciudad"]


VINO = "ciencia_de_datos/04_clasificacion_ciencias_naturales/wine/wine"


def carga_vino(w):
    w.go_to(["folder", VINO.rsplit("/", 2)[0]])
    w.show_dataset(w.catalog.datasets[VINO])
    w.load_shown()


def separa_vinos(w):
    dominio = w.data.domain
    w.set_attr((dominio["Flavanoids"], dominio["Proline"]))


def mide_abandonos(w):
    """Recall de la clase «Sí»: qué parte de los abandonos detecta."""
    w._target_chosen(w.target_combo.findText("Sí"))


EJEMPLOS = [
    dict(
        fichero="1-importar-y-limpiar.ows",
        titulo="Toolbox Gualbe 1: importar un CSV difícil y limpiarlo",
        descripcion="File Import Pro lee un CSV con líneas de título y comas decimales, y un Excel "
                    "con varias hojas; Data Table Pro los muestra juntos y corrige las ciudades mal "
                    "escritas.",
        nodos={
            "clientes": (IMPORTAR, "Clientes", (100, 170), clientes()),
            "ventas": (IMPORTAR, "Ventas", (100, 300),
                       importar("ventas.xlsx", {"tienda": {"type": "categorical"}},
                                sheet="Ventas 2025")),
            "tabla": (TABLA, None, (320, 235), {}),
            "antes": ("OWDistributions", "Ciudades sin limpiar", (540, 130), {}),
            "despues": ("OWDistributions", "Ciudades limpias", (540, 270), {}),
        },
        enlaces=[("clientes", "Data", "tabla", "Data"),
                 ("ventas", "Data", "tabla", "Data"),
                 ("clientes", "Data", "antes", "Data"),
                 ("tabla", "Data", "despues", "Data")],
        prepara={"tabla": limpia_ciudades, "antes": elige_ciudad, "despues": elige_ciudad},
        avisos=["celdas combinadas"],
        notas=[(60, 20, 250, 110,
                "Abre Clientes y despliega Importación avanzada: salta las dos líneas de título "
                "y toma «s/d» por un dato que falta. Lo demás lo detecta solo."),
               (60, 370, 280, 110,
                "Ventas lee la segunda hoja de un Excel. Su aviso amarillo solo informa: ha "
                "repetido la zona en las filas de cada celda combinada."),
               (350, 20, 390, 70,
                "Compara las dos gráficas: hay cinco ciudades, pero mal escritas parecen 12."),
               (385, 370, 370, 130,
                "Abre Data Table Pro: hay una pestaña por archivo. Un lápiz marca la que tiene "
                "cambios, que se guardan con el flujo. Por Data sale la pestaña abierta: vuelve "
                "a Clientes para ver las ciudades.")]),
    dict(
        fichero="2-explicar-un-modelo.ows",
        titulo="Toolbox Gualbe 2: por qué se marcharía este cliente",
        descripcion="Nomogram Pro explica una regresión logística que predice qué clientes de una "
                    "compañía telefónica (datos ficticios) se dan de baja.",
        nodos={
            "clientes": (IMPORTAR, "Clientes", (100, 200),
                         clientes(ciudad={"role": "skip"})),
            "modelo": ("OWLogisticRegression", None, (290, 120), {}),
            "nomograma": ("OWNomogramPro", None, (480, 200), dict(
                target_class_name="Sí", n_attributes=7,
                saved_values={"contrato": "Mensual", "antigüedad_meses": 3.0,
                              "llamadas_soporte": 4.0})),
            "motivos": ("OWTable", "Contribuciones", (670, 200), {}),
        },
        enlaces=[("clientes", "Data", "modelo", "Data"),
                 ("clientes", "Data", "nomograma", "Data"),
                 ("modelo", "Model", "nomograma", "Model"),
                 ("nomograma", "Contributions", "motivos", "Data")],
        notas=[(60, 20, 330, 90,
                "Clientes ficticios de una compañía telefónica. La ciudad se omite al importar, "
                "porque aún está sin limpiar (ejemplo 1)."),
               (430, 20, 340, 110,
                "Abre Nomogram Pro: cada dato suma puntos. Con 3 meses de antigüedad, contrato "
                "mensual y 4 llamadas a soporte, el riesgo de baja es del 76\u00a0%."),
               (60, 290, 330, 90,
                "Arrastra llamadas_soporte de 4 a 1: el riesgo baja al 41\u00a0%. Con contrato de dos "
                "años, además, al 8\u00a0%."),
               (430, 290, 340, 110,
                "Contribuciones dice cuánto empuja cada dato: lo que más, las llamadas. Explica el "
                "modelo; no demuestra la causa.")]),
    dict(
        fichero="3-smote-sin-trampas.ows",
        titulo="Toolbox Gualbe 3: SMOTE solo en el entrenamiento",
        descripcion="Compara el mismo modelo entrenado con y sin SMOTE, midiendo siempre con "
                    "clientes reales que no ha visto.",
        nodos={
            "clientes": (IMPORTAR, "Clientes", (80, 250), clientes(ciudad={"role": "skip"})),
            "reparto": ("OWDataSampler", "Apartar el 30 %", (230, 250),
                        dict(sampling_type=0, sampleSizePercentage=70, use_seed=True,
                             stratify=True)),
            "huecos": ("OWPreprocess", "Rellenar huecos", (400, 110), IMPUTAR),
            "smote": ("OWSmote", None, (570, 110), {}),
            "logistica": ("OWLogisticRegression", None, (570, 410), {}),
            "con": (COMPARAR, "Con SMOTE", (760, 180),
                    dict(resampling=SOBRE_TEST, comparison_metric="Recall")),
            "sin": (COMPARAR, "Sin SMOTE", (760, 340),
                    dict(resampling=SOBRE_TEST, comparison_metric="Recall")),
        },
        enlaces=[("clientes", "Data", "reparto", "Data"),
                 ("reparto", "Data Sample", "huecos", "Data"),
                 ("huecos", "Preprocessed Data", "smote", "Data"),
                 ("smote", "Data", "con", "Data"),
                 ("reparto", "Data Sample", "sin", "Data"),
                 ("reparto", "Remaining Data", "con", "Test Data"),
                 ("reparto", "Remaining Data", "sin", "Test Data"),
                 ("logistica", "Learner", "con", "Learner"),
                 ("logistica", "Learner", "sin", "Learner")],
        prepara={"con": mide_abandonos, "sin": mide_abandonos},
        notas=[(40, 20, 290, 130,
                "Primero se aparta el 30\u00a0% de los clientes, todos reales. SMOTE solo ve el resto: "
                "si creara filas a partir de todos, el resultado saldría inflado."),
               (640, 20, 270, 110,
                "SMOTE iguala las clases del entrenamiento: de 56 bajas pasa a 224, tantas como "
                "clientes que siguen."),
               (40, 350, 400, 130,
                "Abre los dos Test & Score Pro y compara Recall, la parte de las bajas que se "
                "detecta. La regresión logística pasa de 3 a 12 de las 24. A cambio hay más "
                "falsas alarmas: los aciertos (CA) bajan de 0,767 a 0,725."),
               (640, 440, 270, 90,
                "Son solo 24 bajas y un único reparto: toma las cifras como orientación.")]),
    dict(
        fichero="4-predecir-el-futuro.ows",
        titulo="Toolbox Gualbe 4: predecir el futuro sin hacer trampas",
        descripcion="Test & Score Pro compara tres modelos que predicen los pasajeros aéreos a uno, "
                    "dos y tres meses vista, entrenando siempre con el pasado.",
        nodos={
            "serie": (IMPORTAR, "Pasajeros aéreos", (100, 200), importar(
                "pasajeros_aereos.csv",
                {"mes": {"role": "meta"},
                 **{f"pasajeros t+{k}": {"role": "class"} for k in (1, 2, 3)}})),
            "lineal": ("OWLinearRegression", None, (290, 290), {}),
            "bosque": ("OWRandomForest", None, (290, 390), BOSQUE),
            "media": ("OWConstant", None, (290, 490), {}),
            "nota": (COMPARAR, None, (480, 200), VENTANA_DE_12_MESES),
            "errores": ("OWTable", "Error por horizonte", (670, 200), {}),
        },
        enlaces=[("serie", "Data", "nota", "Data"),
                 ("lineal", "Learner", "nota", "Learner"),
                 ("bosque", "Learner", "nota", "Learner"),
                 ("media", "Learner", "nota", "Learner"),
                 ("nota", "Horizon Scores", "errores", "Data")],
        avisos=["Diebold-Mariano es el test principal"],
        notas=[(40, 20, 330, 110,
                "Cada fila es un mes: los pasajeros de ese mes y de otros anteriores y, como "
                "objetivos, los de uno, dos y tres meses después."),
               (400, 20, 360, 130,
                "Abre Test & Score Pro, pestaña Ventanas: entrena con el pasado, predice los 12 "
                "meses siguientes y repite, 5 veces. El hueco de 2 meses evita que aprenda de "
                "datos que entonces aún no se conocerían."),
               (400, 300, 360, 130,
                "Mira RMSE en Error por horizonte: la regresión lineal falla en unos 20.000 "
                "pasajeros a cualquier plazo y el bosque, en unos 50.000. La serie crece y el "
                "bosque no pasa de lo que ya ha visto."),
               (400, 430, 360, 90,
                "El aviso amarillo recuerda qué test vale con series: Diebold-Mariano. Según él, "
                "la regresión lineal supera a los otros dos modelos.")]),
    dict(
        fichero="5-datasets-de-github.ows",
        titulo="Toolbox Gualbe 5: empezar con un dataset de GitHub",
        descripcion="Gualbe Datasets carga un dataset del repositorio gualbe/datasets, con sus "
                    "tipos y roles ya puestos. Necesita conexión a Internet la primera vez.",
        nodos={
            "vinos": ("OWGualbeDatasets", None, (110, 220), {}),
            "orden": ("OWRank", "Qué los distingue", (330, 140), {}),
            "puntos": ("OWScatterPlot", "Tres variedades", (330, 300), {}),
        },
        enlaces=[("vinos", "Data", "orden", "Data"),
                 ("vinos", "Data", "puntos", "Data")],
        prepara={"vinos": carga_vino, "puntos": separa_vinos},
        notas=[(40, 20, 330, 90,
                "178 vinos italianos de tres variedades de uva, bajados de GitHub. La clase y los "
                "tipos salen de la ficha del dataset."),
               (440, 90, 330, 90,
                "Qué los distingue ordena los atributos: los que más separan las variedades son "
                "Flavanoids y Proline."),
               (440, 250, 330, 90,
                "Tres variedades dibuja esos dos: cada variedad ocupa su zona, aunque se "
                "mezclan un poco."),
               (40, 390, 730, 90,
                "Abre Gualbe Datasets y elige otro. Un clic lo enseña sin cambiar nada; doble clic o "
                "Cargar lo envía a los otros dos widgets. Prueba también en Categorías → Conjuntos "
                "de imágenes.")]),
]


def guarda_muestra():
    """El dataset del ejemplo 5 y su ficha, para que tests/test_ejemplos.py no necesite red."""
    motor = owgualbedatasets.engine
    cache = motor.Cache(owgualbedatasets.OWGualbeDatasets.cache_folder)
    dataset = motor.stored_catalog(cache).datasets[VINO]
    destino = os.path.join(REPO, "tests", "datos")
    os.makedirs(destino, exist_ok=True)
    shutil.copyfile(cache.file_path(dataset.files[0].blob), os.path.join(destino, "wine.csv"))
    ficha = cache.read_json(f"index/{dataset.files[1].blob.sha}.ficha.json")
    with open(os.path.join(destino, "wine.ficha.json"), "w", encoding="utf-8") as salida:
        json.dump(ficha, salida, ensure_ascii=False, indent=1)


def main():
    imagenes = sys.argv[sys.argv.index("--imagenes") + 1] if "--imagenes" in sys.argv else None
    for ejemplo in EJEMPLOS:
        ruta = genera(ejemplo)
        print(os.path.basename(ruta), os.path.getsize(ruta), "bytes")
        if imagenes:
            esquema, _, segundos = abre(ruta)
            dibuja(esquema, os.path.join(imagenes, ejemplo["fichero"][:-4] + ".png"))
            print(f"  abierto en {segundos:.1f} s")
    guarda_muestra()
    termina()


if __name__ == "__main__":
    main()
