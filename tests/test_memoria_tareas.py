# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_toolbox. See the LICENSE and NOTICE files for details.

"""Las tareas en segundo plano no se quedan en memoria.

Comprueba el mixin `_concurrent.ReleasingConcurrentMixin`, primero con un widget mínimo y
después en SMOTE, File Import Pro, Gualbe Datasets, Nomogram Pro y Test & Score Pro: tras recalcular,
cancelar, lanzar una tarea encima de otra o fallar, solo sigue vivo el último resultado
(se mira con `weakref` sobre el propio resultado). Acaba con una prueba de estrés.

Un error aquí puede ser un cierre del proceso, no un FAIL: también cuenta como fallo.
"""
import gc
import os
import shutil
import sys
import tempfile
import threading
import time
import traceback
import warnings
import weakref

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np

# Ajustes de los widgets en una carpeta propia, para no usar ni tocar los del usuario.
from orangewidget.settings import set_widget_settings_dir_components

TEMPORAL = tempfile.mkdtemp(prefix="toolbox_memoria_")
set_widget_settings_dir_components(TEMPORAL, "aislado")

from AnyQt import sip
from AnyQt.QtCore import QCoreApplication, QEvent, qInstallMessageHandler
from AnyQt.QtWidgets import QApplication
from Orange.classification import LogisticRegressionLearner, MajorityLearner, RandomForestLearner
from Orange.data import ContinuousVariable, DiscreteVariable, Domain, Table
from Orange.widgets.utils.concurrent import ConcurrentWidgetMixin, TaskState
from Orange.widgets.widget import OWWidget

from orangecontrib.orange_gualbe_toolbox.widgets import (
    owfileimport, owgualbedatasets, ownomogrampro, owsmote, owtestscorepro,
)

try:
    from orangecontrib.orange_gualbe_toolbox.widgets._concurrent import ReleasingConcurrentMixin
except ImportError:  # versiones hasta la 0.7.4: las comprobaciones deben fallar
    ReleasingConcurrentMixin = ConcurrentWidgetMixin

warnings.simplefilter("ignore")
app = QApplication.instance() or QApplication([])
fallos = 0
excepciones = []
avisos_qt = []
sys.excepthook = lambda *e: excepciones.append("".join(traceback.format_exception(*e)))
qInstallMessageHandler(lambda tipo, contexto, texto: avisos_qt.append(texto))


def check(ok, msg):
    global fallos
    if not ok:
        print("FAIL " + msg, flush=True)
    fallos += not ok
    return ok


def vaciar_eventos(vueltas=5):
    """Atiende los eventos pendientes, también los borrados diferidos (`deleteLater`)."""
    for _ in range(vueltas):
        app.processEvents()
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)


def esperar(condicion, segundos=120):
    limite = time.time() + segundos
    while not condicion() and time.time() < limite:
        vaciar_eventos(1)
        time.sleep(0.001)
    vaciar_eventos()
    return bool(condicion())


def tareas(widget):
    return [hijo for hijo in widget.children() if isinstance(hijo, TaskState)]


class Vigia:
    """Anota una referencia débil a cada resultado y cada tarea que lanza un widget.

    Se mete en `start`, así que también ve los resultados de las tareas abandonadas, que
    nunca llegan a `on_done`.
    """

    def __init__(self, widget, partes=lambda resultado: [resultado]):
        self.resultados = []    # (número de tarea, referencia al resultado)
        self.futuros = []
        self.n = 0
        original = widget.start

        def start(funcion, *args, **kwargs):
            numero = self.n
            self.n += 1

            def correr(*a, **k):
                resultado = funcion(*a, **k)
                self.resultados.extend(
                    (numero, weakref.ref(parte)) for parte in partes(resultado) if parte is not None)
                return resultado

            original(correr, *args, **kwargs)
            self.futuros.append(weakref.ref(widget.task.future))
        widget.start = start

    def vivos(self):
        return sorted({numero for numero, ref in self.resultados if ref() is not None})

    def acabadas(self):
        return all(ref() is None or ref().done() for ref in self.futuros)


