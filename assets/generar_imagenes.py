# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_toolbox. See the LICENSE and NOTICE files for details.

"""Regenera las capturas de los widgets con el Python de Orange.

Uso (desde cualquier carpeta):
    QT_QPA_PLATFORM=offscreen QT_SCALE_FACTOR=2 \
    /Applications/Orange.app/Contents/MacOS/python assets/generar_imagenes.py
"""
import os
import sys
import tempfile
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))

from AnyQt.QtWidgets import QApplication  # noqa: E402
import Orange  # noqa: E402
from Orange.data import Table  # noqa: E402

# El navegador de Qt se importa antes que la aplicación, como hace Orange.
from orangecontrib.orange_gualbe_toolbox.widgets import _gds_panel  # noqa: E402

app = QApplication(["orange"])
_gds_panel.BookPanel.view_class = _gds_panel.WebView

from orangecontrib.orange_gualbe_toolbox.widgets.owfileimport import OWFileImport  # noqa: E402
from orangecontrib.orange_gualbe_toolbox.widgets.owgualbedatasets import OWGualbeDatasets  # noqa: E402
from orangecontrib.orange_gualbe_toolbox.widgets.owsmote import OWSmote  # noqa: E402
from orangecontrib.orange_gualbe_toolbox.widgets.owtestscorepro import OWTestScorePro  # noqa: E402
from Orange.classification import (  # noqa: E402
    LogisticRegressionLearner, MajorityLearner, NaiveBayesLearner, RandomForestLearner, TreeLearner,
)


def esperar(widget):
    def pendiente(nombre):
        temporizador = getattr(widget, nombre, None)
        return temporizador is not None and temporizador.isActive()

    while widget.task is not None or pendiente("_after_preview") or pendiente("_after_task"):
        app.processEvents()
        time.sleep(0.01)
    app.processEvents()


def capturar(widget, nombre, ancho, alto):
    # Orange restaura la geometría guardada en show(): resize() va después.
    widget.resize(ancho, alto)
    app.processEvents()
    widget.grab().save(os.path.join(AQUI, nombre))
    widget.onDeleteWidget()


smote = OWSmote()
smote.show()
smote.k_neighbors = 3
smote.set_data(Table("zoo"))
esperar(smote)
capturar(smote, "captura_smote.png", 980, 600)

importar = OWFileImport()
importar.show()
importar.advanced_toggle.setChecked(False)
importar.recent_paths.clear()
importar.open_path(os.path.join(os.path.dirname(Orange.__file__), "datasets", "heart_disease.tab"))
esperar(importar)
capturar(importar, "captura_fileimport.png", 1040, 640)

# Baja de GitHub el conjunto de imágenes: hace falta conexión.
OWGualbeDatasets.cache_folder = tempfile.mkdtemp()
datasets = OWGualbeDatasets()
datasets.show()


def esperar_datasets():
    for _ in range(3):
        esperar(datasets)
        while any(t.task is not None for t in (datasets.preview_worker, datasets.catalog_worker,
                                                   datasets.book_worker)) \
                or datasets._restore_timer.isActive() or datasets._preview_timer.isActive():
            app.processEvents()
            time.sleep(0.01)


esperar_datasets()
senales = datasets.catalog.datasets["ciencia_de_datos/11_imagenes/traffic_signs/traffic_signs_imagenes.zip"]
datasets.go_to(["folder", "ciencia_de_datos/11_imagenes"])
datasets.show_dataset(senales)
datasets.load_shown()
esperar_datasets()
datasets.resize(1500, 800)
for _ in range(100):  # lo que tarda la página en pintarse
    app.processEvents()
    time.sleep(0.01)
capturar(datasets, "captura_gualbedatasets.png", 1500, 800)

pro = OWTestScorePro()
pro.show()
pro.set_train_data(Table("heart_disease"))
for posicion, modelo in enumerate((LogisticRegressionLearner(), RandomForestLearner(), NaiveBayesLearner(),
                                   TreeLearner(), MajorityLearner())):
    pro.insert_learner(posicion, modelo)
