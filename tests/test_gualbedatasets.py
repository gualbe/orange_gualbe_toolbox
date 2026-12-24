# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_toolbox. See the LICENSE and NOTICE files for details.

"""Pruebas de Gualbe Datasets, sin Internet: un servidor local hace de GitHub.

    PYTHONNOUSERSITE=1 PYTHONPATH=$PWD \
    /Applications/Orange.app/Contents/MacOS/python tests/test_gualbedatasets.py
"""
import hashlib
import http.server
import io
import json
import os
import shutil
import sys
import tempfile
import threading
import time
import traceback
import urllib.parse
import warnings
import zipfile

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np

from orangewidget.settings import set_widget_settings_dir_components

TEMPORAL = tempfile.mkdtemp(prefix="toolbox_gds_")
set_widget_settings_dir_components(TEMPORAL, "aislado")

from AnyQt.QtCore import QCoreApplication, QEvent, Qt
from AnyQt.QtTest import QTest
from AnyQt.QtWidgets import QApplication, QMessageBox
from Orange.data import DiscreteVariable, StringVariable

from orangecontrib.orange_gualbe_toolbox.widgets import _gds_engine as motor
from orangecontrib.orange_gualbe_toolbox.widgets import _gds_view as vista
from orangecontrib.orange_gualbe_toolbox.widgets import owgualbedatasets as modulo
from orangecontrib.orange_gualbe_toolbox.widgets._fileimport import (
    CATEGORICAL, CLASS, META, NUMERIC, TEXT, ImportCancelled, ImportFailure, Options, Progress,
)

warnings.simplefilter("ignore")
app = QApplication.instance() or QApplication([])
fallos = total = 0
excepciones = []
sys.excepthook = lambda *e: excepciones.append("".join(traceback.format_exception(*e)))


def check(ok, msg):
    global fallos, total
    total += 1
    if not ok:
        fallos += 1
        print("FAIL " + msg, flush=True)
    return ok


def falla(funcion, *textos):
    """El mensaje de ImportFailure de `funcion` contiene todos los textos."""
    try:
        funcion()
    except ImportFailure as error:
        ok = all(texto in str(error) for texto in textos)
        if not ok:
            print("     mensaje:", error)
        return ok
    return False


# --------------------------------------------------------- el repositorio falso ----

def png(ancho=8, alto=6, color=(200, 30, 30)):
    from PIL import Image
    salida = io.BytesIO()
    Image.new("RGB", (ancho, alto), color).save(salida, "PNG")
    return salida.getvalue()


def zip_de(archivos, compresion=zipfile.ZIP_DEFLATED):
    salida = io.BytesIO()
    with zipfile.ZipFile(salida, "w", compresion) as archivo:
        for nombre, datos in archivos.items():
            archivo.writestr(nombre, datos)
    return salida.getvalue()


def xlsx(hojas):
    import openpyxl
    libro = openpyxl.Workbook()
    libro.remove(libro.active)
    for nombre, filas in hojas.items():
        hoja = libro.create_sheet(nombre)
        for fila in filas:
            hoja.append(fila)
    salida = io.BytesIO()
    libro.save(salida)
    return salida.getvalue()


CORAZON = "edad,sexo,dolor,enfermo\n" + "".join(
    f"{30 + i % 40},{i % 2},{i % 4},{'si' if i % 3 else 'no'}\n" for i in range(120))
GRANDE = "x,y,grupo\n" + "".join(f"{i},{i * 0.5},g{i % 3}\n" for i in range(150000))
rng = np.random.default_rng(1)
RELLENO = rng.integers(0, 256, 60000, dtype=np.uint8).tobytes()  # para que el ZIP no quepa en 3 MB


def animales():
    archivos = {}
    for i in range(30):
        archivos[f"animales/gatos/{i}.png"] = png(8, 6)
        archivos[f"animales/perros/{i}.png"] = png(10, 12, (0, 90, i))
        archivos[f"__MACOSX/animales/gatos/._{i}.png"] = b"basura"
    archivos["animales/.DS_Store"] = b"x"
    return archivos


CATALOGO = (
    "capitulo,carpeta,slug,titulo,tareas,etiquetas,ficheros,filas,columnas,objetivo,notas\n"
    "Salud,salud/corazon,corazon,Enfermedad del corazón,Clasificación binaria,Juguete,"
    "corazon.csv; corazon.xlsx,120,4,enfermo,Una nota\n"
    "Fotos,fotos/anforas,anforas,Ánforas,Clasificación,Imágenes,"
    "anforas.csv; anforas_imagenes.zip,6,3,Tipo,\n")

