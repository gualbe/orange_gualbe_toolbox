# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_toolbox. See the LICENSE and NOTICE files for details.
"""Versión web del manual: el mismo texto de capitulos.py, en HTML.

Uso: manual_web.py [carpeta de la web [carpeta con el Word y el PDF]]
Por defecto, docs/ y manual/ del repo. Lo llama montar.sh, después de imagenes.py ($TRABAJO/fig).
Los textos salen de capitulos.py, de la ayuda (doc/widgets/*.rst) y de los workflows de
ejemplo; aquí solo está lo propio de la web: la portada y los resúmenes de las tarjetas."""
import glob
import os
import re
import runpy
import sys
from xml.etree import ElementTree

from web import Sitio
from web.rst import ayuda

AQUI = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(AQUI))
FIGS = os.path.join(os.environ["TRABAJO"], "fig")
ICONOS = os.path.join(REPO, "orangecontrib/orange_gualbe_toolbox/widgets/icons")
EJEMPLOS = sorted(glob.glob(os.path.join(REPO, "orangecontrib/orange_gualbe_toolbox/tutorials/*.ows")))
DATOS = os.path.join(REPO, "manual/datos")
WEB = sys.argv[1] if len(sys.argv) > 1 else os.path.join(REPO, "docs")
MANUAL = sys.argv[2] if len(sys.argv) > 2 else os.path.join(REPO, "manual")
VERSION = re.search(r'^version = "(.+)"', open(os.path.join(REPO, "pyproject.toml"), encoding="utf-8").read(), re.M)[1]
CM = 48     # px de pantalla por cada cm del Word
GITHUB = "https://github.com/gualbe/orange_gualbe_toolbox"

CONFIG = dict(
    nombre="orange_gualbe_toolbox", titulo="Toolbox Gualbe", version=VERSION,
    autor="Gualberto Asencio Cortés", anio=2026,
    licencia=f"Software libre con licencia [GPL-3.0 o posterior]({GITHUB}/blob/main/LICENSE). "
             "Orange Data Mining y sus iconos son del Laboratorio de Bioinformática de la Universidad de Liubliana.",
    acento="#7b68ee", acento_texto="#4b3bb3", icono=os.path.join(ICONOS, "category.svg"),
    portada=dict(
        titulo="Toolbox Gualbe para Orange",
        lema="Encuentra, importa, limpia, balancea, evalúa y explica. Manual práctico del add-on **orange_gualbe_toolbox**: "
             "seis widgets con su ayuda completa, doce ejercicios paso a paso, un caso final y cinco ejemplos listos para abrir.",
        imagen=(os.path.join(FIGS, "e11_flujo.png"), "Flujo de Orange del caso práctico final: importar, limpiar, "
                "completar, comparar modelos y explicar el elegido"),
        datos=[f"Versión {VERSION}", "Diciembre de 2026", "Gualberto Asencio Cortés"],
        empezar="capítulo 1"),
    descargas=[("Descargar PDF", os.path.join(MANUAL, "Manual_Toolbox_Gualbe.pdf")),
               ("Descargar Word", os.path.join(MANUAL, "Manual_Toolbox_Gualbe.docx"))],
    enlaces=[("Código en GitHub", GITHUB), ("Paquete en PyPI", "https://pypi.org/project/orange-gualbe-toolbox/")],
    url_publica="https://gualbe.github.io/orange_gualbe_toolbox/")

CAPITULOS = {
    "1": "Qué widget necesitas, cómo instalar el add-on, lo imprescindible de Orange y los datos de los ejercicios.",
    "2": "Abre un CSV, un Excel, un ARFF o una dirección web, y corrige tipos y roles a la vista.",
    "3": "Edita varias tablas en pestañas: ordenar, buscar y reemplazar, renombrar, tipos y roles.",
    "4": "Crea filas de las clases con pocos casos para que el modelo no las ignore.",
    "5": "Compara modelos y averigua si la diferencia es real o casual, también con series temporales.",
    "6": "Mira cuánto pesa cada dato en una predicción y pregunta «¿y si…?».",
    "7": "Explora casi mil datasets de GitHub, míralos por dentro y cárgalos, también de imágenes.",
    "8": "Un proyecto completo en seis pasos: qué clientes corren riesgo de marcharse y por qué.",
    "9": "Los problemas habituales con su solución, y el glosario.",
    "10": "Las respuestas a los retos y dónde seguir."}