pro.handleNewSignals()
esperar(pro)
capturar(pro, "captura_testscorepro.png", 1120, 660)


# --------------------------------------------------- ventana deslizante ----
import numpy as np  # noqa: E402
from Orange.data import ContinuousVariable, Domain, TimeVariable  # noqa: E402
from Orange.regression import LinearRegressionLearner, MeanLearner, RandomForestRegressionLearner  # noqa: E402

from orangecontrib.orange_gualbe_toolbox.widgets import _tsp_plots as plots  # noqa: E402
from orangecontrib.orange_gualbe_toolbox.widgets import _tsp_window as tw  # noqa: E402


def pasajeros_multihorizonte(retardos=3, horizontes=3):
    """Pasajeros aéreos con retardos como atributos y y(t+1)…y(t+h) como objetivos."""
    from orangecontrib.timeseries import Timeseries
    serie = Timeseries.from_file("airpassengers")
    y = serie.Y.ravel()
    filas = range(retardos, len(y) - horizontes)
    X = np.array([[y[t - k] for k in range(retardos)] for t in filas])
    Y = np.array([[y[t + h] for h in range(1, horizontes + 1)] for t in filas])
    fecha = serie.time_variable
    dominio = Domain([ContinuousVariable(f"pasajeros t-{k}" if k else "pasajeros t") for k in range(retardos)],
                     [ContinuousVariable(f"pasajeros t+{h}") for h in range(1, horizontes + 1)], [fecha])
    tabla = Table.from_numpy(dominio, X, Y, metas=serie.get_column(fecha)[list(filas)][:, None])
    tabla.name = "Pasajeros aéreos"
    return tabla


ventana = OWTestScorePro()
ventana.show()
for nombre, valor in dict(resampling=OWTestScorePro.WINDOW, window_start_mode=tw.START_FIRST,
                          window_initial_mode=tw.INITIAL_PERCENT, window_initial_percent=50,
                          window_advance=tw.EXPANDING, window_unit=tw.UNIT_TIME, window_time_unit=5,
                          window_test=12, window_gap=0, window_step_same=True, window_end_mode=tw.END_ALL,
                          window_last=tw.LAST_DISCARD, window_min_train=10, window_max_iterations=200,
                          comparison_metric="RMSE", current_tab=1).items():
    setattr(ventana, nombre, valor)
ventana._sync_window_values()
ventana._sync_window_controls()
ventana.set_train_data(pasajeros_multihorizonte())
for posicion, modelo in enumerate((LinearRegressionLearner(), RandomForestRegressionLearner(random_state=0),
                                   MeanLearner())):
    ventana.insert_learner(posicion, modelo)
ventana.handleNewSignals()
esperar(ventana)
while ventana._window_timer.isActive() or ventana._debounce.isActive() or ventana.task is not None:
    app.processEvents()
    time.sleep(0.01)
ventana.tabs.setCurrentWidget(ventana.windows_page)
capturar_ventana = ventana
capturar_ventana.resize(1240, 900)
app.processEvents()
time.sleep(0.3)
app.processEvents()
ventana.chart_windows.redraw()
ventana.grab().save(os.path.join(AQUI, "captura_ventana.png"))
ventana.tabs.setCurrentWidget(ventana.chart_horizons)
app.processEvents()
time.sleep(0.3)
app.processEvents()
ventana.chart_horizons.redraw()
ventana.grab().save(os.path.join(AQUI, "captura_horizontes.png"))
ventana.onDeleteWidget()

# Dibujo de los dos modos de avance para la ayuda.
filas = Table.from_numpy(Domain([ContinuousVariable("x")], ContinuousVariable("y")),
                         np.arange(60.0)[:, None], np.arange(60.0))
