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

from AnyQt.QtCore import QT_VERSION, QCoreApplication, QEvent, QPoint, Qt, QUrl
from AnyQt.QtGui import QGuiApplication
from AnyQt.QtTest import QTest
from AnyQt.QtWidgets import QApplication, QMessageBox
from Orange.data import DiscreteVariable, StringVariable

from orangecontrib.orange_gualbe_toolbox.widgets import _gds_book as libro
from orangecontrib.orange_gualbe_toolbox.widgets import _gds_engine as motor
from orangecontrib.orange_gualbe_toolbox.widgets import _gds_panel as panel
from orangecontrib.orange_gualbe_toolbox.widgets import _gds_view as vista
from orangecontrib.orange_gualbe_toolbox.widgets import owgualbedatasets as modulo
from orangecontrib.orange_gualbe_toolbox.widgets._fileimport import (
    CATEGORICAL, CLASS, META, NUMERIC, TEXT, ImportCancelled, ImportFailure, Options, Progress,
)

warnings.simplefilter("ignore")
# Con un nombre: el navegador de Qt aborta si la lista está vacía.
app = QApplication.instance() or QApplication(["pruebas"])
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
    paginas = {}          # las del libro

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
        if ruta.startswith("/libro/"):
            pagina = self.paginas.get(ruta[len("/libro/"):])
            if pagina is None:
                return self.responde(404)
            etag = '"%s"' % hashlib.sha1(pagina.encode()).hexdigest()
            if self.headers.get("If-None-Match") == etag:
                return self.responde(304)
            return self.responde(200, pagina.encode(), ETag=etag)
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
LOCAL = motor.Server(tree=BASE + "tree", raw=BASE + "raw/", web="https://example.org/",
                     book=BASE + "libro/")