ARCHIVOS = {
    "README.md": b"# Datasets\n\nHola.",
    "LICENSE": b"licencia",
    "curso/catalogo.csv": CATALOGO.encode(),
    "curso/salud/corazon/corazon.csv": CORAZON.encode(),
    "curso/salud/corazon/corazon.xlsx": xlsx({
        "datos": [fila.split(",") for fila in CORAZON.strip().split("\n")],
        "variables": [["columna", "tipo", "rol en Orange", "valores", "faltantes", "significado"],
                      ["edad", "numérica", "atributo", "", 0, "Edad en años"],
                      ["sexo", "categórica", "atributo", "0, 1", 0, "Sexo"],
                      ["dolor", "categórica", "meta", "3, 2, 1, 0", 0, "Tipo de dolor"],
                      ["enfermo", "categórica", "objetivo", "no, si", 0, "Diagnóstico"]],
        "ficha": [["resumen", "Pacientes con y sin enfermedad."],
                  ["fuente", "https://example.org/corazon"]]}),
    "curso/fotos/anforas/anforas.csv":
        ("Dibujo,Tipo,Altura\n" + "".join(f"DR{i}.png,{'Keay' if i % 2 else 'Dressel'},{40 + i}\n"
                                         for i in range(5))).encode(),
    "curso/fotos/anforas/anforas_imagenes.zip":
        zip_de({f"DR{i}.png": png(5 + i, 9) for i in range(6)}),
    "imagenes/animales.zip": zip_de(animales()),
    "imagenes/animales-grande.zip": zip_de({**animales(), **{
        f"animales/peces/{i}.png": png() + RELLENO for i in range(60)}}, zipfile.ZIP_STORED),
    "sueltas/gatos/1.png": png(), "sueltas/gatos/2.png": png(20, 20),
    "sueltas/perros/1.png": png(), "sueltas/perros/2.png": b"esto no es una imagen",
    "tablas/grande.csv": GRANDE.encode(),
    "tablas/regresion.csv": b"a;b\n1,5;2\n2,5;3\n3,5;4\n",
    "tablas/regresion.arff":
        b"@relation r\n@attribute a numeric\n@attribute b numeric\n@data\n1.5,2\n2.5,3\n",
    "tablas/varias.zip": zip_de({"train.csv": GRANDE, "test.csv": "x,y\n1,2\n3,4\n5,6\n",
                                 "__MACOSX/._train.csv": "x"}),
    "tablas/iris.csv.zip": zip_de({"iris.csv": "a,b\n1,x\n2,y\n3,x\n"}),
    "tablas/hojas.xlsx": xlsx({"uno": [["a", "b"], [1, 2], [3, 4]],
                               "dos": [["c"], [5], [6], [7]]}),
    "tablas/registros.json": json.dumps(
        [{"n": i, "t": "azul" if i % 2 else "rojo", "f": f"2020-01-{i + 1:02d}"} for i in range(9)]
        + [{"n": None, "extra": [1, 2]}]).encode(),
    "tablas/columnas.json": b'{"a": [1, 2, 3], "b": ["x", "y", "z"]}',
    "tablas/mapa.json": b'{"type": "Topology", "objects": {}}',
    "tablas/enlaces.csv": b"id,foto\n1,https://example.org/a.jpg\n2,https://example.org/b.jpg\n",
    "tablas/roto.zip": b"PK\x03\x04 esto no es un zip",
    "tablas/nada.zip": zip_de({"leeme.doc": "hola"}),
    "tablas/a\u00f1o #1 50%.csv": b"a,b\n1,2\n3,4\n",
}


def blob_sha(datos):
    return hashlib.sha1(b"blob %d\0" % len(datos) + datos).hexdigest()


class GitHub(http.server.BaseHTTPRequestHandler):
    archivos = dict(ARCHIVOS)
    rangos = True
    modo = ""             # "limite", "caido", "lento"
    peticiones = []

    def log_message(self, *args):
        pass

    def responde(self, codigo, datos=b"", **cabeceras):
        self.send_response(codigo)
        for nombre, valor in cabeceras.items():
            self.send_header(nombre.replace("_", "-"), valor)
        self.send_header("Content-Length", str(len(datos)))
        self.end_headers()
        self.wfile.write(datos)

    def do_GET(self):
        try:
            self.atiende()
        except (BrokenPipeError, ConnectionResetError):
            pass

    def atiende(self):
        rango = self.headers.get("Range")
        ruta = urllib.parse.unquote(self.path)
        type(self).peticiones.append((ruta, rango, self.headers.get("User-Agent")))
        if ruta == "/tree":
            if self.modo == "limite":
                return self.responde(403, X_RateLimit_Reset=str(int(time.time()) + 600))
            if self.modo == "caido":
                return self.responde(500)
            lista = [{"path": n, "type": "blob", "size": len(d), "sha": blob_sha(d)}
                     for n, d in self.archivos.items()]
            etag = '"%s"' % hashlib.sha1(json.dumps(lista).encode()).hexdigest()
            if self.headers.get("If-None-Match") == etag:
                return self.responde(304)
            datos = json.dumps({"tree": lista + [{"path": "curso", "type": "tree"}]}).encode()
            return self.responde(200, datos, ETag=etag,
                                 Last_Modified="Thu, 24 Dec 2026 10:00:00 GMT")
        datos = self.archivos.get(ruta[len("/raw/"):])
        if datos is None:
            return self.responde(404)
        if self.modo == "lento":
            time.sleep(0.6)
        if rango and self.rangos:
            inicio, fin = (int(n) for n in rango[len("bytes="):].split("-"))
            return self.responde(206, datos[inicio:fin + 1],
                                 Content_Range=f"bytes {inicio}-{fin}/{len(datos)}")
        return self.responde(200, datos)


servidor = http.server.ThreadingHTTPServer(("127.0.0.1", 0), GitHub)
servidor.daemon_threads = True
threading.Thread(target=servidor.serve_forever, daemon=True).start()
BASE = f"http://127.0.0.1:{servidor.server_port}/"
LOCAL = motor.Server(tree=BASE + "tree", raw=BASE + "raw/", web="https://example.org/")
CORTADO = motor.Server(tree="http://127.0.0.1:9/tree", raw="http://127.0.0.1:9/raw/",
                       web="https://example.org/")
numero = 0


def cache_nueva():
    global numero
    numero += 1
    return motor.Cache(os.path.join(TEMPORAL, f"cache{numero}"))


def catalogo(cache=None):
    return motor.refresh_catalog(LOCAL, cache or cache_nueva(), Progress())