def cerrar(widget):
    widget.onDeleteWidget()
    widget.deleteLater()
    vaciar_eventos()


# ----------------------------------------------------------- widget mínimo ----

class Resultado:
    def __init__(self, valor=None):
        self.valor = valor


class OWMinimo(OWWidget, ReleasingConcurrentMixin):
    name = "Mínimo"
    want_main_area = False

    def __init__(self):
        OWWidget.__init__(self)
        ReleasingConcurrentMixin.__init__(self)
        self.hechos, self.errores, self.parciales = 0, [], 0
        self.al_acabar = None

    def on_done(self, result):
        self.hechos += 1
        if self.al_acabar is not None:
            self.al_acabar()

    def on_exception(self, ex):
        self.errores.append(str(ex))

    def on_partial_result(self, result):
        self.parciales += 1


def rapida(dato, state):
    state.set_status("calculando")
    state.set_progress_value(50)
    state.set_partial_result(1)
    return Resultado(dato)


def con_freno(freno, entrada, state, dato=None):
    """Sigue en marcha, emitiendo señales, hasta que se suelta el freno."""
    entrada.set()
    paso = 0
    while not freno.is_set():
        paso += 1
        state.set_status(str(paso))
        state.set_progress_value(paso % 100)
        state.set_partial_result(paso)
        time.sleep(0.0005)
    return Resultado(dato)


def con_fallo(dato, state):
    ocupado = dato  # queda en el marco de la excepción
    raise ValueError("fallo esperado")


# Sin recolector de basura: la memoria tiene que liberarse por sí sola.
gc.collect()
gc.disable()

w = OWMinimo()
vigia = Vigia(w)
entradas = []
for _ in range(20):
    dato = Resultado()
    entradas.append(weakref.ref(dato))
    w.start(rapida, dato)
    del dato
    esperar(lambda: w.task is None)
check(w.hechos == 20 and w.parciales == 20, f"mínimo: llegan resultados y parciales ({w.hechos}, {w.parciales})")
check(not vigia.vivos(), f"mínimo, al terminar: no queda ningún resultado ({len(vigia.vivos())} vivos)")
check(not any(r() for r in entradas), "mínimo, al terminar: no quedan los datos de entrada")
check(not tareas(w), f"mínimo, al terminar: no quedan tareas ({len(tareas(w))})")
check(not any(r() for r in vigia.futuros), "mínimo, al terminar: no quedan futuros")

entradas = []
for _ in range(10):
    dato = Resultado()
    entradas.append(weakref.ref(dato))
    w.start(con_fallo, dato)
    del dato
    esperar(lambda: w.task is None)
check(w.errores == ["fallo esperado"] * 10, f"mínimo, con excepción: llegan todas ({len(w.errores)})")
check(not tareas(w), f"mínimo, con excepción: no quedan tareas ({len(tareas(w))})")
check(not any(r() for r in entradas), "mínimo, con excepción: no quedan los datos de entrada")


def abandonar(descripcion, accion):
    """Abandona una tarea en marcha: no se borra hasta que acaba, y entonces sola."""
    freno, entrada = threading.Event(), threading.Event()
    w.start(con_freno, freno, entrada)
    estado = w.task
    entrada.wait(10)
    accion()
    esperar(lambda: w.task is None)
    for _ in range(20):
        vaciar_eventos(1)
        time.sleep(0.002)
    check(not sip.isdeleted(estado) and not estado.future.done(),
          f"{descripcion}: no se borra una tarea en marcha")
    del estado
    freno.set()
    # El widget no vuelve a calcular nada: basta el bucle de eventos.
    check(esperar(lambda: not tareas(w), 10), f"{descripcion}: se borra al acabar su hilo")
    check(not vigia.vivos(), f"{descripcion}: no queda su resultado")


