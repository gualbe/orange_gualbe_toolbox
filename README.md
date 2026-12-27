# orange_gualbe_toolbox

<p align="center">
  <img src="https://raw.githubusercontent.com/gualbe/orange_gualbe_toolbox/main/assets/banner.svg" alt="orange_gualbe_toolbox" width="860">
</p>

<p align="center">
  <a href="https://pypi.org/project/orange-gualbe-toolbox/"><img src="https://img.shields.io/pypi/v/orange-gualbe-toolbox?label=PyPI&color=blue" alt="PyPI"></a>
  <a href="https://github.com/gualbe/orange_gualbe_toolbox/blob/main/LICENSE"><img src="https://img.shields.io/badge/license-GPL--3.0--or--later-blue" alt="License: GPL-3.0-or-later"></a>
  <a href="https://orangedatamining.com/"><img src="https://img.shields.io/badge/Orange3-add--on-F7941D" alt="Orange3 add-on"></a>
  <a href="https://doi.org/10.5281/zenodo.24144757"><img src="https://zenodo.org/badge/DOI/10.5281/zenodo.24144757.svg" alt="DOI"></a>
</p>

**[English](#english)** · **[Español](#español)**

## English

Add-on for [Orange Data Mining](https://orangedatamining.com/) that covers the whole path of an analysis: finding and
importing data, cleaning them, balancing the classes, comparing models rigorously and explaining the chosen one. It adds
the **Toolbox Gualbe** category, with six visual widgets that work with their default settings.

The interface and the help of the widgets are in Spanish only. The widget names below are the ones you will see in
Orange.

### Widgets

| Widget | What it does |
|---|---|
| **Gualbe Datasets** | Browses almost a thousand datasets of the [gualbe/datasets](https://github.com/gualbe/datasets) repository on GitHub, by folder or category, and loads them: tables, image sets and ZIP files, with a preview. Almost 200 have a tutorial, shown beside them. |
| **File Import Pro** | Imports data from a file or a URL (CSV, TSV, TAB, XLS/XLSX and ARFF), with a preview and editable names, types and roles. |
| **Data Table Pro** | Shows several tables in tabs and edits them like a spreadsheet: sort, reorder columns, edit cells, find and replace, change types and roles. It outputs the table of the active tab. |
| **SMOTE** | Balances the classes by generating synthetic instances of the smaller ones, and shows the distribution before and after. It chooses the algorithm that suits the attributes: SMOTE, SMOTENC or SMOTEN. |
| **Test & Score Pro** | Evaluates models like Test & Score, also with a sliding window for time series, and compares them with rigorous statistical tests, charts and a report in HTML or PDF. |
| **Nomogram Pro** | Nomogram of any classification or regression model: exact for additive models and approximate, with its fidelity, for the rest. Drag the values to see how the prediction changes. |

### Installation

In Orange: **Options → Add-ons… → Add more…**, type `orange_gualbe_toolbox`, and restart Orange. Or with `pip`, in the
same Python environment as Orange:

```bash
pip install orange_gualbe_toolbox
```

It needs Orange 3.32 or later. The other packages it uses, such as imbalanced-learn and baycomp, are installed with it.
Tested on macOS with Orange 3.40 and 3.41; not yet on Windows or Linux.

### Example workflows

In Orange, **Help → Example Workflows**: five workflows ready to open, with their data, whose titles start with “Toolbox
Gualbe”. Their notes are in Spanish:

1. Import a difficult CSV and clean it.
2. Why this customer would leave: explaining a model.
3. SMOTE only in the training data.
4. Forecasting a time series without cheating.
5. Starting with a dataset from GitHub. It is the only one that needs an Internet connection.

### User manual

In Orange, **Help → Add-on User Manuals → Toolbox Gualbe**. It is a practical, visual guide in Spanish, with twelve
step-by-step exercises and a complete case. The help of each widget (F1) is also in Spanish.

- [Manual on the web (Spanish)](https://gualbe.github.io/orange_gualbe_toolbox/), with a search box, the complete help of each widget and the examples to download
- [Manual in PDF (Spanish)](https://github.com/gualbe/orange_gualbe_toolbox/blob/main/manual/Manual_Toolbox_Gualbe.pdf)

Files for the exercises: [clientes_telecom.csv](https://github.com/gualbe/orange_gualbe_toolbox/raw/main/manual/datos/clientes_telecom.csv),
[ventas.xlsx](https://github.com/gualbe/orange_gualbe_toolbox/raw/main/manual/datos/ventas.xlsx) and
[pasajeros_aereos.csv](https://github.com/gualbe/orange_gualbe_toolbox/raw/main/manual/datos/pasajeros_aereos.csv).
The customers and the sales are fictitious; the passengers are the classic series by Box and Jenkins (1949–1960).

### Typical workflow

<p align="center">
  <img src="https://raw.githubusercontent.com/gualbe/orange_gualbe_toolbox/main/manual/fuentes/cap/e11_flujo.png" alt="Workflow on the Orange canvas: File Import Pro, Data Table Pro and Impute; from there, the data go to Logistic Regression, to Nomogram Pro and to Test &amp; Score Pro, which also receives Random Forest and Naive Bayes" width="760">
</p>

1. **File Import Pro** or **Gualbe Datasets** brings the data.
2. **Data Table Pro** corrects values, names, types and roles. Connect its *Data* output: Orange picks *Selected Data*,
   which carries only the selected rows.
3. **Impute** fills in the missing values.
4. **Test & Score Pro** says which model is better, and whether the difference is real or may be due to chance.
5. **Nomogram Pro** explains the chosen model and answers “what if…?” questions.

If the classes are very uneven, add **SMOTE**, but only to the training data: with synthetic rows in the test data, the
evaluation would be too optimistic.

### Development

How to build, test and publish it: [`DESARROLLO.md`](https://github.com/gualbe/orange_gualbe_toolbox/blob/main/DESARROLLO.md) (in
Spanish). What changed in each version:
[`CHANGELOG.md`](https://github.com/gualbe/orange_gualbe_toolbox/blob/main/CHANGELOG.md) (in Spanish).

### License and authorship

**Author:** Gualberto Asencio Cortés · Copyright © 2026.

Free software under the [GPL-3.0-or-later](https://github.com/gualbe/orange_gualbe_toolbox/blob/main/LICENSE), with the
additional terms in [`NOTICE`](https://github.com/gualbe/orange_gualbe_toolbox/blob/main/NOTICE): keep the attribution to the
author, mark modified versions as such, and publish them under another name.

**Third-party components.** It depends on Orange Data Mining (GPL-3.0 or later, Bioinformatics Laboratory, University of
Ljubljana), imbalanced-learn (MIT), scikit-learn, pandas, NumPy and SciPy (BSD-3-Clause), openpyxl (MIT), xlrd (BSD),
baycomp (MIT) and Matplotlib (Matplotlib license), which are installed separately. Some parts are adapted from the Orange
code: they keep its copyright and license, and the additional terms do not apply to them.
[`NOTICE`](https://github.com/gualbe/orange_gualbe_toolbox/blob/main/NOTICE) lists them. The widget icons are original.

### Citing

With its general Zenodo DOI, which always leads to the latest version:

> Asencio Cortés, G. (2026). *orange_gualbe_toolbox: utilidades visuales de ciencia de datos para Orange Data Mining*
> [Software]. Zenodo. https://doi.org/10.5281/zenodo.24144757

The metadata are in [`CITATION.cff`](https://github.com/gualbe/orange_gualbe_toolbox/blob/main/CITATION.cff); GitHub gives them
in APA or BibTeX format with “Cite this repository”. Each release also has its own DOI on Zenodo.

## Español

Add-on para [Orange Data Mining](https://orangedatamining.com/) que cubre el camino completo de un análisis: encontrar e
importar los datos, limpiarlos, balancear las clases, comparar modelos con rigor y explicar el elegido. Añade la
categoría **Toolbox Gualbe**, con seis widgets visuales que funcionan con sus valores por defecto.

La interfaz y la ayuda de los widgets están en español.

### Widgets

| Widget | Qué hace |
|---|---|
| **Gualbe Datasets** | Explora por carpetas o categorías casi mil datasets del repositorio [gualbe/datasets](https://github.com/gualbe/datasets) de GitHub y los carga: tablas, conjuntos de imágenes y ZIP, con vista previa. Casi 200 tienen un tutorial, que se abre al lado. |
| **File Import Pro** | Importa datos desde un archivo o una URL (CSV, TSV, TAB, XLS/XLSX y ARFF), con vista previa y nombres, tipos y roles editables. |
| **Data Table Pro** | Muestra varias tablas en pestañas y las edita como una hoja de cálculo: ordenar, reordenar columnas, editar celdas, buscar y reemplazar, tipos y roles. Sale la tabla de la pestaña activa. |
| **SMOTE** | Balancea las clases generando instancias sintéticas de las minoritarias y muestra la distribución antes y después. Elige solo el algoritmo que corresponde a los atributos: SMOTE, SMOTENC o SMOTEN. |
| **Test & Score Pro** | Evalúa modelos como Test & Score, también con ventana deslizante para series temporales, y los compara con tests estadísticos rigurosos, gráficos e informe en HTML o PDF. |
| **Nomogram Pro** | Nomograma de cualquier modelo de clasificación o regresión: exacto para los aditivos y aproximado, con su fidelidad, para el resto. Arrastra los valores para ver cómo cambia la predicción. |

### Instalación

En Orange: **Options → Add-ons… → Add more…**, escribe `orange_gualbe_toolbox` y reinicia Orange. O con `pip`, en el
mismo entorno de Python que Orange:

```bash
pip install orange_gualbe_toolbox
```

Necesita Orange 3.32 o posterior. Los demás paquetes que usa, como imbalanced-learn y baycomp, se instalan con él.
Probado en macOS con Orange 3.40 y 3.41; en Windows y Linux, todavía no.

### Workflows de ejemplo

En Orange, **Help → Example Workflows**: cinco flujos listos para abrir, con sus datos, cuyo título empieza por «Toolbox
Gualbe»:

1. Importar un CSV difícil y limpiarlo.
2. Por qué se marcharía este cliente: explicar un modelo.
3. SMOTE solo en el entrenamiento.
4. Predecir una serie temporal sin hacer trampas.
5. Empezar con un dataset de GitHub. Es el único que necesita conexión a Internet.

### Manual de usuario

En Orange, **Help → Add-on User Manuals → Toolbox Gualbe**. Es una guía práctica y visual, con doce ejercicios paso a
paso y un caso completo. La ayuda de cada widget se abre con F1.

- [Manual en la web](https://gualbe.github.io/orange_gualbe_toolbox/), con buscador, la ayuda completa de cada widget y los ejemplos para descargar
- [Manual en PDF](https://github.com/gualbe/orange_gualbe_toolbox/blob/main/manual/Manual_Toolbox_Gualbe.pdf)

Archivos de los ejercicios: [clientes_telecom.csv](https://github.com/gualbe/orange_gualbe_toolbox/raw/main/manual/datos/clientes_telecom.csv),
[ventas.xlsx](https://github.com/gualbe/orange_gualbe_toolbox/raw/main/manual/datos/ventas.xlsx) y
[pasajeros_aereos.csv](https://github.com/gualbe/orange_gualbe_toolbox/raw/main/manual/datos/pasajeros_aereos.csv).
Los clientes y las ventas son ficticios; los pasajeros son la serie clásica de Box y Jenkins (1949-1960).

### Flujo de trabajo típico

<p align="center">
  <img src="https://raw.githubusercontent.com/gualbe/orange_gualbe_toolbox/main/manual/fuentes/cap/e11_flujo.png" alt="Flujo en el lienzo de Orange: File Import Pro, Data Table Pro e Impute; desde ahí, los datos van a Logistic Regression, a Nomogram Pro y a Test &amp; Score Pro, que recibe también Random Forest y Naive Bayes" width="760">
</p>

1. **File Import Pro** o **Gualbe Datasets** trae los datos.
2. **Data Table Pro** corrige valores, nombres, tipos y roles. Conecta su salida *Data*: Orange elige *Selected Data*,
   que solo lleva las filas seleccionadas.
3. **Impute** rellena los valores que faltan.
4. **Test & Score Pro** dice qué modelo es mejor y si la diferencia es real o puede deberse al azar.
5. **Nomogram Pro** explica el modelo elegido y responde a preguntas del tipo «¿y si…?».

Si las clases son muy desiguales, añade **SMOTE**, pero solo a los datos de entrenamiento: con filas sintéticas en los
de prueba, la evaluación sería demasiado optimista.

### Desarrollo

Cómo se construye, se prueba y se publica: [`DESARROLLO.md`](https://github.com/gualbe/orange_gualbe_toolbox/blob/main/DESARROLLO.md).
Qué cambió en cada versión: [`CHANGELOG.md`](https://github.com/gualbe/orange_gualbe_toolbox/blob/main/CHANGELOG.md).

### Licencia y autoría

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

### Cómo citar

Con su DOI general de Zenodo, que remite siempre a la última versión:

> Asencio Cortés, G. (2026). *orange_gualbe_toolbox: utilidades visuales de ciencia de datos para Orange Data Mining*
> [Software]. Zenodo. https://doi.org/10.5281/zenodo.24144757

Los metadatos están en [`CITATION.cff`](https://github.com/gualbe/orange_gualbe_toolbox/blob/main/CITATION.cff); GitHub los da
en formato APA o BibTeX con «Cite this repository». Cada release tiene además su propio DOI en Zenodo.