def leer(clave, cache, preview=False, server=LOCAL, archivo=0, cat=None, **extra):
    cat = cat or CATALOGO_LOCAL
    dataset = cat.datasets[clave]
    peticion = motor.Request(dataset, dataset.files[archivo] if dataset.files else None,
                             catalog=cat, **extra)
    return motor.read_dataset(peticion, server, cache, Progress(), preview)


def columnas(contenido):
    return {meta.source: (meta.type, meta.role) for meta in contenido.loaded.columns}


def bytes_pedidos(desde=0):
    suma = 0
    for ruta, rango, _ in GitHub.peticiones[desde:]:
        datos = GitHub.archivos.get(ruta[len("/raw/"):], b"")
        if rango:
            inicio, fin = (int(n) for n in rango[len("bytes="):].split("-"))
            suma += fin - inicio + 1
        else:
            suma += len(datos)
    return suma


# ------------------------------------------------------------------- motor ----

def prueba_catalogo():
    global CATALOGO_LOCAL
    cache = cache_nueva()
    CATALOGO_LOCAL = cat = catalogo(cache)
    claves = set(cat.datasets)
    check(cat.origin == "online" and cat.date == "2026-12-24", "origen y fecha del catálogo")
    check("curso/catalogo" in claves or "curso/salud/corazon/corazon" in claves, "hay datasets")
    corazon = cat.datasets["curso/salud/corazon/corazon"]
    check(corazon.title == "Enfermedad del corazón" and corazon.shape == "120 × 4"
          and corazon.tasks == ["Clasificación binaria"], "título, tamaño y tarea del catálogo")
    check([item.label for item in corazon.files] == ["CSV", "XLSX"], "formatos agrupados")
    check([item.label for item in cat.datasets["tablas/regresion"].files] == ["CSV", "ARFF"],
          "CSV y ARFF, un solo dataset")
    check(cat.datasets["tablas/regresion"].tasks == ["Regresión"], "tarea deducida del nombre")
    check(cat.datasets["tablas/iris"].files[0].label == "CSV (ZIP)", "una tabla comprimida es tabla")
    check(cat.datasets["sueltas/"].kind == motor.IMAGES and len(cat.datasets["sueltas/"].images) == 4,
          "las imágenes sueltas forman un conjunto")
    check(cat.datasets["imagenes/animales.zip"].kind == motor.IMAGES, "ZIP de imágenes")
    check(all("LICENSE" not in clave for clave in claves), "la licencia no es un dataset")
    check([blob.name for blob in cat.root.documents] == ["README.md"], "documentos")
    check(cat.datasets["curso/salud/corazon/corazon"].matches(["corazon", "binaria"])
          and not corazon.matches(["corazon", "regresion"]), "búsqueda sin tildes")
    check(motor.refresh_catalog(LOCAL, cache, Progress()) is None, "sin cambios: None")
    guardado = motor.stored_catalog(cache)
    check(guardado.origin == "saved" and set(guardado.datasets) == claves, "catálogo guardado")
    incluido = motor.stored_catalog(cache_nueva())
    check(incluido.origin == "embedded" and len(incluido.datasets) > 900, "catálogo incluido")
    check(sum(len(f.datasets) for f in incluido.folders.values()) == len(incluido.datasets),
          "cada dataset está en una carpeta")
    cache.write_json("catalog.json", {"format": 1, "files": "mal"})
    check(motor.stored_catalog(cache).origin == "embedded", "un catálogo dañado se ignora")
    GitHub.modo = "limite"
    check(falla(lambda: motor.refresh_catalog(LOCAL, cache, Progress()), "limitado", "10 minutos"),
          "límite de consultas")
    GitHub.modo = "caido"
    check(falla(lambda: motor.refresh_catalog(LOCAL, cache, Progress())), "error 500")
    GitHub.modo = ""
    check(falla(lambda: motor.refresh_catalog(CORTADO, cache, Progress()), "conectar con GitHub"),
          "sin conexión")
    check(all("orange-gualbe-toolbox" in agente and "@" not in agente
              for _, _, agente in GitHub.peticiones), "User-Agent genérico")