hechos = w.hechos
abandonar("mínimo, al cancelar", w.cancel)
check(w.hechos == hechos, "mínimo, al cancelar: no llega ningún resultado")

# Una tarea encima de otra: `start` cancela la anterior sin pasar por `cancel`.
frenos = []
for _ in range(6):
    freno, entrada = threading.Event(), threading.Event()
    w.start(con_freno, freno, entrada)
    frenos.append((freno, entrada))
    if len(frenos) == 1:
        entrada.wait(10)
check(len(tareas(w)) >= 1, "mínimo, encima: la primera sigue en marcha")
for freno, _ in frenos:
    freno.set()
w.start(rapida, None)
check(esperar(lambda: w.task is None and not tareas(w), 10),
      f"mínimo, encima: se borran todas ({len(tareas(w))} quedan)")
check(w.hechos == hechos + 1, "mínimo, encima: solo llega el resultado de la última")
check(not vigia.vivos(), "mínimo, encima: no queda ningún resultado")


# Si `on_done` falla, la excepción se ve igual que antes y la tarea se borra.
def revienta():
    raise RuntimeError("fallo en on_done")


w.al_acabar = revienta
w.start(rapida, None)
esperar(lambda: w.task is None)
w.al_acabar = None
check(len(excepciones) == 1 and "fallo en on_done" in excepciones[0], "mínimo: el fallo de on_done se comunica")
excepciones.clear()
for ultima in ("last_exc", "last_type", "last_value", "last_traceback"):
    if hasattr(sys, ultima):    # Python guarda aquí la última excepción no tratada, con sus marcos
        delattr(sys, ultima)
check(not tareas(w), f"mínimo, con on_done fallido: se borra la tarea ({len(tareas(w))} quedan)")
check(not vigia.vivos(), f"mínimo, con on_done fallido: no queda su resultado ({vigia.vivos()})")

# `on_done` que abre un diálogo: bucle de eventos anidado mientras se atiende la señal.
w.al_acabar = vaciar_eventos
for _ in range(5):
    w.start(rapida, None)
    esperar(lambda: w.task is None)
w.al_acabar = None
check(not tareas(w) and not vigia.vivos(),
      f"mínimo, con bucle anidado: se borran las tareas ({len(tareas(w))} y {vigia.vivos()} quedan)")

# Eliminar el widget con una tarea en marcha y otras abandonadas.
for caso in range(10):
    otro = OWMinimo()
    vigia_otro = Vigia(otro)
    parar, entrada = threading.Event(), threading.Event()
    otro.start(con_freno, parar, entrada)
    entrada.wait(10)
    otro.start(con_freno, parar, threading.Event())
    if caso % 2:
        otro.cancel()
    threading.Timer(0.02, parar.set).start()
    cerrar(otro)
    check(sip.isdeleted(otro), "mínimo, al eliminar: el widget se borra")
    check(not vigia_otro.vivos(), "mínimo, al eliminar: no quedan resultados")
cerrar(w)
gc.enable()
del w, vigia


# --------------------------------------------------- los widgets con tareas ----

rng = np.random.RandomState(0)
DOMINIO = Domain([ContinuousVariable(f"x{i}") for i in range(6)], DiscreteVariable("c", ("a", "b")))


def tabla(n=400):
    X = rng.normal(size=(n, 6))
    return Table.from_numpy(DOMINIO, X, ((X[:, 0] + rng.normal(size=n)) > 0.8).astype(float))


def crear(clase, **ajustes):
    widget = clase.__new__(clase, signal_manager=None, stored_settings=ajustes or None)
    widget.__init__()
    return widget


class CasoSmote:
    nombre, modulo, funciones, conserva = "SMOTE", owsmote, ["run_smote"], 1

    def __init__(self):
        self.w = crear(owsmote.OWSmote, strategy_index=0, k_neighbors=5, random_seed=42, auto_apply=True)

    @staticmethod
    def partes(resultado):
        return [resultado]

    def recalcular(self):
        self.w.set_data(tabla())
        self.w.handleNewSignals()

    def ocupado(self):
        return self.w.task is not None

    def cancelar(self):
        self.w.cancel()

    def con_error(self):
        return self.w.Error.failed.is_shown()