# Apartado con la ventana de cada widget: (widget, fichero del icono y de la ayuda, ejercicios que lo usan)
WIDGETS = {
    "La ventana de File Import Pro": ("File Import Pro", "fileimport", "ejercicio 1 y ejercicio 2"),
    "La ventana de Data Table Pro": ("Data Table Pro", "datatablepro", "ejercicio 3 y ejercicio 4"),
    "La ventana de SMOTE": ("SMOTE", "smote", "ejercicio 5 y ejercicio 6"),
    "La ventana de Test & Score Pro": ("Test & Score Pro", "testscorepro", "ejercicio 6, ejercicio 7 y ejercicio 8"),
    "Cómo se lee": ("Nomogram Pro", "nomogrampro", "ejercicio 9 y ejercicio 10"),
    "La ventana de Gualbe Datasets": ("Gualbe Datasets", "gualbedatasets", "ejercicio 11 y ejercicio 12")}
# Otros apartados con página propia
PAGINAS = {
    "Ejemplos listos para abrir": "Cinco flujos completos, con sus datos, para abrir en Orange o descargar.",
    "Problemas frecuentes": "Qué hacer cuando un archivo no se lee como esperas."}
# Direcciones ya publicadas: no cambian aunque cambie el número o el texto del título, para que los
# enlaces directos sigan valiendo. direcciones.py comprueba que no se pierde ninguna.
RUTAS = {
    "Caso práctico: retener clientes": "7-caso-practico-retener-clientes",
    "Consulta rápida": "8-consulta-rapida",
    "Soluciones de los retos": "9-soluciones-de-los-retos"}
ANCLAS = {
    "Lo que comparten los seis widgets": "lo-que-comparten-los-cinco-widgets",
    "Los cinco, uno a uno": "los-cuatro-uno-a-uno"}
TONOS = dict(consejo=("verde", "Consejo"), atencion=("rojo", "Atención"), comprueba=("azul", "Comprueba el resultado"),
             reto=("violeta", "Reto"), idea=("gris", "Qué has aprendido"))

s = Sitio(WEB, CONFIG)
al_cerrar = []


def marcas(t):
    """La cursiva es __así__ en el Word y *así* en la web; el código no se toca."""
    return "".join(x if x.startswith("`") else re.sub(r"__(.+?)__", r"*\1*", x) for x in re.split(r"(`[^`]+`)", t))


# ----------------------------------------------- las mismas piezas que wdoc.py
# Lo que solo tiene sentido en papel (cuerpos, anchos de columna, saltos) se ignora.
def H(t, n):
    propia = t in WIDGETS or t in PAGINAS or t.startswith("Ejercicio ")
    if n == 1 or propia:
        cierra()
    if n == 1:
        numero, titulo = t.split(". ", 1)
        s.capitulo(t, CAPITULOS[numero])
        s.pag.ruta = RUTAS.get(titulo, s.pag.ruta)
    elif t in WIDGETS:
        widget, fichero, _ = WIDGETS[t]
        s.pagina(t, f"Las partes de la ventana, una a una, y la ayuda completa de {widget}.", os.path.join(ICONOS, f"ow{fichero}.svg"))
        al_cerrar.append(lambda: referencia(*WIDGETS[t]))
    elif propia:
        s.pagina(t, PAGINAS.get(t))
        if t.startswith("Ejemplos"):
            al_cerrar.append(ejemplos)
    else:
        ancla_antigua(t)
        s.h(n - bool(s.pag.padre), t)       # en una página propia, los apartados suben un nivel
        if t == "Los datos de los ejercicios":
            al_cerrar.append(datos)


def ancla_antigua(t):
    if t in ANCLAS:
        s.html(f'<span id="{ANCLAS[t]}"></span>')


def P(t, **_):
    s.p(marcas(t))
    if m := re.search(r"Datos: `([\w.]+)`", t):
        s.descarga(os.path.join(DATOS, m[1]), "Descargar los datos")


def B(*ts):
    s.puntos([marcas(t) for t in ts])


class Pasos:
    """Una lista numerada; al volver a llamarla, sigue contando."""

    def __init__(self):
        self.n = 1

    def __call__(self, *ts):
        self.n = s.pasos([marcas(t) for t in ts], self.n)


def T(cab, filas, anchos=None, tam=None):
    s.tabla([marcas(x) for x in cab], [[marcas(x) for x in f] for f in filas])


def CODIGO(*lineas):
    s.codigo("\n".join(lineas))