def prueba_tablas():
    cache = cache_nueva()
    contenido = leer("curso/salud/corazon/corazon", cache)
    check(columnas(contenido) == {
        "edad": (NUMERIC, "attribute"), "sexo": (CATEGORICAL, "attribute"),
        "dolor": (CATEGORICAL, META), "enfermo": (CATEGORICAL, CLASS)}, "tipos y roles de la ficha")
    tabla, _ = motor.to_table(contenido, motor.reader.default_choices(contenido.loaded.columns))
    check(len(tabla) == 120 and tabla.domain.class_var.name == "enfermo"
          and tabla.domain["dolor"].values == ("3", "2", "1", "0"), "tabla con la ficha")
    check(contenido.declaration.columns["edad"]["meaning"] == "Edad en años"
          and dict(contenido.declaration.card)["fuente"].startswith("https"), "significado y ficha")
    sin_red = leer("curso/salud/corazon/corazon", cache, server=CORTADO)
    check(columnas(sin_red) == columnas(contenido), "desde la caché, sin conexión, sale igual")

    desde = len(GitHub.peticiones)
    previa = leer("tablas/grande", cache, preview=True)
    check(previa.partial and previa.loaded.n_rows > 1000 and bytes_pedidos(desde) <= motor.MB,
          "la vista previa de una tabla grande lee como mucho 1 MB")
    GitHub.rangos = False
    completa = leer("tablas/grande", cache_nueva(), preview=True)
    check(not completa.partial and list(columnas(completa)) == ["x", "y", "grupo"],
          "si el servidor no da trozos, se baja entero")
    GitHub.rangos = True
    check(leer("tablas/grande", cache).loaded.n_rows == 150000, "carga completa")
    limitada = leer("tablas/grande", cache, options=Options(max_rows=50))
    check(limitada.loaded.n_rows == 50, "máximo de filas")

    europea = leer("tablas/regresion", cache)
    check(columnas(europea)["a"][0] == NUMERIC, "decimal con coma")
    check(leer("tablas/regresion", cache, archivo=1).loaded.n_rows == 2, "ARFF")
    check(leer("tablas/iris", cache).loaded.n_rows == 3, "CSV comprimido en ZIP")
    check(leer("tablas/a\u00f1o #1 50%", cache).loaded.n_rows == 2, "nombre con caracteres raros")
    hojas = leer("tablas/hojas", cache, options=Options(sheet="dos"))
    check(hojas.loaded.sheets == ["uno", "dos"] and hojas.loaded.n_rows == 3, "hoja elegida")

    registros = leer("tablas/registros", cache)
    check(registros.loaded.n_rows == 10 and columnas(registros)["n"][0] == NUMERIC
          and columnas(registros)["f"][0] == "date", "JSON de registros")
    check(leer("tablas/columnas", cache).loaded.n_rows == 3, "JSON por columnas")
    check(falla(lambda: leer("tablas/mapa", cache), "mapa"), "JSON que no es una tabla")
    enlaces = leer("tablas/enlaces", cache)
    tabla, _ = motor.to_table(enlaces, motor.reader.default_choices(enlaces.loaded.columns))
    check(tabla.domain["foto"].attributes.get("type") == "image", "enlaces a imágenes marcados")


def prueba_zip():
    cache = cache_nueva()
    previa = leer("tablas/varias.zip", cache, preview=True)
    check([n for n, _ in previa.archive.tables] == ["test.csv", "train.csv"]
          and previa.member == "test.csv", "contenido del ZIP, sin lo de macOS")
    entrenamiento = leer("tablas/varias.zip", cache, member="train.csv")
    check(entrenamiento.loaded.n_rows == 150000 and entrenamiento.loaded.name == "train",
          "tabla elegida dentro del ZIP")
    check(leer("tablas/varias.zip", cache, member="ya no está.csv").member == "test.csv",
          "un contenido que ya no existe vuelve al primero")
    check(falla(lambda: leer("tablas/roto.zip", cache), "dañado"), "ZIP dañado")
    check(falla(lambda: leer("tablas/nada.zip", cache), "ni imágenes ni tablas"), "ZIP sin datos")

    # Un ZIP con contraseña: basta con marcar el bit de cifrado en las dos cabeceras.
    datos = bytearray(zip_de({"a.csv": "a,b\n1,2\n3,4\n"}))
    datos[6] |= 1
    datos[datos.find(b"PK\x01\x02") + 8] |= 1
    con_archivo("tablas/clave.zip", bytes(datos), lambda cat: check(
        falla(lambda: leer("tablas/clave.zip", cache, cat=cat), "contraseña"), "ZIP con contraseña"))


def con_archivo(ruta, datos, prueba):
    GitHub.archivos = {**ARCHIVOS, ruta: datos}
    try:
        prueba(catalogo())
    finally:
        GitHub.archivos = dict(ARCHIVOS)


def prueba_imagenes():
    cache = cache_nueva()
    desde = len(GitHub.peticiones)
    previa = leer("imagenes/animales-grande.zip", cache, preview=True)
    muestra = motor.sample_pictures(previa.pictures)
    cat = CATALOGO_LOCAL
    dataset = cat.datasets["imagenes/animales-grande.zip"]
    peticion = motor.Request(dataset, dataset.files[0], catalog=cat)
    vistas = dict((p.path, d) for p, d in
                  motor.read_pictures(peticion, muestra, LOCAL, cache, Progress()))
    check(len(previa.pictures) == 120 and {p.category for p in muestra} ==
          {"gatos", "perros", "peces"}, "muestra de todas las categorías")
    check(len(vistas) == len(muestra) and vistas["gatos/0.png"] == png(8, 6), "miniaturas")
    check(bytes_pedidos(desde) < 0.7 * dataset.size, "las miniaturas no bajan el conjunto")
    check(not cache.has(dataset.files[0].blob), "la vista previa no guarda el ZIP")

    contenido = leer("imagenes/animales.zip", cache)
    tabla, _ = motor.to_table(contenido, motor.reader.default_choices(contenido.loaded.columns))
    imagen = tabla.domain["image"]
    rutas = [os.path.join(imagen.attributes["origin"], str(fila["image"])) for fila in tabla]
    check(len(tabla) == 60 and tabla.domain.class_var.values == ("gatos", "perros")
          and isinstance(imagen, StringVariable) and imagen.attributes["type"] == "image"
          and all(os.path.exists(ruta) for ruta in rutas), "tabla de imágenes")
    check([v.name for v in tabla.domain.metas] ==
          ["image name", "image", "size", "width", "height"], "metas como en Import Images")
    fila = next(f for f in tabla if str(f["image"]) == "perros/3.png")
    check((float(fila["width"]), float(fila["height"])) == (10, 12), "medidas de la imagen")
    check(leer("imagenes/animales.zip", cache, server=CORTADO).loaded.n_rows == 60,
          "imágenes sin conexión")
    pocas = leer("imagenes/animales.zip", cache, per_class=5)
    check(pocas.loaded.n_rows == 10, "máximo por categoría")
    sin = leer("imagenes/animales.zip", cache, label=motor.NO_LABEL)
    check("category" not in columnas(sin), "sin etiquetas")

    sueltas = leer("sueltas/", cache)
    check(sueltas.loaded.n_rows == 3 and any("dañadas" in nota for nota in sueltas.loaded.notes),
          "imágenes sueltas, con una dañada")

    clave = "curso/fotos/anforas/anforas_imagenes.zip"
    previa = leer(clave, cache, preview=True)
    etiqueta = previa.labels[0][0]
    check(etiqueta.endswith("anforas.csv"), "se propone la tabla que acompaña al ZIP")
    con_tabla = leer(clave, cache)
    tipos = columnas(con_tabla)
    check(tipos["Tipo"] == (CATEGORICAL, CLASS) and tipos["Altura"][0] == NUMERIC
          and "Dibujo" not in tipos and any("1 imágenes" in n or "no están" in n
                                            for n in con_tabla.loaded.notes),
          "etiquetas de la tabla y aviso de la que falta")

    malo = zip_de({"../../fuera.png": png(), "a/CON.png": png(), "a/x.png": png(),
                   "a/X.png": png(3, 3)})

    def rutas_raras(cat):
        contenido = leer("imagenes/malo.zip", cache, cat=cat)
        raiz = os.path.realpath(contenido.folder)
        archivos = [os.path.realpath(os.path.join(raiz, p.path)) for p in contenido.pictures]
        check(all(os.path.commonpath([raiz, a]) == raiz and os.path.exists(a) for a in archivos)
              and len({a.lower() for a in archivos}) == 3, "nada sale de su carpeta ni se pisa")
    con_archivo("imagenes/malo.zip", malo, rutas_raras)


