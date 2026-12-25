# orange_gualbe_toolbox

<p align="center">
  <a href="https://doi.org/10.5281/zenodo.24144757"><img src="https://zenodo.org/badge/DOI/10.5281/zenodo.24144757.svg" alt="DOI"></a>
</p>

Utilidades visuales de ciencia de datos para Orange Data Mining.

Add-on para [Orange Data Mining](https://orangedatamining.com/) con la categoría
de widgets **Toolbox Gualbe**.

## Instalación

Desde Orange: menú **Options → Add-ons…**, botón **Add more…**, escribe
`orange_gualbe_toolbox` y reinicia Orange.

O con `pip`, en el mismo entorno de Python que Orange:

```bash
pip install orange_gualbe_toolbox
```

## Manual de usuario

Manual práctico y visual en español, con doce ejercicios paso a paso y un caso completo:

- [Manual en la web](https://gualbe.github.io/orange_gualbe_toolbox/), con buscador, la ayuda
  completa de cada widget y los ejemplos para descargar
- [PDF](https://github.com/gualbe/orange_gualbe_toolbox/raw/main/manual/Manual_Toolbox_Gualbe.pdf) · [Word](https://github.com/gualbe/orange_gualbe_toolbox/raw/main/manual/Manual_Toolbox_Gualbe.docx)

Archivos de los ejercicios:
[clientes_telecom.csv](https://github.com/gualbe/orange_gualbe_toolbox/raw/main/manual/datos/clientes_telecom.csv),
[ventas.xlsx](https://github.com/gualbe/orange_gualbe_toolbox/raw/main/manual/datos/ventas.xlsx) y
[pasajeros_aereos.csv](https://github.com/gualbe/orange_gualbe_toolbox/raw/main/manual/datos/pasajeros_aereos.csv). Los clientes y las ventas son
ficticios; los pasajeros son la serie clásica de Box y Jenkins (1949-1960).

## Workflows de ejemplo

En Orange, menú **Help → Example Workflows**: cinco flujos listos para abrir, con sus datos,
cuyo título empieza por «Toolbox Gualbe»: importar y limpiar, explicar un modelo, usar SMOTE sin
trampas, predecir una serie temporal y empezar con un dataset de GitHub (el único que necesita
conexión a Internet).

## Widgets

Todos los widgets son visuales, con valores por defecto sensatos y su ayuda en
español (F1 o icono **?**).

| Widget | Qué hace |
|---|---|
| **SMOTE** | Balancea las clases generando instancias sintéticas de las minoritarias. Muestra la distribución antes y después. |
| **File Import Pro** | Importa datos desde un archivo o una URL (CSV, TSV, TAB, XLS/XLSX y ARFF) con vista previa y edición de columnas. |
| **Gualbe Datasets** | Explora por carpetas o categorías los datasets del repositorio [gualbe/datasets](https://github.com/gualbe/datasets) de GitHub y los carga: tablas, conjuntos de imágenes y ZIP, con vista previa y con el tutorial de cada dataset al lado. |
| **Test & Score Pro** | Evalúa modelos como Test & Score y los compara con tests estadísticos rigurosos, gráficos e informe exportable. |
| **Data Table Pro** | Muestra varias tablas en pestañas y las edita como una hoja de cálculo: ordenar, reordenar columnas, editar, buscar y reemplazar, tipos y roles; salen las tablas de la pestaña activa. |
| **Nomogram Pro** | Nomograma de cualquier modelo de clasificación o regresión: exacto para los aditivos y aproximado, con su fidelidad, para el resto; los valores se cambian arrastrando y la predicción es la del modelo real. |

### SMOTE

<p align="center">
  <img src="https://raw.githubusercontent.com/gualbe/orange_gualbe_toolbox/main/assets/captura_smote.png" alt="Widget SMOTE: barras por clase antes y después del balanceo" width="760">
</p>

Recibe una tabla con variable objetivo categórica y devuelve la misma tabla, con
sus filas originales intactas, más las instancias sintéticas al final.

- **Elige el algoritmo solo**: `SMOTE` con atributos numéricos, `SMOTENC` con
  atributos mixtos y `SMOTEN` si todos son categóricos.
- **Estrategias**: igualar todas las clases a la mayoritaria, solo la minoritaria,
  todas menos la minoritaria o llegar a un porcentaje de la mayoritaria.
- **Reproducible**: número de vecinos *k* y semilla aleatoria configurables.
- En las filas sintéticas las metas quedan desconocidas y, si la tabla tiene
  pesos, el peso es 1.
- Trabaja en segundo plano y explica en el propio widget qué hacer si faltan
  valores, si una clase tiene pocas instancias o si no hay nada que balancear.

Balancea solo los datos de entrenamiento: las filas sintéticas en el conjunto de
prueba darían una evaluación demasiado optimista.

### File Import Pro

<p align="center">
  <img src="https://raw.githubusercontent.com/gualbe/orange_gualbe_toolbox/main/assets/captura_fileimport.png" alt="Widget File Import Pro: resumen de lo cargado, tabla de columnas y vista previa de filas" width="760">
</p>

Reúne en un solo widget lo mejor de **File** y **CSV File Import** de Orange.

- **Origen**: archivo local (con recientes y arrastrar y soltar) o URL http/https.
- **Formatos**: CSV, TSV, TAB de Orange, XLS, XLSX y ARFF, también comprimidos. El
  formato, la codificación, el separador y la cabecera se detectan solos.
- **Vista previa** al instante, leyendo solo el principio del archivo.
- **Columnas**: nombre, tipo y rol editables, también varias a la vez, sin volver a
  leer el archivo.
- **Importación avanzada** plegada: codificación, separador, comillas, decimales,
  miles, filas a saltar, cabecera, valores perdidos, comentarios y máximo de filas.
- **Rápido y robusto**: carga en segundo plano y cancelable con el motor C de
  pandas, y mensajes claros ante archivos vacíos o dañados, filas irregulares, Excel
  con contraseña, URL con errores o que devuelven una página web, etc.

Las opciones y las ediciones se guardan con el workflow.

### Gualbe Datasets

<p align="center">
  <img src="https://raw.githubusercontent.com/gualbe/orange_gualbe_toolbox/main/assets/captura_gualbedatasets.png" alt="Widget Gualbe Datasets: carpetas del repositorio, tarjetas de los datasets, galería de un conjunto de imágenes y su tutorial" width="760">
</p>

Casi mil datasets del repositorio [gualbe/datasets](https://github.com/gualbe/datasets), sin salir
de Orange.

- **Explorar** por carpetas o por categorías (contenido, tarea, características, formato y tamaño),
  con buscador.
- **Mirar sin cargar**: un clic enseña las primeras filas, las columnas con su significado, la
  descripción y una galería de imágenes. Baja solo lo necesario y no cambia la salida.
- **Tutorial al lado**: casi 200 datasets tienen su página en el
  [libro de datasets](https://gualbe.github.io/libro-datasets-orange/), que se abre junto a la vista
  previa. Desde ella se cargan los archivos, se cambian los roles, se añaden widgets y se **monta en el
  lienzo el flujo recomendado**. Un filtro deja solo los que tienen tutorial.
- **Formatos**: CSV, TSV, TAB, ARFF, Excel y JSON, también comprimidos; ZIP con varias tablas, y
  conjuntos de imágenes, listos para los widgets de *Image Analytics*.
- **Tipos y roles** tomados de la documentación de cada dataset, si la tiene, y editables.
- **Lo descargado se guarda**: volver a cargarlo es inmediato y no necesita conexión.

### Test & Score Pro

<p align="center">
  <img src="https://raw.githubusercontent.com/gualbe/orange_gualbe_toolbox/main/assets/captura_testscorepro.png" alt="Widget Test &amp; Score Pro: recomendación del mejor modelo y tabla de puntuaciones" width="760">
</p>

Parte de **Test & Score** de Orange, con sus mismas entradas, muestreos y salidas (y uno más, la
ventana deslizante), y responde
a la pregunta clave: ¿la diferencia entre modelos es real o se debe al azar?

- **Tests rigurosos**: t corregido de Nadeau-Bengio y t bayesiano correlacionado (las particiones
  de una validación cruzada no son independientes), Wilcoxon, Friedman con Nemenyi y Holm, McNemar,
  corrección por comparaciones múltiples, tamaños de efecto e intervalos de confianza.
- **Cada test dice en qué se apoya** y avisa si no se cumple.
- **Gráficos**: distribución por particiones, diferencias críticas, matriz de comparaciones y
  probabilidades bayesianas, exportables como imagen.
- **Recomendación** del mejor modelo, justificada, en lenguaje llano.
- **Salidas adicionales**: puntuaciones por modelo, por partición y por horizonte, comparaciones,
  rangos y mejor modelo.
- **Ventana deslizante para series temporales**: entrena con el pasado y evalúa con el bloque
  siguiente, con entrenamiento creciente o de tamaño fijo, test, hueco y paso en filas o en tiempo,
  inicio y fin por fecha y vista previa de las ventanas. Con varias variables objetivo compara los
  modelos en cada **horizonte**, y los compara con el test de **Diebold-Mariano**.
- **Informe** autocontenido en HTML o PDF, reproducible.
- En segundo plano y cancelable. Cambiar la métrica o los tests no vuelve a entrenar.

<p align="center">
  <img src="https://raw.githubusercontent.com/gualbe/orange_gualbe_toolbox/main/assets/captura_ventana.png" alt="Test &amp; Score Pro con ventana deslizante: opciones de la ventana y vista previa de las iteraciones" width="760">
</p>

### Data Table Pro

<p align="center">
  <img src="https://raw.githubusercontent.com/gualbe/orange_gualbe_toolbox/main/assets/captura_datatablepro.png" alt="Data Table Pro con tres tablas en pestañas, celdas editadas, barras y coincidencias resaltadas" width="760">
</p>

Parte del **Data Table** de Orange y lo convierte en un editor de tablas:

- **Varias tablas**, cada una en su pestaña. Dos salidas, **Data** (tabla completa con los
  cambios) y **Selected Data** (filas seleccionadas), que son siempre las de la pestaña activa;
  cada salida se llama como el nodo de origen.
- **Ordenar** pulsando una columna (ascendente, descendente y vuelta al orden original) y
  **reordenar columnas** arrastrando la cabecera: las salidas respetan los dos órdenes.
- **Editar celdas** con validación por tipo, y **deshacer y rehacer** (Ctrl+Z, Ctrl+Y).
- **Buscar y reemplazar**, también con expresiones regulares y grupos, distinguiendo o no
  mayúsculas, en toda la tabla, en las columnas o en las filas seleccionadas, con las
  coincidencias resaltadas.
- **Prefijo y sufijo** en columnas de texto y categóricas.
- **Renombrar columnas** y cambiar su **tipo** (categórica, numérica, fecha y hora, texto) y su
  **rol** (atributo, objetivo, meta), con varios objetivos; las conversiones fallidas se cuentan.
- **Vista**: filtro rápido de filas, barras en las numéricas, colores de las categóricas, celdas
  editadas resaltadas, colores propios de fondo y de texto, estadísticas de cada columna en su
  cabecera y copiar al portapapeles.
- Los cambios se **guardan con el workflow** y se repiten mientras la entrada no cambie.
- Pensado para tablas grandes: con 300.000 filas, abrir, ordenar, convertir o reemplazar en una
  columna tardan menos de un segundo, y buscar en toda la tabla, unos 2 segundos la primera vez.
- Solo reenvía las salidas que cambian, para no recalcular lo que cuelga del nodo.

### Nomogram Pro

<p align="center">
  <img src="https://raw.githubusercontent.com/gualbe/orange_gualbe_toolbox/main/assets/captura_nomogrampro.png" alt="Nomogram Pro con una regresión logística: escalas de puntos por atributo, contribuciones de la instancia y probabilidad al pie" width="760">
</p>

Parte del **Nomogram** de Orange, que solo admite regresión logística y Naive Bayes, y lo amplía:

- **Clasificación y regresión**, con **todos los modelos del panel Model**.
- **Modo exacto** para los modelos aditivos (regresión logística, Naive Bayes, regresión lineal,
  Ridge, Lasso, Elastic Net, SGD, SVM lineal y PLS): la suma de puntos reproduce el modelo, y el
  widget lo comprueba numéricamente. Los coeficientes se llevan a los atributos originales aunque
  el modelo los preprocese (indicadores, normalización, imputación, discretización).
- **Modo aproximado** para el resto (árboles, bosques, boosting con xgboost y catboost, kNN, SVM
  con núcleo, redes neuronales, reglas, *stacking*…): dependencia parcial o ajuste aditivo directo,
  el más fiel, con su **fidelidad** (R², error medio y acuerdo en la clase, medidos en filas
  apartadas) siempre a la vista.
- La predicción mostrada es **siempre la del modelo real**, y el widget avisa si la suma de
  puntos se aleja de ella. Banda de **incertidumbre**: dispersión entre los árboles de un bosque o
  error típico en regresión.
- **Interactivo**: arrastra los valores o escríbelos; contribuciones de la instancia frente a la
  media, distribución de los datos bajo cada escala, colores por signo, curvas para los efectos
  que suben y bajan, orden por rango, importancia o contribución, y los N más importantes con el
  resto sumado aparte.
- Entradas **Data** (referencia) e **Instance** (valores iniciales); salidas **Features**,
  **Instance** y **Contributions** (puntos que suman el total del widget y contribuciones que,
  con la base, dan la predicción). Cálculo en segundo plano, con muestra acotada: un *Random
  Forest* de 100 árboles tarda menos de medio segundo con 20 atributos y unos 3 con 300; el
  resultado no depende del orden de las filas ni del ordenador.

<p align="center">
  <img src="https://raw.githubusercontent.com/gualbe/orange_gualbe_toolbox/main/assets/captura_nomogrampro_regresion.png" alt="Nomogram Pro con un Random Forest de regresión: aproximación con su fidelidad y banda de dispersión de los árboles" width="760">
</p>

## Ayuda de los widgets

La ayuda (F1 / icono "?") se genera con Sphinx dentro del propio paquete y debe
reconstruirse antes de empaquetar:

```bash
pip install sphinx
python -m sphinx -b html doc orangecontrib/orange_gualbe_toolbox/_help/html
```

## Mantenimiento y publicación en PyPI

Este repositorio es la **fuente de verdad** del add-on. La publicación en
[PyPI](https://pypi.org/project/orange-gualbe-toolbox/) es automática mediante
[Trusted Publishing](https://docs.pypi.org/trusted-publishers/): al publicar una
release `vX.Y.Z` en GitHub, el workflow `.github/workflows/publish.yml` genera la
ayuda, construye el paquete, lo sube a PyPI y adjunta los ficheros a la release.
El workflow rechaza la publicación si la etiqueta no coincide con la versión de
`pyproject.toml`.

Los workflows de ejemplo se describen en `assets/generar_ejemplos.py`, que los monta con los
widgets reales y los guarda en `orangecontrib/orange_gualbe_toolbox/tutorials/`. Con el Python de
Orange.app:

```bash
python assets/generar_ejemplos.py
```

El manual (`manual/`, Word y PDF) y su versión web (`docs/`, que publica GitHub Pages) salen del
mismo texto con `manual/fuentes/montar.sh`; lo explica
[`manual/fuentes/LEEME.md`](https://github.com/gualbe/orange_gualbe_toolbox/blob/main/manual/fuentes/LEEME.md).
No confundas `docs/` con `doc/`, la ayuda de los widgets.

## Licencia y autoría

**Autor:** Gualberto Asencio Cortés · Copyright © 2026.

`orange_gualbe_toolbox` es software libre bajo la licencia
[GPL-3.0-or-later](https://github.com/gualbe/orange_gualbe_toolbox/blob/main/LICENSE)
(GNU GPL versión 3 o posterior), la misma familia de licencia que Orange, del que
el add-on importa y hereda clases y del que adapta algunas partes.

Además, al amparo del artículo 7 de la GPL-3, el fichero
[`NOTICE`](https://github.com/gualbe/orange_gualbe_toolbox/blob/main/NOTICE) añade
unos términos adicionales que se aplican al material del autor:

- **Atribución (7 b):** toda copia o versión modificada, completa o parcial, debe
  conservar el aviso de copyright y la atribución de autoría a Gualberto Asencio
  Cortés en los ficheros fuente, en la documentación y en `NOTICE`.
- **Origen y versiones modificadas (7 c):** no se puede falsear el origen del
  material; las versiones modificadas deben marcarse como distintas del original
  y no pueden presentarse como el add-on original ni como publicadas o
  respaldadas por su autor.
- **Nombres (7 e):** no se concede ningún derecho sobre los nombres
  «orange_gualbe», «Orange Gualbe» ni «Gualbe».

**Forks y versiones derivadas.** Puedes estudiar, modificar y redistribuir el
código en los términos de la GPL-3, pero si distribuyes una versión modificada
debes publicarla con otro nombre de paquete y de proyecto (que no contenga esos
nombres), indicar que es una versión modificada de `orange_gualbe_toolbox` y no
presentarla como oficial ni como obra del autor.

**Cómo citar.** Cita el add-on con su DOI general de Zenodo,
[10.5281/zenodo.24144757](https://doi.org/10.5281/zenodo.24144757), que remite siempre a la última versión (cada
release tiene además su propio DOI en Zenodo). Si usas el add-on en un trabajo
académico, puedes tomar los metadatos de
[`CITATION.cff`](https://github.com/gualbe/orange_gualbe_toolbox/blob/main/CITATION.cff)
(GitHub ofrece «Cite this repository» con el formato APA o BibTeX), por ejemplo:

> Asencio Cortés, G. (2026). *orange_gualbe_toolbox: utilidades visuales de ciencia
> de datos para Orange Data Mining* (versión 0.10.0) [Software]. Zenodo.
> https://doi.org/10.5281/zenodo.24144757

**Componentes de terceros.** El add-on depende de Orange Data Mining (GPL-3.0 o
posterior, Bioinformatics Laboratory, Universidad de Liubliana), imbalanced-learn
(MIT), scikit-learn, pandas, NumPy y SciPy (BSD-3-Clause), openpyxl (MIT), xlrd
(BSD), baycomp (MIT) y Matplotlib (licencia de Matplotlib), que se instalan aparte.
Algunas partes están adaptadas del código de Orange: la gestión de modelos y
muestreos de Test & Score Pro (de Test & Score), el bucle de evaluación de la
ventana deslizante (de `Validation`), la lista de archivos recientes y el arrastrar
y soltar de File Import Pro (de File) y la lectura del nombre de un archivo descargado
(de `Orange.data.io`). Conservan el copyright y la licencia de Orange y los términos
adicionales no se les aplican; [`NOTICE`](https://github.com/gualbe/orange_gualbe_toolbox/blob/main/NOTICE)
detalla qué ficheros y qué partes son. Los iconos de los widgets son originales.