class CasoFileImport:
    nombre, modulo, funciones, conserva = "File Import Pro", owfileimport, ["task_load"], 1

    def __init__(self):
        self.w = crear(owfileimport.OWFileImport)
        self.w.recent_paths.clear()
        self.w.set_file_list()
        esperar(lambda: not self.ocupado())
        self.n = 0

    @staticmethod
    def partes(resultado):
        return [getattr(resultado, "loaded", None), getattr(resultado, "table", None)]

    def recalcular(self):
        self.n += 1
        camino = os.path.join(TEMPORAL, f"datos{self.n}.csv")
        with open(camino, "w", encoding="utf-8") as salida:
            salida.write("a,b,c\n" + "".join(f"{i * self.n},{i / 7:.4f},v{i % 5}\n" for i in range(3000)))
        self.w.open_path(camino)

    def ocupado(self):
        return self.w.task is not None or self.w._debounce.isActive() or self.w._after_preview.isActive()

    def cancelar(self):
        self.w.cancel_import()

    def con_error(self):
        return self.w.Error.unexpected.is_shown()


class CasoDatasets:
    """Con los datasets ya en la caché: GitHub no hace falta."""
    nombre, modulo, funciones, conserva = "Gualbe Datasets", owgualbedatasets, ["task_load"], 1

    def __init__(self):
        motor = owgualbedatasets.engine
        clase = owgualbedatasets.OWGualbeDatasets
        clase.cache_folder = os.path.join(TEMPORAL, "datasets")
        clase.server = motor.Server("http://127.0.0.1:9/", "http://127.0.0.1:9/", "http://127.0.0.1:9/")
        self.w = crear(clase)
        cache, blobs = self.w.cache, []
        for n in range(4):
            camino = os.path.join(cache.work_folder(), "d.csv")
            with open(camino, "w", encoding="utf-8") as salida:
                salida.write("a,b\n" + "".join(f"{i * (n + 1)},{i / 7:.4f}\n" for i in range(3000)))
            blobs.append(motor.Blob(f"d{n}.csv", os.path.getsize(camino), motor.git_sha(camino)))
            os.makedirs(os.path.dirname(cache.file_path(blobs[-1])), exist_ok=True)
            os.replace(camino, cache.file_path(blobs[-1]))
        esperar(lambda: not self.ocupado())
        self.w._set_catalog(motor.build_catalog(blobs))
        self.n = 0

    @staticmethod
    def partes(resultado):
        return [getattr(resultado, "content", None), getattr(resultado, "table", None)]

    def recalcular(self):
        self.n += 1
        self.w.show_dataset(self.w.catalog.datasets[f"d{self.n % 4}"])
        self.w.load_shown()

    def ocupado(self):
        w = self.w
        return any(t.task is not None for t in (w, w.preview_worker, w.catalog_worker)) or any(
            t.isActive() for t in (w._preview_timer, w._convert_timer, w._restore_timer))

    def cancelar(self):
        self.w.cancel_load()

    def con_error(self):
        return self.w.Error.unexpected.is_shown()


class CasoNomograma:
    # El widget guarda a propósito los 4 últimos análisis, para volver a ellos sin recalcular.
    nombre, modulo, funciones, conserva = "Nomogram Pro", ownomogrampro, ["run_analysis"], 4

    def __init__(self):
        self.w = crear(ownomogrampro.OWNomogramPro, method_index=0, space_index=0, sample_size=200,
                       grid_size=5, n_attributes=6, show_all=False, saved_values={})

    @staticmethod
    def partes(resultado):
        return [resultado]

    def recalcular(self):
        datos = tabla(200)
        self.w.set_model(RandomForestLearner(n_estimators=5, random_state=0)(datos))
        self.w.set_data(datos)
        self.w.handleNewSignals()

    def ocupado(self):
        return self.w.task is not None

    def cancelar(self):
        self.w.cancel()

    def con_error(self):
        return self.w.Error.failed.is_shown()


