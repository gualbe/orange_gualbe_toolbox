# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_toolbox. See the LICENSE and NOTICE files for details.

"""Tareas en segundo plano que no se quedan en memoria.

El `ConcurrentWidgetMixin` de Orange deja cada tarea (`TaskState`, con su `Future` y por
tanto con su resultado) como hija del widget y no la borra nunca: la memoria crece con
cada recálculo hasta que se cierra el flujo. `ReleasingConcurrentMixin` la sustituye sin
más cambios en el widget:

    class OWAlgo(OWWidget, ReleasingConcurrentMixin):
        def __init__(self):
            OWWidget.__init__(self)
            ReleasingConcurrentMixin.__init__(self)
        ...
        def onDeleteWidget(self):
            self.shutdown()
            super().onDeleteWidget()

Este módulo solo depende de Orange: los demás add-ons pueden llevar el mismo fichero
cambiando el nombre del paquete en la cabecera.
"""
import traceback

from Orange.widgets.utils.concurrent import ConcurrentWidgetMixin


class ReleasingConcurrentMixin(ConcurrentWidgetMixin):
    """`ConcurrentWidgetMixin` que borra cada tarea en cuanto ha acabado su hilo.

    Una tarea deja de ser la actual por dos caminos: termina (bien o con excepción) y
    Orange llama a `_on_task_done`, o se abandona (`cancel`, `shutdown` u otro `start`
    encima, que no pasa por `cancel`) y Orange llama a `_disconnect_signals`. La
    abandonada puede seguir en marcha y emitir señales, y borrarla entonces cerraría
    Orange: se espera al aviso de su `watcher`, que llega por el bucle de eventos cuando
    el hilo ha acabado, aunque el widget no vuelva a calcular nada.
    """

    def __init__(self):
        super().__init__()
        self.__abandoned = []

    def _on_task_done(self, future):
        state = self.task
        handled = False
        try:
            super()._on_task_done(future)
            handled = True
        finally:
            # Si la excepción no se ha tratado, el informe de error de Orange necesita
            # las variables de sus marcos: no se tocan.
            _release(state, clear_frames=handled)

    def _disconnect_signals(self, state):
        super()._disconnect_signals(state)
        self.__abandoned.append(state)
        state.watcher.done.connect(self.__on_abandoned_done)

    def __on_abandoned_done(self, future):
        for state in self.__abandoned:
            if state.future is future:
                self.__abandoned.remove(state)
                _release(state)
                break

    def shutdown(self):
        super().shutdown()  # espera a todos los hilos: ya no queda ninguno en marcha
        abandoned, self.__abandoned = self.__abandoned, []
        for state in abandoned:
            _release(state)


def _release(state, clear_frames=True):
    """Borra una tarea cuyo hilo ha acabado, y con ella su resultado y sus datos.

    Sigue siendo hija del widget hasta que Qt la borra en la siguiente vuelta del bucle
    de eventos, así que no desaparece mientras se atiende su propia señal. Además hay
    que romper dos ciclos de referencias; si no, el resultado y los datos de entrada
    esperarían al recolector de basura, que puede tardar mucho en pasar.
    """
    if state is None:
        return
    future = state.future
    if clear_frames and not future.cancelled():
        # excepción → traza → marco de la tarea → `state` → `Future` → excepción
        error, seen = future.exception(), set()
        while error is not None and id(error) not in seen:
            seen.add(id(error))
            traceback.clear_frames(error.__traceback__)
            error = error.__cause__ if error.__cause__ is not None else error.__context__
        del error
    # `Future` → aviso que le pone el `FutureWatcher` de Orange → `Future`
    getattr(future, "_done_callbacks", []).clear()
    state.deleteLater()