def prueba_cache():
    cache = cache_nueva()
    blob = CATALOGO_LOCAL.files["tablas/regresion.csv"]
    ruta, mismo = cache.fetch(blob, LOCAL, Progress())
    check(mismo == blob and cache.has(blob) and motor.git_sha(ruta) == blob.sha, "clave de Git")
    GitHub.archivos = {**ARCHIVOS, "tablas/regresion.csv": b"a,b\n9,9\n8,8\n"}
    contenido = leer("tablas/regresion", cache_nueva())
    check(contenido.blob.sha != blob.sha and contenido.loaded.n_rows == 2, "archivo actualizado")
    GitHub.archivos = {n: d for n, d in ARCHIVOS.items() if n != "tablas/regresion.csv"}
    check(falla(lambda: leer("tablas/regresion", cache_nueva()), "ya no está"), "archivo borrado")
    GitHub.archivos = dict(ARCHIVOS)
    check(falla(lambda: leer("tablas/regresion", cache_nueva(), server=CORTADO), "conectar"),
          "descarga sin conexión")
    otro = CATALOGO_LOCAL.files["tablas/grande.csv"]
    cache.fetch(otro, LOCAL, Progress())
    os.utime(cache.file_path(blob), (1, 1))
    cache.prune(limit=otro.size)
    check(cache.has(otro) and not cache.has(blob), "la poda borra lo más antiguo")
    cache.clear()
    check(not cache.available(), "vaciar")

    GitHub.modo = "lento"
    inicio = time.time()
    try:
        motor.read_dataset(motor.Request(CATALOGO_LOCAL.datasets["tablas/regresion"],
                                         CATALOGO_LOCAL.datasets["tablas/regresion"].files[0]),
                           LOCAL, cache_nueva(), Progress(
                               is_cancelled=lambda: time.time() - inicio > 0.2))
        cancelada = False
    except ImportCancelled:
        cancelada = time.time() - inicio < 1
    GitHub.modo = ""
    check(cancelada, "cancelar no espera a la red")


# ------------------------------------------------------------------ widget ----

def crear(cache, ajustes=None, server=LOCAL):
    modulo.OWGualbeDatasets.server = server
    modulo.OWGualbeDatasets.cache_folder = cache.root
    w = modulo.OWGualbeDatasets.__new__(modulo.OWGualbeDatasets, signal_manager=None,
                                        stored_settings=ajustes)
    w.__init__()
    w.salidas = []
    w.Outputs.data.send = w.salidas.append
    return w


def ocupado(w):
    return w.task is not None or w.preview_worker.task is not None \
        or w.catalog_worker.task is not None or any(
            t.isActive() for t in (w._preview_timer, w._search_timer, w._convert_timer,
                                   w._restore_timer))


def esperar(w, segundos=30, quieto=5):
    limite, seguidas = time.time() + segundos, 0
    while seguidas < quieto and time.time() < limite:
        app.processEvents()
        time.sleep(0.005)
        seguidas = 0 if ocupado(w) else seguidas + 1
    return seguidas >= quieto


def cerrar(w):
    w.onDeleteWidget()
    w.deleteLater()
    app.processEvents()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)


def ver(w, clave):
    w.show_dataset(w.catalog.datasets[clave])
    esperar(w)