class CasoTestScore:
    nombre, modulo, funciones, conserva = "Test & Score Pro", owtestscorepro, ["task_evaluate", "task_analyse"], 1

    def __init__(self):
        self.w = crear(owtestscorepro.OWTestScorePro, resampling=0, n_folds=1, cv_stratified=True,
                       random_seed=42, parallel_models=True, comparison_metric="")
        self.w.insert_learner(0, LogisticRegressionLearner())
        self.w.insert_learner(1, MajorityLearner())

    @staticmethod
    def partes(resultado):
        if isinstance(resultado, owtestscorepro.EvalDone):
            return [salida.results for salida in resultado.outcomes.values()]
        if isinstance(resultado, owtestscorepro.AnalysisDone):
            return [resultado.scoreset, resultado.report, resultado.predictions]
        return [resultado]

    def recalcular(self):
        self.w.set_train_data(tabla(200))
        self.w.handleNewSignals()

    def ocupado(self):
        return self.w.task is not None or self.w._after_task.isActive() or self.w._debounce.isActive()

    def cancelar(self):
        self.w.cancel_evaluation()

    def con_error(self):
        return self.w.Error.analysis.is_shown()


def comprobar(caso, vigia, paso, desde):
    """Solo siguen vivos resultados de los últimos recálculos completos."""
    esperar(vigia.acabadas)
    vaciar_eventos()
    gc.collect()
    vivos = vigia.vivos()
    viejos = [numero for numero in vivos if numero < desde]
    check(not viejos, f"{caso.nombre}, {paso}: siguen vivos {len(viejos)} resultados antiguos "
                      f"de {vigia.n} tareas")
    check(not tareas(caso.w), f"{caso.nombre}, {paso}: quedan {len(tareas(caso.w))} tareas")


def lanzamiento_lento(modulo, nombres):
    """Retrasa las tareas para poder abandonarlas en marcha."""
    originales = {nombre: getattr(modulo, nombre) for nombre in nombres}

    def con_retraso(funcion):
        def correr(*args, **kwargs):
            resultado = funcion(*args, **kwargs)
            time.sleep(0.05)
            return resultado
        return correr

    for nombre, funcion in originales.items():
        setattr(modulo, nombre, con_retraso(funcion))
    return originales


def restaurar(modulo, originales):
    for nombre, funcion in originales.items():
        setattr(modulo, nombre, funcion)