def caja(tipo, *textos, titulo=None):
    tono, rotulo = TONOS[tipo]
    trozos = []
    for x in map(marcas, textos):
        if not x.startswith("- "):
            trozos.append(x)
        elif trozos and isinstance(trozos[-1], list):
            trozos[-1].append(x[2:])
        else:
            trozos.append([x[2:]])
    if tipo == "reto" and "capítulo 10" not in "".join(textos):
        trozos.append("[Ver la solución](capítulo_10)")
    s.caja(tono, titulo or rotulo, *trozos)


def FIG(nombre, pie, ancho=17):
    s.figura(f"{FIGS}/{nombre}.png", marcas(pie), ancho=ancho * CM, borde=False)


def FIG2(a, b, pie, wa, wb):
    # Texto alternativo de cada una: «Izquierda: X. Derecha: Y.» o «Pestañas X (izquierda) y Y (derecha).»
    m = re.fullmatch(r"Izquierda: (.+?)\.? Derecha: (.+)\.|(Pestaña)s (.+) \(izquierda\) y (.+) \(derecha\)\.", pie.replace("*", ""))
    x, y = (m[1], m[2]) if m[1] else (f"{m[3]} {m[4]}", f"{m[3]} {m[5]}")
    s.figura([(f"{FIGS}/{a}.png", wa * CM, x[0].upper() + x[1:]), (f"{FIGS}/{b}.png", wb * CM, y[0].upper() + y[1:])],
             marcas(pie), borde=False)


def LEYENDA(*xs, **_):
    s.pasos([marcas(x) for x in xs])


def FICHA(icono, sirve, entra, sale):
    nombre = next(w for w, f, _ in WIDGETS.values() if "ow" + f == icono)
    s.iconos([(os.path.join(ICONOS, icono + ".svg"), nombre, marcas(sirve))])
    s.ficha([("Entradas:", marcas(entra)), ("Salidas:", marcas(sale))])


def EJER(n, titulo, objetivo, de_donde, nivel):
    H(f"Ejercicio {n}. {titulo}", 2)
    s.pag.resumen = objetivo
    s.ficha([("Objetivo", marcas(objetivo)), ("Datos", marcas(de_donde)), ("Nivel", nivel)])
    for f in re.findall(r"`([\w]+\.\w+)`", de_donde):
        s.descarga(os.path.join(DATOS, f), "Descargar los datos")


# ------------------------------------------------- lo que solo tiene la web
def cierra():
    """Añade a la página que se acaba lo suyo."""
    while al_cerrar:
        al_cerrar.pop()()


def referencia(widget, fichero, ejercicios):
    s.p(f"Para practicar: {ejercicios}.")
    s.h(2, "Referencia completa")
    s.p(f"Es la ayuda que abre **F1** dentro de Orange con {widget} abierto.")
    pos, antes = len(s.pag.trozos), len(s.pag.apartados)
    ayuda(s, os.path.join(REPO, "doc/widgets", fichero + ".rst"))
    s.pag.trozos.insert(pos, "<p>En esta referencia: " + " · ".join(
        f'<a href="#{i}">{t}</a>' for n, t, i, _ in s.pag.apartados[antes:] if n == 3) + "</p>")


def datos():
    s.p("Aquí puedes descargar los tres archivos, uno a uno:")
    for f in ("clientes_telecom.csv", "ventas.xlsx", "pasajeros_aereos.csv"):
        s.descarga(os.path.join(DATOS, f), f)


def ejemplos():
    ancla_antigua("Los cinco, uno a uno")
    s.h(2, "Los cinco, uno a uno")
    s.p("También puedes descargarlos y abrirlos en Orange con **File → Open**. Hace falta tener instalado el add-on.")
    for n, ruta in enumerate(EJEMPLOS, 1):
        raiz = ElementTree.parse(ruta).getroot()
        titulo = raiz.get("title").split(": ", 1)[1]
        s.h(3, f"{n}. {titulo[0].upper()}{titulo[1:]}", referencia=False)
        s.p(raiz.get("description"))
        if n == 2:
            s.p("Es el de la captura de arriba.")
        else:
            s.figura(f"{FIGS}/ejemplo{n}.png", f"Lienzo del ejemplo {n}, con sus notas.", numerada=False, borde=False)
        s.descarga(ruta, "Descargar el ejemplo")


if __name__ == "__main__":
    runpy.run_path(os.path.join(AQUI, "capitulos.py"), dict(globals()))
    cierra()
    print("web:", s.escribe(), len(s.paginas) + 1, "páginas,", s.nfig, "figuras del manual")