def prueba_explorar():
    w = crear(cache_nueva())
    w.show()
    check(esperar(w) and w.catalog.origin == "online", "se actualiza al abrir")
    check(not w.salidas and w.pages.currentIndex() == 0, "al abrir no sale nada")
    modelo = w.cards.model()
    check([i.path for i in modelo.items if isinstance(i, motor.Folder)] ==
          ["curso", "imagenes", "sueltas", "tablas"] or len(modelo.items) >= 3, "carpetas de la raíz")
    w._on_card(next(i for i in modelo.items if getattr(i, "path", "") == "tablas"))
    check(w.place == ["folder", "tablas"] and "tablas" in w.path_label.text()
          and w.tree.currentItem().text(0) == "tablas", "entrar en una carpeta")
    w.search_edit.setText("REGRESIÓN")
    esperar(w)
    check([i.key for i in modelo.items] == ["tablas/regresion"], "búsqueda")
    w._on_path_link("/")
    check(w.place == ["folder", ""] and not w.search_edit.text(), "volver por la ruta")
    w.mode_group.button(1).click()
    w.go_to(["kind", motor.IMAGES])
    check({i.kind for i in modelo.items} == {motor.IMAGES} and len(modelo.items) == 4, "categoría")
    w.go_to(["task", "Clasificación binaria"])
    check([i.title for i in modelo.items] == ["Enfermedad del corazón"], "por tarea")
    for tipo, valor in (("format", "ARFF"), ("tag", "Juguete"), ("size", "Hasta 1 MB")):
        w.go_to([tipo, valor])
        check(modelo.items and w.tree.currentItem() is not None, f"categoría {tipo}")
    w.go_to(["folder", "ya no existe"])
    check(modelo.items, "una carpeta que no existe enseña la raíz")

    ver(w, "curso/salud/corazon/corazon")
    check(not w.salidas and w.content.loaded.n_rows == 120, "mirar no cambia la salida")
    check(w.rows_tile.value.text() == "120" and w.columns_tile.value.text() == "4", "cifras")
    check(w.preview_model.rowCount() == 100 and
          w.preview_model.index(0, 0).data() == "30", "vista previa")
    fila = [w.columns_model.index(0, c).data() for c in range(w.columns_model.columnCount())]
    check(fila[-1] == "Edad en años", "significado de la columna")
    texto = w.info_browser.toPlainText()
    check("Pacientes con y sin enfermedad" in texto and "Una nota" in texto, "información")
    ver(w, "tablas/grande")
    check(w.rows_tile.value.text().startswith("≥"), "cifras de una parte, con ≥")
    ver(w, "tablas/mapa")
    check("mapa" in w.info_browser.toPlainText() and not w.load_button.isEnabled(),
          "un JSON que no es tabla se explica")
    ver(w, "tablas/regresion")
    check(w.load_button.isEnabled() and w.content is not None, "después se puede seguir")
    ver(w, "imagenes/animales-grande.zip")
    listas = [m for m in w.gallery.places.values() if m.icon() and not m.icon().isNull()]
    check(w.tabs.currentIndex() == 0 and len(listas) == w.gallery.count() > 0, "galería")
    w._on_category("perros")
    esperar(w)
    check(all(ruta.startswith("perros/") for ruta in w.gallery.places), "galería de una categoría")
    check(not w.salidas, "ninguna vista previa ha enviado datos")
    cerrar(w)


def prueba_cargar():
    cache = cache_nueva()
    w = crear(cache)
    esperar(w)
    ver(w, "curso/salud/corazon/corazon")
    w.load_button.click()
    check(esperar(w) and len(w.salidas) == 1 and len(w.salidas[-1]) == 120
          and w.salidas[-1].domain.class_var.name == "enfermo", "cargar")
    check(w.load_button.text() == "✓ Cargado", "el botón lo dice")
    w.columns_model.setData(w.columns_model.index(0, w.columns_model.ROLE), META, Qt.EditRole)
    esperar(w)
    check(len(w.salidas) == 2 and "edad" in [v.name for v in w.salidas[-1].domain.metas],
          "cambiar un rol rehace la salida")
    w.columns_model.setData(w.columns_model.index(0, w.columns_model.NAME), "años", Qt.EditRole)
    esperar(w)
    check("años" in [v.name for v in w.salidas[-1].domain.metas], "cambiar un nombre")
    n = len(w.salidas)
    ver(w, "tablas/regresion")
    w.columns_model.setData(w.columns_model.index(0, w.columns_model.ROLE), CLASS, Qt.EditRole)
    esperar(w)
    check(len(w.salidas) == n, "editar lo que no está cargado no envía nada")
    check(w._output_request.dataset.key.endswith("corazon"), "la salida sigue siendo la cargada")
    w.load_shown()
    esperar(w)
    check(w.salidas[-1].domain.class_var is not None and w.salidas[-1].domain.class_var.name == "a",
          "se carga con las columnas editadas")
    ver(w, "curso/salud/corazon/corazon")
    check(w.columns_model.choices[0].name == "años", "cada dataset recuerda sus columnas")
    w.reset_columns()
    check(w.columns_model.choices[0].name == "edad", "restaurar")

    ver(w, "tablas/varias.zip")
    w.member_combo.setCurrentIndex(1)
    w._on_member(1)
    esperar(w)
    check(w.request.member == "train.csv" and "x" in w.columns_model.choices[0].name, "contenido")
    w.load_shown()
    esperar(w)
    check(len(w.salidas[-1]) == 150000, "carga del contenido elegido")
    ver(w, "tablas/hojas")
    w.sheet_combo.setCurrentIndex(1)
    w._on_sheet(1)
    esperar(w)
    check(w.content.loaded.sheet == "dos", "hoja")
    ver(w, "curso/salud/corazon/corazon")
    w.format_combo.setCurrentIndex(1)
    w._on_format(1)
    esperar(w)
    check(w.request.file.format == "xlsx" and w.content is not None, "formato")

    # Mirar otra cosa no interrumpe una carga.
    cache.clear()
    GitHub.modo = "lento"
    w.show_dataset(w.catalog.datasets["tablas/regresion"])
    w.load_shown()
    n = len(w.salidas)
    check(w.load_button.text() == "Cancelar la carga", "se puede cancelar")
    w.show_dataset(w.catalog.datasets["tablas/iris"])
    esperar(w)
    check(len(w.salidas) == n + 1 and "a" in w.salidas[-1].domain
          and w.request.dataset.key == "tablas/iris", "explorar mientras se carga")
    cache.clear()
    w.load_shown()
    n = len(w.salidas)
    w.load_button.click()
    GitHub.modo = ""
    esperar(w)
    check(w.salidas[n:] == [None] and w.loaded_source is None
          and w.Information.details.is_shown(), "cancelar deja la salida vacía")

    ver(w, "tablas/roto.zip")
    w.load_shown()
    esperar(w)
    check(w.Error.failed.is_shown() and w.salidas[-1] is None, "error al cargar")
    ver(w, "imagenes/animales.zip")
    w.class_spin.setValue(4)
    esperar(w)
    w.load_shown()
    esperar(w)
    check(len(w.salidas[-1]) == 8 and not w.Error.failed.is_shown(), "imágenes por categoría")
    check(w.width() and w.columns_tile.value.text() == "6", "columnas de las imágenes cargadas")
    w._on_card_load(w.catalog.datasets["tablas/iris"])
    esperar(w)
    check(len(w.salidas[-1]) == 3, "doble clic carga")

    original = QMessageBox.question
    modulo.QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.Yes)
    w._ask_clear_cache()
    modulo.QMessageBox.question = original
    check(not cache.available(), "borrar lo descargado")
    w.send_report()
    cerrar(w)