for Caso in (CasoSmote, CasoFileImport, CasoDatasets, CasoNomograma, CasoTestScore):
    caso = Caso()
    vigia = Vigia(caso.w, caso.partes)

    def completo():
        """Un recálculo entero; devuelve el número de su primera tarea."""
        primera = vigia.n
        caso.recalcular()
        check(esperar(lambda: not caso.ocupado()), f"{caso.nombre}: el cálculo termina")
        check(vigia.n > primera, f"{caso.nombre}: se ha lanzado alguna tarea")
        return primera

    inicios = [completo() for _ in range(7)]
    comprobar(caso, vigia, "al recalcular", inicios[-caso.conserva])
    check(vigia.vivos(), f"{caso.nombre}: el último resultado sigue vivo")

    originales = lanzamiento_lento(caso.modulo, caso.funciones)
    for vuelta in range(6):
        caso.recalcular()
        esperar(lambda: caso.w.task is not None, 10)
        if vuelta % 2:
            time.sleep(0.02)
        caso.cancelar()
    esperar(lambda: not caso.ocupado())
    comprobar(caso, vigia, "al cancelar", inicios[-caso.conserva])

    # Encima de otra, sin pasar por `cancel`: es `start` quien abandona la anterior.
    caso.w.cancel = lambda: None
    encimas = 0
    for _ in range(6):
        encimas += caso.w.task is not None
        caso.recalcular()
        esperar(lambda: caso.w.task is not None, 10)
    del caso.w.cancel
    check(encimas >= 3, f"{caso.nombre}: se lanzan tareas encima de otras ({encimas})")
    esperar(lambda: not caso.ocupado())
    restaurar(caso.modulo, originales)
    inicios.append(completo())
    comprobar(caso, vigia, "al lanzar una encima", inicios[-caso.conserva])

    def fallar(*args, **kwargs):
        raise ValueError("fallo esperado")

    originales = {nombre: getattr(caso.modulo, nombre) for nombre in caso.funciones}
    for nombre in caso.funciones:
        setattr(caso.modulo, nombre, fallar)
    for _ in range(3):
        caso.recalcular()
        esperar(lambda: not caso.ocupado())
    check(caso.con_error(), f"{caso.nombre}, con una que falla: se muestra el error")
    restaurar(caso.modulo, originales)
    inicios.append(completo())
    check(not caso.con_error(), f"{caso.nombre}: se recupera tras el fallo")
    comprobar(caso, vigia, "tras un fallo", inicios[-caso.conserva])

    # Eliminar el widget con el cálculo en marcha.
    originales = lanzamiento_lento(caso.modulo, caso.funciones)
    caso.recalcular()
    esperar(lambda: caso.w.task is not None, 10)
    cerrar(caso.w)
    restaurar(caso.modulo, originales)
    check(sip.isdeleted(caso.w), f"{caso.nombre}: se elimina con una tarea en marcha")
    del caso, vigia, completo


# ------------------------------------------------------------- estrés ----

# Otra secuencia: test_memoria_tareas.py <semilla>
azar = np.random.RandomState(int(sys.argv[1]) if len(sys.argv) > 1 else 1)


def ruidosa(vueltas, falla, state):
    for paso in range(vueltas):
        state.set_status(str(paso))
        state.set_progress_value(100 * paso / vueltas)
        state.set_partial_result(paso)
        if state.is_interruption_requested() and paso % 3 == 0:
            break
    if falla:
        raise ValueError("fallo esperado")
    return Resultado(vueltas)


inicio = time.time()
ciclos = 0
for ronda in range(30):
    widgets = [OWMinimo() for _ in range(3)]
    vigias = [Vigia(widget) for widget in widgets]
    for _ in range(400):
        widget = widgets[azar.randint(3)]
        accion = azar.rand()
        if accion < 0.75:
            widget.start(ruidosa, int(azar.randint(1, 60)), azar.rand() < 0.2)
        else:
            widget.cancel()
        if azar.rand() < 0.4:
            vaciar_eventos(1)
        ciclos += 1
    for widget, vigia in zip(widgets, vigias):
        if ronda % 2:   # la mitad de las rondas se cierran con las tareas a medias
            cerrar(widget)
            continue
        esperar(lambda: widget.task is None, 60)
        check(esperar(lambda: not tareas(widget), 10),
              f"estrés: se borran todas las tareas ({len(tareas(widget))} quedan)")
        gc.collect()
        check(not vigia.vivos(), f"estrés: no queda ningún resultado ({len(vigia.vivos())})")
        cerrar(widget)
    if fallos:
        break
print(f"   estrés: {ciclos} ciclos de lanzar y cancelar en {time.time() - inicio:.1f} s")

check(not excepciones, "sin excepciones en el bucle de eventos:\n" + "\n".join(excepciones[:3]))
graves = [a for a in avisos_qt if "QObject" in a or "thread" in a.lower() or "QBasicTimer" in a]
check(not graves, "sin avisos de Qt sobre objetos o hilos: " + "; ".join(sorted(set(graves))[:3]))

shutil.rmtree(TEMPORAL, ignore_errors=True)
print("\nFALLOS:", fallos)
sys.stdout.flush()
os._exit(1 if fallos else 0)