from matplotlib.figure import Figure  # noqa: E402
from matplotlib.backends.backend_agg import FigureCanvasAgg  # noqa: E402
modos = (("Creciente: inicio fijo", tw.WindowSpec(initial_mode=tw.INITIAL_ROWS, initial_rows=24, test_size=8,
                                                     advance=tw.EXPANDING, min_train=1)),
         ("Deslizante: tamaño fijo", tw.WindowSpec(initial_mode=tw.INITIAL_ROWS, initial_rows=24, test_size=8,
                                                      advance=tw.ROLLING, min_train=1)),
         ("Con hueco de 3 y paso de 12", tw.WindowSpec(initial_mode=tw.INITIAL_ROWS, initial_rows=24, test_size=8,
                                                          gap=3, step=12, step_same=False, min_train=1)))
for nombre, especificacion in modos:
    figura = plots.windows_figure(tw.plan_windows(filas, especificacion), 4.2, 2.3, plots.LIGHT, title=False)
    figura.suptitle(nombre, fontsize=11, x=0.02, ha="left")
    ruta = os.path.join(AQUI, "ventana_" + nombre.split(":")[0].split(" ")[0].lower() + ".png")
    figura.savefig(ruta, dpi=150, facecolor="white")


# ------------------------------------------------------------ Data Table Pro ----
from types import SimpleNamespace  # noqa: E402

from orangecontrib.orange_gualbe_toolbox.widgets.owdatatablepro import OWDataTablePro  # noqa: E402

tabla = OWDataTablePro.__new__(OWDataTablePro, signal_manager=None, stored_settings={
    "auto_commit": True, "select_full_rows": True, "show_bars": True, "color_categories": True,
    "highlight_edits": True, "stored_changes": {}})
tabla.__init__()
tabla.show()
# Títulos como los daría el lienzo para tres nodos conectados.
tabla.__dict__["_OWBaseWidget__process_signal_input"] = [
    SimpleNamespace(channel=SimpleNamespace(name="Data"), link=SimpleNamespace(source_node=SimpleNamespace(title=t)))
    for t in ("Flores", "Pasajeros", "Vivienda")]
for posicion, nombre in enumerate(("iris", "titanic", "housing")):
    tabla.insert_data(posicion, Table(nombre))
tabla.handleNewSignals()
flores = tabla.pages[0]
flores.model.setData(flores.model.index(3, 1), "3,25")
flores.model.setData(flores.model.index(7, 0), "5,05")
flores.sort("petal length", False)
tabla.find_edit.setText("versicolor")
tabla.find_all()
tabla._sync_controls()
tabla.resize(1180, 760)
app.processEvents()
time.sleep(0.2)
app.processEvents()
tabla.grab().save(os.path.join(AQUI, "captura_datatablepro.png"))
tabla.onDeleteWidget()


# ------------------------------------------------------------ Nomogram Pro ----
from orangecontrib.orange_gualbe_toolbox.widgets.ownomogrampro import OWNomogramPro  # noqa: E402


def nomograma(modelo, datos, instancia, nombre, **ajustes):
    base = dict(scale_index=0, sort_index=2, n_attributes=7, show_all=False,
                method_index=0, space_index=0, sample_size=1000, grid_size=20,
                show_distribution=True, show_contributions=True, saved_values={},
                target_class_name="")
    base.update(ajustes)
    widget = OWNomogramPro.__new__(OWNomogramPro, signal_manager=None, stored_settings=base)
    widget.__init__()
    widget.show()
    widget.resize(1400, 900)
    widget.set_model(modelo)
    widget.set_data(datos)
    widget.set_instance(instancia)
    widget.handleNewSignals()
    esperar(widget)
    for _ in range(20):  # la escena se recoloca al cambiar el tamaño de la vista
        app.processEvents()
        time.sleep(0.02)
    widget.grab().save(os.path.join(AQUI, nombre))
    widget.onDeleteWidget()


corazon = Table("heart_disease")
nomograma(LogisticRegressionLearner()(corazon), corazon, corazon[42:43],
          "captura_nomogrampro.png", target_class_name="1", n_attributes=6)
casas = Table("housing")
nomograma(RandomForestRegressionLearner(random_state=0)(casas), casas, casas[7:8],
          "captura_nomogrampro_regresion.png", n_attributes=5)