def prueba_workflow():
    cache = cache_nueva()
    w = crear(cache)
    esperar(w)
    ver(w, "imagenes/animales.zip")
    w.class_spin.setValue(3)
    esperar(w)
    w.load_shown()
    esperar(w)
    ver(w, "curso/salud/corazon/corazon")
    w.columns_model.setData(w.columns_model.index(1, w.columns_model.TYPE), NUMERIC, Qt.EditRole)
    w.load_shown()
    esperar(w)
    ver(w, "tablas/regresion")
    ajustes = w.settingsHandler.pack_data(w)
    dominio = str(w.salidas[-1].domain)
    cerrar(w)

    import pickle
    ajustes = pickle.loads(pickle.dumps(ajustes))
    # Igual que hace Orange al guardar en texto.
    import ast
    check(ast.literal_eval(repr(ajustes)) == ajustes, "los ajustes se guardan como texto")

    otro = crear(cache, ajustes, CORTADO)
    esperar(otro)
    check(otro.salidas and otro.salidas[-1] is not None
          and str(otro.salidas[-1].domain) == dominio, "al abrir sin conexión sale lo mismo")
    check(otro.request.dataset.key == "tablas/regresion", "y se ve lo que se veía")
    cerrar(otro)

    # En otro ordenador, sin nada descargado.
    nuevo = crear(cache_nueva(), ajustes)
    esperar(nuevo)
    check(nuevo.salidas and nuevo.salidas[-1] is not None
          and str(nuevo.salidas[-1].domain) == dominio
          and nuevo.request.dataset.key == "tablas/regresion", "en otro ordenador")
    cerrar(nuevo)

    # El archivo cambia en el repositorio: se usa el descargado y se dice.
    GitHub.archivos = {**ARCHIVOS, "curso/salud/corazon/corazon.csv":
                       CORAZON.replace("30,", "31,").encode()}
    motor.refresh_catalog(LOCAL, cache, Progress())
    viejo = crear(cache, ajustes)
    esperar(viejo)
    check(str(viejo.salidas[-1].domain) == dominio and viejo.Information.details.is_shown(),
          "versión más reciente en el repositorio")
    ver(viejo, "curso/salud/corazon/corazon")
    check(viejo.load_button.text() == "Cargar", "la versión nueva se puede cargar")
    viejo.load_shown()
    esperar(viejo)
    check(viejo.salidas[-1][0]["edad"] == 31 and viejo.load_button.text() == "✓ Cargado",
          "y al cargarla sale la nueva")
    cerrar(viejo)
    # Y si desaparece, se sigue pudiendo abrir.
    GitHub.archivos = {n: d for n, d in ARCHIVOS.items() if "corazon" not in n}
    motor.refresh_catalog(LOCAL, cache, Progress())
    borrado = crear(cache, ajustes)
    esperar(borrado)
    check(borrado.salidas[-1] is not None and len(borrado.salidas[-1]) == 120,
          "un dataset borrado del repositorio se abre desde la caché")
    cerrar(borrado)
    GitHub.archivos = dict(ARCHIVOS)

    for nombre, valor in (("loaded_source", {"key": 3}), ("loaded_source", "mal"),
                          ("source_configs", {"a": 1}), ("source_configs", {
                              "tablas/regresion": {"path": 7, "members": {}}}),
                          ("place", ["folder", "nada"]), ("tree_mode", 7)):
        raro = crear(cache, {**ajustes, "loaded_source": None, nombre: valor})
        check(esperar(raro), f"ajustes raros: {nombre}")
        cerrar(raro)