CORTADO = motor.Server(tree="http://127.0.0.1:9/tree", raw="http://127.0.0.1:9/raw/",
                       web="https://example.org/", book="http://127.0.0.1:9/libro/")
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
        or w.catalog_worker.task is not None or w.book_worker.task is not None or any(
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


# ------------------------------------------------------------------- libro ----

GH = "https://github.com/gualbe/datasets/blob/main/curso/"
RAW = "https://raw.githubusercontent.com/gualbe/datasets/main/curso/"


def nodo(nombre, x, y):
    return (f'<circle cx="{x}" cy="{y}" r="22" fill="#fff"><title>{nombre}</title></circle>'
            f'<circle cx="{x}" cy="{y}" r="13" fill="#000"/>')


def flecha(x1, y1, x2, y2, rotulo=""):
    """Como las dibuja el libro: curvas de lado a lado y rectas entre los de una columna."""
    if x1 == x2:
        d, x, y = f"M{x1},{y1 + 42.0} L{x2},{y2 - 26.0}", x1 + 16.6, (y1 + y2) / 2 + 10.5
    else:
        d = f"M{x1 + 24.0},{y1} C{x1 + 70},{y1} {x2 - 70},{y2} {x2 - 26.0},{y2}"
        x, y = (x1 + x2) / 2 - 1, (y1 + y2) / 2 - 2.5
    texto = f'<text x="{x}" y="{y}" font-size="9.5" fill="#55636f">{rotulo}</text>' if rotulo else ""
    return f'<path d="{d}" fill="none" marker-end="url(#pa)"/>', texto


def ficha(numero, titulo, archivos, diccionario, dibujo, pasos, addon="Ninguno", extra=""):
    """Una página inventada con el mismo formato que las del libro."""
    filas = "".join(f"<tr>\n<td><code>{n}</code></td>\n<td class=\"n\">{f}</td>\n<td class=\"n\">{e}</td>"
                    "<td></td></tr>" for n, f, e in archivos)
    tablas = "".join(
        f'<table class="dic"><caption>Columnas de <code>{n}</code> (valores)</caption><thead><tr><th>'
        "Columna</th></tr></thead><tbody>" + "".join(
            f'<tr class="{"tgt" if o else ""}"><td class="c">{c}'
            + ('<span class="role">objetivo</span>' if o else "")
            + f'</td><td class="t">numérica</td><td>{s}</td><td class="v">1</td></tr>'
            for c, o, s in columnas) + "</tbody></table>" for n, columnas in diccionario)
    secciones = "".join(
        f'<div class="sec"><div class="sn">{i}</div><div class="body"><h4><span class="sn-in">{i}</span>'
        f"{t}</h4>{c}</div></div>" for i, (t, c) in enumerate((
            ("Descripción", "<p>La columna <code>edad</code> y el valor <code>0</code>. Prueba "
             "<strong>Rank</strong> y <em>Inventado</em>.</p>"),
            ("Fuente", '<a href="https://example.org/a?b=1&amp;c=2">Fuente</a>'),
            ("Variable objetivo", "<p>x</p>"), ("Diccionario", tablas), ("Al modelar", "<p>y</p>"),
            ("Flujo", f'<div class="pipe"><svg class="viz">{dibujo}</svg></div><ol>'
             + "".join(f"<li>{p}</li>" for p in pasos) + "</ol>"), ("Más", extra)), 1))
    return (
        '<!DOCTYPE html><html><head><title>t</title><script src="../../assets/app.js"></script></head>'
        '<body><nav><a href="../../">menú de la web</a></nav><main id="contenido">'
        f'<article class="ficha" id="x"><div class="fn">{numero}</div><h3>{titulo}</h3>'
        f'<script>alert(1)</script><p onclick="alert(2)">Hola.</p>'
        f'<dl class="facts"><div><dt>Add-on de Orange</dt><dd>{addon}</dd></div></dl>'
        f'<table class="files"><thead><tr><th>Fichero</th></tr></thead><tbody>{filas}</tbody></table>'
        f'<div class="rx multi"><h4>Radiografía</h4><svg><text>g</text></svg></div>{secciones}</article>'
        '<nav class="pn"><a class="next" href="../../fichas/anforas/">Siguiente</a>'
        '<a href="../../fichas/lejana/">Otra</a><a href="../../capitulos/02/">Capítulo</a></nav>'
        '<footer class="pie">© autor</footer></main></body></html>')


def dibujo(nodos, flechas):
    partes = [flecha(*nodos[a][1:], *nodos[b][1:], r) for a, b, r in flechas]
    return "".join(d for d, _ in partes) + "".join(t for _, t in partes) + \
        "".join(nodo(*n) for n in nodos)


FLUJO = dibujo(
    [("Datasets", 56.0, 138.0), ("Distributions", 198.5, 52.0), ("Preprocess", 198.5, 138.0),
     ("Logistic Regression", 341.0, 52.0), ("Test and Score", 483.5, 138.0), ("Nomogram", 483.5, 52.0),
     ("Hierarchical Clustering", 341.0, 224.0), ("Widget Inventado", 626.0, 224.0)],
    [(0, 1, "Data"), (0, 2, ""), (2, 3, ""), (2, 4, "Preprocessed Data"), (3, 4, "Learner"),
     (3, 5, "Model"), (2, 6, ""), (6, 7, "Selected Data")])
FICHA = ficha(
    "2.02", "Corazón &amp; más",
    [("corazon", "120 × 4", f'<a href="{GH}salud/corazon/corazon.csv">CSV</a> · '
      f'<a href="{RAW}salud/corazon/corazon.xlsx">XLSX</a>')],
    [("corazon", [("edad", False, "Años"), ("sexo", False, "Sexo"), ("a &gt; b", False, "No está"),
                  ("enfermo", True, "Clase")])],
    FLUJO, ["<strong>Datasets</strong> → «Corazón».", "<strong>Rank</strong>: <ul><li>uno</li><li>dos</li>"
            "</ul>", "<strong>Nomogram</strong> con <code>edad</code>."], "Uno &amp; Dos")
FICHA_FOTOS = ficha(
    "11.01", "Ánforas",
    [("anforas", "5 × 3", f'<a href="{GH}fotos/anforas/anforas.csv">CSV</a>'),
     ("anforas_imagenes.zip", "6 imágenes", f'<a href="{RAW}fotos/anforas/anforas_imagenes.zip">ZIP</a>')],
    [("anforas", [("Altura", False, "cm"), ("Tipo", True, "Tipo")])],
    dibujo([("Import Images", 56.0, 138.0), ("File", 56.0, 224.0), ("Merge Data", 198.5, 138.0),
            ("Data Table", 198.5, 224.0)], [(0, 2, "Data"), (1, 2, "Extra Data"), (2, 3, "")]),
    ["<strong>Import Images</strong>."])
PAGINAS = {
    "sitemap.xml": "<urlset>" + "".join(f"<url><loc>https://x/fichas/{s}/</loc></url>"
                                        for s in ("corazon", "anforas", "lejana")) + "</urlset>",
    "assets/estilo.css": "@font-face { src: url(x) } .marca { color: red }",
    "fichas/corazon/": FICHA, "fichas/anforas/": FICHA_FOTOS}


def con_libro(prueba):
    """Las demás pruebas no tienen libro: así no arrancan un navegador cada vez."""
    def ejecutar():
        GitHub.paginas = dict(PAGINAS)
        try:
            prueba()
        finally:
            GitHub.paginas = {}
    ejecutar.__name__ = prueba.__name__
    return ejecutar


@con_libro
def prueba_libro():
    """El índice, la descarga y la lectura de las fichas, sin ventanas."""
    inicio = len(GitHub.peticiones)
    cache = cache_nueva()
    cat = motor.refresh_catalog(LOCAL, cache, Progress())
    corazon, csv, fotos = ("curso/salud/corazon/corazon", "curso/fotos/anforas/anforas",
                           "curso/fotos/anforas/anforas_imagenes.zip")
    check(cat.tutorials == {corazon: "corazon", csv: "anforas", fotos: "anforas"},
          f"datasets con ficha: {cat.tutorials}")
    check(motor.stored_catalog(cache).tutorials == cat.tutorials, "se recuerda al volver a abrir")
    check(motor.refresh_catalog(LOCAL, cache, Progress()) is None, "sin cambios no hay catálogo nuevo")
    GitHub.paginas["sitemap.xml"] = "<loc>https://x/fichas/anforas/</loc>"
    nuevo = motor.refresh_catalog(LOCAL, cache, Progress())
    check(nuevo is not None and set(nuevo.tutorials) == {csv, fotos}, "el libro cambia, el repositorio no")
    del GitHub.paginas["sitemap.xml"]
    check(motor.refresh_catalog(LOCAL, cache, Progress()) is None
          and set(motor.stored_catalog(cache).tutorials) == {csv, fotos},
          "si el libro no responde, vale lo que se sabía")
    GitHub.paginas["sitemap.xml"] = PAGINAS["sitemap.xml"]
    incluido = motor.stored_catalog(cache_nueva())
    check(len(incluido.tutorials) > 190 and len(set(incluido.tutorials.values())) > 130,
          "la lista incluida en el paquete")

    solo = cat.only(cat.tutorials)
    check(set(solo.datasets) == set(cat.tutorials) and "tablas" not in solo.folders
          and set(solo.folders) == {"", "curso", "curso/salud", "curso/salud/corazon", "curso/fotos",
                                    "curso/fotos/anforas"}
          and len(solo.root.all_datasets()) == 3 and len(cat.folders) > len(solo.folders),
          "solo lo que tiene ficha, y el catálogo original intacto")
    check(cat.only(()).root.all_datasets() == [], "sin ninguna ficha")

    paginas = list(libro.fetch_tutorial("corazon", LOCAL, cache, Progress()))
    check(len(paginas) == 1, "la primera vez, solo la de la web")
    t, estilo = paginas[0]
    check((t.title, t.number, t.addon) == ("Corazón & más", "2.02", "Uno & Dos"), "título y add-on")
    check([f.paths for f in t.files] == [["curso/salud/corazon/corazon.csv",
                                         "curso/salud/corazon/corazon.xlsx"]], "archivos")
    check([(c.name, c.target) for c in t.tables[0][1]] == [
        ("edad", False), ("sexo", False), ("a > b", False), ("enfermo", True)], "columnas")
    check([(a, b, r) for a, b, r in t.flow.links] == [
        (0, 1, "Data"), (0, 2, ""), (2, 3, ""), (2, 4, "Preprocessed Data"), (3, 4, "Learner"),
        (3, 5, "Model"), (2, 6, ""), (6, 7, "Selected Data")], f"flujo: {t.flow.links}")
    check(t.flow.sources() == [0] and len(t.steps) == 3 and "<li>dos</li>" in t.steps[1],
          "pasos, también con listas dentro")
    vertical = libro.parse_flow(dibujo(
        [("A", 100.0, 52.0), ("B", 100.0, 138.0), ("C", 100.0, 224.0)], [(0, 1, "x"), (1, 2, "")]))
    check(vertical.links == [(0, 1, "x"), (1, 2, "")], f"flechas verticales: {vertical.links}")

    pagina = libro.compose(t, estilo, frozenset({"rank", "nomogram", "file", "datasets"}),
                           {"cargar-0": ("<Hecho>", "gb done"), "paso-1": ("✓", "paso hecho")})
    for trozo, texto in (
            ("alert(", "sin scripts de la página"), ("onclick", "sin manejadores"),
            ("menú de la web", "sin el menú"), ("@font-face", "sin tipografías"), ("../../", "sin rutas "
             "relativas"), ("gualbe:widget/Inventado\"", "lo que no es un widget no se puede añadir"),
            ("gualbe:widget/Datasets\"><strong", "los que abren datos no se ofrecen en el texto")):
        check(trozo not in pagina, texto)
    for trozo, texto in (
            ('href="gualbe:rol/0-3"', "roles"), ('href="gualbe:flujo/"', "botón del flujo"),
            ('href="gualbe:widget/Rank"', "widgets del texto"), ('href="gualbe:ficha/anforas"', "otra ficha"),
            (f'href="{BASE}libro/capitulos/02/"', "capítulos a la web"), ("© autor", "autoría"),
            ('href="https://example.org/a?b=1&amp;c=2"', "enlaces externos"),
            ('class="gb done" href="gualbe:cargar/0">&lt;Hecho&gt;<', "estado inicial"),
            ('class="paso hecho"', "paso hecho"), ("Añade 7 widgets", "cuántos se añaden"),
            ('<a class="col" href="gualbe:columna/0-0"><code>edad</code></a>', "columnas en el texto")):
        check(trozo in pagina, f"ficha adaptada: {texto}")
    check(pagina.count("<code>0</code>") == 1 and "<a class=\"col\" href=\"gualbe:columna/0-0\"><code>0"
          not in pagina, "un valor no es una columna")
    simple = libro.compose(t, estilo, frozenset(), {}, rich=False)
    check("<svg" not in simple and "gualbe:flujo/" in simple and "<script" not in simple, "sin gráficos")
    check(libro.read_order("gualbe:widget/Test%20%26%20Score%2F") == ("widget", "Test & Score/")
          and libro.read_order("https://x/") is None, "órdenes")
    nota = libro.steps_markdown(t)
    check(nota.startswith("**2.02 Corazón & más**") and "3. **Nomogram** con edad." in nota
          and nota.endswith(t.url), "la nota del lienzo")

    # Una ficha con otro formato pierde botones, no se rompe.
    raro = libro.parse_page("<article><h3>Nada</h3></article>", "x", "https://x/fichas/x/")
    check(raro.title == "Nada" and "Nada" in libro.compose(raro), "ficha con otro formato")
    check(falla(lambda: libro.parse_page("<html></html>", "x", "y"), "formato"), "no es una ficha")

    antes = len(GitHub.peticiones)
    check(len(list(libro.fetch_tutorial("corazon", LOCAL, cache, Progress()))) == 1
          and len(GitHub.peticiones) == antes, "recién leída no se vuelve a pedir")
    check(list(libro.fetch_tutorial("corazon", CORTADO, cache, Progress()))[0][0].title
          == "Corazón & más", "sin conexión, la guardada")
    guardada = cache.read_json("book/corazon.json")
    cache.write_json("book/corazon.json", {**guardada, "checked": 0})
    check(len(list(libro.fetch_tutorial("corazon", LOCAL, cache, Progress()))) == 1
          and cache.read_json("book/corazon.json")["checked"] > 0, "si no ha cambiado, no se repite")
    cache.write_json("book/corazon.json", {**guardada, "checked": 0})
    GitHub.paginas["fichas/corazon/"] = FICHA.replace("Hola.", "Adiós.")
    dos = list(libro.fetch_tutorial("corazon", LOCAL, cache, Progress()))
    check(len(dos) == 2 and "Hola." in dos[0][0].body and "Adiós." in dos[1][0].body,
          "primero la guardada y luego la nueva")
    check(falla(lambda: list(libro.fetch_tutorial("lejana", LOCAL, cache, Progress())), "ya no está"),
          "ficha retirada")
    check(falla(lambda: list(libro.fetch_tutorial("anforas", CORTADO, cache, Progress())), "conectar"),
          "sin conexión y sin guardar")
    agentes = {p[2] for p in GitHub.peticiones[inicio:]}
    check(agentes == {motor.USER_AGENT}, f"peticiones sin datos personales: {agentes}")


def en_pagina(w, codigo):
    """El resultado de un código en la página del navegador integrado."""
    salida = []
    w.book_panel.view.page().runJavaScript(codigo, 0, lambda valor: salida.append(valor))
    limite = time.time() + 5
    while not salida and time.time() < limite:
        app.processEvents()
        time.sleep(0.005)
    return salida[0] if salida else None


def pausa(segundos):
    limite = time.time() + segundos
    while time.time() < limite:
        app.processEvents()
        time.sleep(0.005)


def pulsa(w, enlace):
    """Un clic de ratón en un enlace de la ficha."""
    vista_ = w.book_panel.view
    if vista_.rich:
        punto = en_pagina(w, "(() => { const e = document.querySelector('a[href=\"" + enlace + "\"]');"
                             "if (!e) return ''; e.scrollIntoView({block: 'center'});"
                             "const r = e.getClientRects()[0];"
                             "return (r.left + r.width / 2) + ' ' + (r.top + r.height / 2); })()")
        check(bool(punto), f"está el enlace {enlace}")
        if not punto:
            return
        pausa(0.15)
        x, y = (int(float(v)) for v in punto.split())
        QTest.mouseClick(vista_.focusProxy() or vista_, Qt.LeftButton, Qt.NoModifier, QPoint(x, y))
        pausa(0.3)
    else:
        check(f'href="{enlace.replace("&", "&amp;")}"' in vista_.toHtml(), f"está el enlace {enlace}")
        vista_.anchorClicked.emit(QUrl(enlace))
    esperar(w)


def rotulo(w, nombre):
    """El texto de un control, tal como se ve en la página."""
    if w.book_panel.view.rich:
        return en_pagina(w, f"document.getElementById('{nombre}').textContent")
    texto = w.book_panel._state[nombre][0]
    return texto if texto in w.book_panel.view.toPlainText() else None


def espera_pagina(w):
    """Hasta que la página está puesta y sus controles dicen lo que tienen que decir."""
    esperar(w)
    panel_ = w.book_panel
    if panel_.tutorial is None or not panel_.view.rich:
        return
    limite = time.time() + 15
    while time.time() < limite:
        esperado = {nombre: texto for nombre, (texto, _) in panel_._state.items()}
        if en_pagina(w, "JSON.stringify(Object.fromEntries(" + json.dumps(list(esperado)) + ".map("
                     "n => [n, (document.getElementById(n) || {}).textContent])))") \
                == json.dumps(esperado, ensure_ascii=False, separators=(",", ":")):
            return
        time.sleep(0.01)
    check(False, "la página no refleja el estado del widget")


@con_libro
def prueba_tutorial():
    """El panel, con el navegador integrado y sin él."""
    corazon = "curso/salud/corazon/corazon"
    abiertos = []
    original = panel.QDesktopServices.openUrl
    abrir = staticmethod(lambda url: abiertos.append(url.toString()))
    panel.QDesktopServices.openUrl = modulo.QDesktopServices.openUrl = abrir
    clase = panel.BookPanel.view_class
    # Sin pantalla, el navegador de Qt 6.8 cierra el programa: ahí solo se prueba el de texto.
    con_navegador = panel.WebView is not None and (
        QGuiApplication.platformName() != "offscreen" or QT_VERSION < 0x060800)
    print(f"prueba_tutorial: con navegador integrado: {'sí' if con_navegador else 'no'}")
    try:
        for vista_ in (panel.WebView, panel.TextView)[0 if con_navegador else 1:]:
            panel.BookPanel.view_class = vista_
            quien = vista_.__name__
            w = crear(cache_nueva())
            esperar(w)
            check(w.book_panel.view is None, f"{quien}: con la ventana cerrada no se abre nada")
            w.show()
            esperar(w)
            check(w.book_panel.isVisible() and "Elige un dataset" in w.book_panel.hint_label.text()
                  and w.book_panel.view is None, f"{quien}: al empezar, una explicación")
            ver(w, "tablas/iris")
            check("no tiene tutorial" in w.book_panel.hint_label.text()
                  and w.book_panel.hint_button.isVisible(), f"{quien}: dataset sin ficha")
            w.show_dataset(w.catalog.datasets[corazon])
            espera_pagina(w)
            check(w.book_panel.tutorial is not None and w.book_panel.tutorial.slug == "corazon"
                  and w.book_panel.stack.currentWidget() is w.book_panel.view, f"{quien}: la ficha")
            check(rotulo(w, "rol-0-0") == "Atributo ▾" and rotulo(w, "rol-0-3") == "Clase ▾"
                  and w.book_panel._state["rol-0-2"][1] == "rol off", f"{quien}: roles actuales")
            check(w.salidas == [], f"{quien}: mirar la ficha no cambia la salida")
            pulsa(w, "gualbe:cargar/0")
            check(w.salidas and len(w.salidas[-1]) == 120 and rotulo(w, "cargar-0") == "✓ Cargado",
                  f"{quien}: cargar desde la ficha")
            pulsa(w, "gualbe:columna/0-1")
            check({i.column() for i in w.preview_view.selectionModel().selectedIndexes()} == {1}
                  and w.tabs.currentWidget() is w.preview_view, f"{quien}: localizar una columna")
            pulsa(w, "gualbe:columna/0-2")
            check("no está en los datos" in w.book_panel.notice.text(), f"{quien}: columna que falta")
            w._set_role(1, META)
            esperar(w)
            check([v.name for v in w.salidas[-1].domain.metas] == ["dolor", "sexo"]
                  or "sexo" in [v.name for v in w.salidas[-1].domain.metas], f"{quien}: cambiar el rol")
            check(rotulo(w, "rol-0-1") == "Meta ▾", f"{quien}: y la ficha lo dice")
            pulsa(w, "gualbe:flujo/")
            check("dentro de un workflow" in w.book_panel.notice.text(), f"{quien}: sin lienzo lo dice")
            w._on_book("paso", "1")
            w._on_book("paso", "2")
            w._on_book("paso", "1")
            check(w.steps_done == {"corazon": [2]}, f"{quien}: pasos hechos")
            pulsa(w, "https://example.org/a?b=1&c=2")
            check(abiertos[-1:] == ["https://example.org/a?b=1&c=2"]
                  and w.book_panel.tutorial.slug == "corazon", f"{quien}: enlaces externos, fuera")
            pulsa(w, "gualbe:ficha/lejana")
            check(abiertos[-1].endswith("fichas/lejana/"), f"{quien}: ficha sin dataset, a la web")
            pulsa(w, "gualbe:ficha/anforas")
            espera_pagina(w)
            check(w.request.dataset.key == "curso/fotos/anforas/anforas"
                  and w.book_panel.tutorial.slug == "anforas", f"{quien}: enlace a otra ficha")
            pulsa(w, "gualbe:ver/1")
            check(w.request.dataset.key.endswith("anforas_imagenes.zip")
                  and w.book_panel._state["ver-1"][0] == "A la vista", f"{quien}: ver otro archivo")
            for orden in (("ver", "9"), ("rol", "7-7"), ("columna", "x"), ("paso", ""), ("nada", "1"),
                          ("cargar", "-1")):
                w._on_book(*orden)
            esperar(w)
            ajustes = w.settingsHandler.pack_data(w)
            w.book_panel.close_button.click()
            check(not w.book_panel.isVisible() and not w.show_book and not w.book_button.isChecked(),
                  f"{quien}: ocultar el tutorial")
            antes = len(GitHub.peticiones)
            w.show_dataset(w.catalog.datasets[corazon])
            esperar(w)
            check(not any("/libro/" in p[0] for p in GitHub.peticiones[antes:]),
                  f"{quien}: oculto no pide páginas")
            w.book_button.click()
            espera_pagina(w)
            check(w.book_panel.isVisible() and w.book_panel.tutorial.slug == "corazon",
                  f"{quien}: volver a enseñarlo")
            cerrar(w)
            w = crear(cache_nueva(), ajustes)
            w.show()
            espera_pagina(w)
            check(w.steps_done == {"corazon": [2]} and w.book_panel.tutorial is not None
                  and w.book_panel.tutorial.slug == "anforas", f"{quien}: al abrir el workflow")
            cerrar(w)
    finally:
        panel.BookPanel.view_class = clase
        panel.QDesktopServices.openUrl = modulo.QDesktopServices.openUrl = original

    # Sin conexión: se explica y se puede reintentar.
    panel.BookPanel.view_class = panel.TextView
    w = crear(cache_nueva())
    w.show()
    esperar(w)
    w.server = CORTADO
    ver(w, corazon)
    check("No se puede conectar" in w.book_panel.hint_label.text()
          and w.book_panel.hint_button.text() == "Reintentar", "tutorial sin conexión")
    w.server = LOCAL
    w.book_panel.hint_button.click()
    esperar(w)
    check(w.book_panel.tutorial is not None, "reintentar")

    # El filtro.
    w.go_to(["folder", "tablas"])
    todos = w.tree.topLevelItem(0).text(1)
    w.only_button.click()
    check(w.only_book and w.place == ["folder", "curso"] and w.tree.topLevelItem(0).text(1) == "3"
          and w.only_button.text() == "✓ Solo con tutorial (3)",
          f"filtro: entra donde hay tutoriales {w.place}")
    w.search_edit.setText("anforas")
    w._show_place()
    check({d.key for d in w.cards.model().items} == {k for k in w.catalog.tutorials if "anforas" in k},
          "buscar dentro del filtro")
    w.mode_group.button(modulo.CATEGORIES).click()
    w.go_to(["kind", motor.TABLE])
    check(len(w.cards.model().items) == 2, "categorías con el filtro")
    w.go_to(["kind", motor.ARCHIVE])
    w._filter_catalog()
    check(w.place[0] == "folder", "una categoría vacía no se queda abierta")
    ajustes = w.settingsHandler.pack_data(w)
    w.only_button.click()
    check(not w.only_book and len(w.explored.datasets) == len(w.catalog.datasets), "quitar el filtro")
    w.mode_group.button(modulo.FOLDERS).click()
    check(w.tree.topLevelItem(0).text(1) == todos, "y vuelve todo")
    ver(w, "tablas/iris")
    w.book_panel.hint_button.click()
    check(w.only_book and w.only_button.isChecked(), "del aviso al filtro")
    cerrar(w)
    w = crear(cache_nueva(), ajustes)
    esperar(w)
    check(w.only_button.isChecked() and len(w.explored.datasets) == 3, "el filtro se guarda")
    cerrar(w)
    for malo in ({"steps_done": 3}, {"steps_done": {"corazon": "x"}}, {"main_share": "x"},
                 {"main_share": 4.0}, {"show_book": None}, {"only_book": "si"}):
        w = crear(cache_nueva(), malo)
        w.show()
        esperar(w)
        ver(w, corazon)
        check(w.book_panel.tutorial is not None or not w.show_book, f"ajustes raros: {malo}")
        check(w.minimumSizeHint().width() <= 1100, "cabe en una pantalla pequeña")
        cerrar(w)
    panel.BookPanel.view_class = clase


@con_libro
def prueba_lienzo():
    """Montar el flujo en un lienzo de verdad, y quitarlo con un solo «Deshacer»."""
    from importlib.metadata import EntryPoint

    from Orange.canvas.config import Config
    from orangecanvas import config
    from orangecanvas.document.schemeedit import SchemeEditWidget
    from orangecanvas.registry import WidgetRegistry
    from orangecanvas.registry.qt import QtWidgetRegistry
    from orangewidget.workflow.discovery import WidgetDiscovery
    from orangewidget.workflow.widgetsscheme import WidgetsScheme

    config.set_default(Config())
    config.data_dir = lambda: TEMPORAL
    registro = WidgetRegistry()
    WidgetDiscovery(registro).run([
        EntryPoint("Orange", "Orange.widgets", "orange.widgets"),
        EntryPoint("Toolbox", "orangecontrib.orange_gualbe_toolbox.widgets", "orange.widgets")])
    registro = QtWidgetRegistry(registro)
    propio = next(d for d in registro.widgets() if d.name == "Gualbe Datasets")
    modulo.OWGualbeDatasets.server = LOCAL
    modulo.OWGualbeDatasets.cache_folder = cache_nueva().root
    clase, panel.BookPanel.view_class = panel.BookPanel.view_class, panel.TextView
    preguntas, pregunta = [], QMessageBox.question
    respuesta = [QMessageBox.Yes]
    QMessageBox.question = staticmethod(lambda *a: (preguntas.append(a[2]), respuesta[0])[1])

    def lienzo(clave):
        editor = SchemeEditWidget()
        editor.setRegistry(registro)
        esquema = WidgetsScheme()
        esquema.widget_manager.set_creation_policy(esquema.widget_manager.OnDemand)
        editor.setScheme(esquema)
        yo = editor.createNewNode(propio, position=(200, 200))
        w = esquema.widget_for_node(yo)
        w.show()
        esperar(w)
        w.show_dataset(w.catalog.datasets[clave])
        esperar(w)
        return editor, esquema, yo, w

    def enlaces(esquema):
        return {(e.source_node.title, e.source_channel.name, e.sink_node.title, e.sink_channel.name)
                for e in esquema.links}

    def separados(esquema):
        cajas = [lienzo_.NODE.translated(*n.position) for n in esquema.nodes]
        cajas += [lienzo_._annotation_rect(a) for a in esquema.annotations]
        return not any(a.intersects(b) for i, a in enumerate(cajas) for b in cajas[i + 1:])

    from orangecontrib.orange_gualbe_toolbox.widgets import _gds_canvas as lienzo_
    try:
        editor, esquema, yo, w = lienzo("curso/salud/corazon/corazon")
        check(w.book_panel.tutorial is not None and "gualbe:widget/Rank" in w.book_panel.view.toHtml(),
              "los widgets instalados se pueden añadir desde el texto")
        respuesta[0] = QMessageBox.No
        w._on_book("flujo", "")
        check(len(esquema.nodes) == 1 and "Widget Inventado" in preguntas[-1]
              and "Uno & Dos" in preguntas[-1], f"falta un widget: se pregunta {preguntas}")
        respuesta[0] = QMessageBox.Yes
        w._on_book("flujo", "")
        esperar(w)
        esperado = {
            ("Gualbe Datasets", "Data", "Distributions", "Data"),
            ("Gualbe Datasets", "Data", "Preprocess", "Data"),
            ("Preprocess", "Preprocessed Data", "Logistic Regression", "Data"),
            ("Logistic Regression", "Learner", "Test and Score", "Learner"),
            ("Logistic Regression", "Model", "Nomogram", "Classifier"),
            ("Preprocess", "Preprocessed Data", "Test and Score", "Data"),
            ("Preprocess", "Preprocessed Data", "Distances", "Data"),
            ("Distances", "Distances", "Hierarchical Clustering", "Distances")}
        reales = {tuple(x.replace(" & ", " and ") for x in e) for e in enlaces(esquema)}
        check(reales == esperado, f"enlaces del flujo: {reales ^ esperado}")
        check(len(esquema.nodes) == 8 and separados(esquema), "widgets y nota sin solaparse")
        check(len(esquema.annotations) == 1 and "Corazón & más" in esquema.annotations[0].content
              and esquema.annotations[0].content_type == "text/markdown", "nota con los pasos")
        check(w._output is not None and len(w._output.table) == 120, "y los datos se cargan solos")
        check("7 widgets y 8 enlaces" in w.book_panel.notice.text()
              and "Widget Inventado" in w.book_panel.notice.text(), w.book_panel.notice.text())
        w._on_book("flujo", "")
        check(len(esquema.nodes) == 15 and separados(esquema), "montarlo otra vez: en otro sitio")
        editor.undoStack().undo()
        editor.undoStack().undo()
        check(len(esquema.nodes) == 1 and not esquema.links and not esquema.annotations,
              "cada flujo se deshace de una vez")
        w._add_widget("Rank")
        check(enlaces(esquema) == {("Gualbe Datasets", "Data", "Rank", "Data")} and separados(esquema),
              "añadir un widget suelto")
        w._add_widget("Rank")
        check(len(esquema.nodes) == 3 and separados(esquema)
              and len({n.title for n in esquema.nodes}) == 3, "y otro, sin pisar el primero")
        w.onDeleteWidget()
        editor.deleteLater()

        # Imágenes y tabla: este widget se queda con lo que enseña y se añade otro para lo demás.
        for clave, otro in (("curso/fotos/anforas/anforas", "anforas_imagenes.zip"),
                            ("curso/fotos/anforas/anforas_imagenes.zip", "anforas.csv")):
            editor, esquema, yo, w = lienzo(clave)
            w._on_book("flujo", "")
            esperar(w)
            segundo = [n for n in esquema.nodes if n is not yo and n.description is propio]
            check(len(segundo) == 1 and len(esquema.nodes) == 4 and len(esquema.links) == 3
                  and separados(esquema), f"{clave}: otro Gualbe Datasets")
            otro_w = esquema.widget_for_node(segundo[0])
            esperar(otro_w)
            check(otro_w._output is not None
                  and otro_w._output_request.file.blob.path.endswith(otro)
                  and w._output_request.dataset.key == clave, f"{clave}: cada uno con sus datos")
            canales = {e.source_node is yo: e.sink_channel.name for e in esquema.links
                       if e.sink_node.title == "Merge Data"}
            check(canales == {clave.endswith(".zip"): "Data", not clave.endswith(".zip"): "Extra Data"},
                  f"{clave}: cada uno por su entrada {canales}")
            for uno in (w, otro_w):
                uno.onDeleteWidget()
            editor.deleteLater()

        # El dibujo pide un archivo que no es de la ficha: otro widget, vacío, y se dice.
        GitHub.paginas["fichas/anforas/"] = FICHA_FOTOS.replace("<title>Import Images", "<title>File")
        modulo.OWGualbeDatasets.cache_folder = cache_nueva().root
        editor, esquema, yo, w = lienzo("curso/fotos/anforas/anforas")
        w._on_book("flujo", "")
        esperar(w)
        otro_w = esquema.widget_for_node(next(
            n for n in esquema.nodes if n is not yo and n.description is propio))
        esperar(otro_w)
        check(otro_w._output is None and otro_w.request is None and w._output is not None
              and len(esquema.links) == 3 and "vacío" in w.book_panel.notice.text(),
              f"archivo que pone el usuario: {w.book_panel.notice.text()}")
        for uno in (w, otro_w):
            uno.onDeleteWidget()
        editor.deleteLater()
        app.processEvents()
    finally:
        QMessageBox.question = pregunta
        panel.BookPanel.view_class = clase


PRUEBAS = (prueba_catalogo, prueba_tablas, prueba_zip, prueba_imagenes, prueba_cache,
           prueba_libro, prueba_tutorial, prueba_lienzo, prueba_explorar, prueba_cargar,
           prueba_workflow, prueba_errores_de_red, prueba_separador, prueba_ancha)

if __name__ == "__main__":
    # Sin argumentos, todas; o solo las que se nombren: `test_gualbedatasets.py prueba_libro`.
    for prueba in [p for p in PRUEBAS if not sys.argv[1:] or p.__name__ in sys.argv[1:]]:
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