def prueba_errores_de_red():
    cache = cache_nueva()
    w = crear(cache, server=CORTADO)
    esperar(w)
    check(w.Information.catalog.is_shown() and w.catalog.origin == "embedded"
          and len(w.catalog.datasets) > 900 and w.refresh_button.isEnabled(),
          "sin conexión: catálogo incluido y aviso")
    ver(w, "vega-datasets/cars")
    check("conectar" in w.info_browser.toPlainText(), "vista previa sin conexión")
    w.load_shown()
    esperar(w)
    check(w.Error.failed.is_shown() and w.salidas == [None], "carga sin conexión")
    w.server = LOCAL
    w.refresh_button.click()
    esperar(w)
    check(not w.Information.catalog.is_shown() and "tablas/iris" in w.catalog.datasets,
          "al volver la conexión se actualiza")
    cerrar(w)

    GitHub.modo = "lento"  # se cierra con todo en marcha
    for _ in range(3):
        w = crear(cache_nueva())
        app.processEvents()
        w._set_catalog(CATALOGO_LOCAL)
        w.show_dataset(CATALOGO_LOCAL.datasets["tablas/iris"])
        w.load_shown()
        app.processEvents()
        cerrar(w)
    GitHub.modo = ""
    for _ in range(100):
        app.processEvents()
        time.sleep(0.005)


def prueba_separador():
    """Las tarjetas tienen sitio de entrada y el separador se mueve en cualquier ventana."""
    w = crear(cache_nueva(), {"splitter_state": b"antiguo"})  # el ajuste de la 0.9.0
    w.show()
    esperar(w)
    s, casos = w.splitter, [None] + list(w.catalog.datasets)[:4]
    casos += [k for k, d in w.catalog.datasets.items() if d.kind == motor.IMAGES][:1]

    def tamano(alto, ancho=1100):
        w.resize(ancho, alto)
        for _ in range(4):
            app.processEvents()
        return w.height() == alto

    for clave in casos:
        if clave is not None:
            ver(w, clave)
        for alto in (520, 600, 700, 780, 1000):
            s.reset()
            cabe = tamano(alto)
            arriba, abajo = s.sizes()
            filas = w.cards.viewport().height() / vista.CARD_HEIGHT
            check(cabe and filas >= (2 if alto < 700 else 3) and abajo >= arriba,
                  f"{clave}, {alto} px: reparto inicial {s.sizes()}, {filas:.1f} filas")
            s.moveSplitter(s.height(), 1)
            mayor = s.sizes()[0]
            s.moveSplitter(0, 1)
            menor = s.sizes()[0]
            check(mayor - menor > (100 if alto < 600 else 170) and mayor > 1.15 * arriba
                  and w.cards.viewport().height() >= vista.CARD_HEIGHT,
                  f"{clave}, {alto} px: recorrido de {menor} a {mayor}, inicial {arriba}")

    tamano(900)
    s.moveSplitter(round(s.height() * 0.6), 1)
    elegido = s.share
    tamano(520)
    ver(w, casos[1])
    tamano(900)
    check(abs(s.sizes()[0] / sum(s.sizes()) - elegido) < 0.01 and abs(elegido - 0.6) < 0.02,
          "pasar por una ventana pequeña no cambia el reparto elegido")
    ajustes = w.settingsHandler.pack_data(w)
    cerrar(w)
    w = crear(cache_nueva(), ajustes)
    w.show()
    esperar(w)
    tamano(900)
    check(abs(w.splitter.share - elegido) < 1e-9, "el reparto se guarda con el workflow")
    QTest.mouseDClick(w.splitter.handle(1), Qt.LeftButton)
    check(w.splitter.share == modulo.CARDS_SHARE, "doble clic en el separador: el reparto inicial")
    cerrar(w)
    for malo in ("x", 0.0, 7.5, None, float("nan")):
        w = crear(cache_nueva(), {"cards_share": malo})
        check(w.splitter.share == modulo.CARDS_SHARE, f"reparto guardado no válido: {malo!r}")
        cerrar(w)


def prueba_ancha():
    """Miles de columnas: la vista previa no las prepara todas."""
    nombres = [f"g{i}" for i in range(20000)]
    texto = ",".join(nombres) + "\n" + "\n".join(
        ",".join("01"[(i + j) % 2] for i in range(20000)) for j in range(6)) + "\n"

    def prueba(cat):
        w = crear(cache_nueva())
        esperar(w)
        inicio = time.time()
        ver(w, "tablas/ancha")
        check(w.preview_model.columnCount() == 20000 and time.time() - inicio < 25,
              f"tabla de 20.000 columnas en {time.time() - inicio:.1f} s")
        check(len(w.preview_model.cells.columns) < 200, "solo se preparan las columnas visibles")
        check(w.columns_model.choices[5].type == NUMERIC, "los recuentos son números")
        cerrar(w)
    con_archivo("tablas/ancha.csv", texto.encode(), prueba)


PRUEBAS = (prueba_catalogo, prueba_tablas, prueba_zip, prueba_imagenes, prueba_cache,
           prueba_explorar, prueba_cargar, prueba_workflow, prueba_errores_de_red, prueba_separador,
           prueba_ancha)

if __name__ == "__main__":
    for prueba in PRUEBAS:
        inicio = time.time()
        try:
            prueba()
        except Exception:  # pylint: disable=broad-except
            check(False, f"{prueba.__name__}:\n{traceback.format_exc()}")
        for texto in excepciones:
            check(False, f"excepción en {prueba.__name__}:\n{texto}")
        excepciones.clear()
        print(f"{prueba.__name__}: {time.time() - inicio:.1f} s", flush=True)
    servidor.shutdown()
    shutil.rmtree(TEMPORAL, ignore_errors=True)
    print(f"{total - fallos} de {total} comprobaciones correctas")
    sys.stdout.flush()
    os._exit(1 if fallos else 0)
