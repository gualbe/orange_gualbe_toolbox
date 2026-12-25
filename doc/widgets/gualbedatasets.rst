.. _gualbe datasets:

Gualbe Datasets
===============

Explora el repositorio `gualbe/datasets <https://github.com/gualbe/datasets>`_ de GitHub,
mira por dentro cualquiera de sus datasets y cárgalo: tablas en muchos formatos, conjuntos
de imágenes y archivos ZIP. Si el dataset está en el
`libro de datasets <https://gualbe.github.io/libro-datasets-orange/>`_, su tutorial se abre al lado.

.. image:: ../../assets/captura_gualbedatasets.png
   :alt: El widget Gualbe Datasets con el árbol de carpetas, las tarjetas de los datasets, la vista previa de uno y su tutorial
   :width: 100%

Para qué sirve
--------------

El repositorio reúne casi mil datasets para practicar y enseñar ciencia de datos. Con este
widget no hace falta buscarlos en la web, descargarlos y volver a importarlos: se ven, se
eligen y se cargan en el mismo sitio.

Salidas
-------

- **Data**: el dataset cargado.

Mirar y cargar
--------------

- **Un clic** en un dataset enseña una vista previa. Baja solo lo necesario y **no cambia la
  salida**, así que puedes curiosear con tranquilidad.
- **Cargar**, o **doble clic** en el dataset, lo descarga entero si hace falta y lo envía por
  la salida. El botón dice **✓ Cargado** cuando lo que ves es lo que sale del widget.
- Mientras se carga uno grande puedes seguir explorando, o pulsar **Cancelar la carga**.

Explorar
--------

A la izquierda, **Explorar por** tiene dos modos:

- **Carpetas**: las del repositorio, con el número de datasets de cada una.
- **Categorías**: por contenido (tablas, imágenes o ZIP), tarea (clasificación, regresión,
  series temporales…), características (valores faltantes, desbalanceado, texto…), formato y
  tamaño.

A la derecha, cada carpeta o dataset es una tarjeta con lo que se sabe de él: título, filas y
columnas o número de imágenes, formatos y tamaño. La ruta de arriba lleva a las carpetas
anteriores.

- **Buscar** filtra la carpeta o categoría en la que estás, también sus subcarpetas, por
  nombre, título, tarea, característica o formato. No distingue mayúsculas ni tildes.
- **Solo con tutorial** deja a la vista únicamente los datasets explicados en el libro, en las carpetas,
  en las categorías y en el buscador. Un **libro** en la tarjeta indica que lo tiene.
- Una **flecha verde** marca lo que ya está descargado.
- Arrastra la **línea que separa los dos paneles** para dar más sitio a las tarjetas o al dataset. Con
  un doble clic vuelve al reparto inicial.
- **Documentos** abre en GitHub los textos que acompañan a una carpeta.

El mismo dataset en varios formatos (por ejemplo, CSV y XLSX) es una sola tarjeta. Las tareas y
las características vienen del catálogo del repositorio; en las carpetas que no lo tienen, la
tarea se deduce del nombre.

Lo que se ve de un dataset
--------------------------

.. list-table::
   :header-rows: 1
   :widths: 24 76

   * - Pestaña
     - Qué enseña
   * - **Imágenes**
     - Una muestra de cada categoría, sin descargar el conjunto. Elige una categoría a la
       izquierda para ver solo las suyas.
   * - **Vista previa**
     - Las primeras 100 filas, tal como quedarán.
   * - **Columnas**
     - Nombre, tipo y rol, que puedes cambiar con un clic, valores perdidos, valores distintos,
       ejemplos y, si el dataset lo documenta, qué significa cada una.
   * - **Información**
     - Descripción, origen, notas y los textos que lo acompañan.
   * - **Opciones de lectura**
     - Máximo de filas, cabecera, separador, codificación… Normalmente no hay que tocar nada.

Encima hay unas listas que solo aparecen cuando hay algo que elegir: **Formato**, **Contenido**
(qué tabla de un ZIP, o sus imágenes) y **Hoja** de un Excel.

De una tabla grande se lee solo el principio. Entonces las cifras llevan **≥** o **≈**, porque
son de esa parte; al cargarla serán las definitivas.

El tutorial
-----------

El panel de la derecha enseña la página del libro sobre el dataset que estás viendo: qué contiene, qué
se puede predecir, qué significa cada columna, en qué fijarse al modelar y un flujo de Orange para
trabajarlo. Cambia solo al elegir otro dataset. Se oculta con **✕**, vuelve con el botón **Tutorial** y
su ancho se ajusta arrastrando la línea que lo separa.

La página también sirve para trabajar:

.. list-table::
   :header-rows: 1
   :widths: 34 66

   * - En la página
     - Qué hace
   * - Índice de arriba
     - Salta a una sección.
   * - **Ver** y **Cargar**
     - Enseñan o cargan ese archivo del dataset. **✓ Cargado** indica cuál sale del widget.
   * - Nombre de una columna
     - La localiza en la vista previa.
   * - **Atributo ▾**, **Clase ▾**, **Meta ▾**, **Omitir ▾**
     - El rol de la columna en este momento. Un clic permite cambiarlo.
   * - Nombre de un widget
     - Lo añade al lienzo, conectado a estos datos si admite conexión.
   * - **Montar este flujo en el lienzo**
     - Añade los widgets del dibujo ya conectados, y una nota con los pasos. Si los datos no estaban
       cargados, los carga.
   * - Casilla de un paso
     - Lo marca como hecho. Se guarda con el workflow.
   * - Enlace a otro dataset
     - Lo abre en el widget. Los demás enlaces se abren en tu navegador.

Al montar un flujo:

- Un solo **Deshacer** en el lienzo quita todo lo añadido.
- Los widgets llegan con sus opciones de fábrica: los pasos de la nota dicen qué cambiar en cada uno.
- Donde el libro usa *Datasets* o *File*, los datos salen de este widget. Si hacen falta dos archivos,
  se añade otro **Gualbe Datasets** con el segundo; vacío, si es un archivo que tienes que poner tú.
- Donde el dibujo une datos con *Hierarchical Clustering*, se intercala **Distances**, que es lo que
  Orange necesita.
- Si falta algún widget porque es de un add-on que no tienes, se avisa antes y puedes montar el resto.

Tipos y roles
-------------

Si el dataset tiene una hoja que describe sus variables, sus tipos, sus roles y el orden de sus
valores salen de ahí: la variable objetivo ya viene como **clase**. En los demás se deducen como
en **File Import Pro**.

Puedes cambiarlos en **Columnas**. Si el dataset está cargado, la salida se rehace al momento sin
volver a leer nada; si solo lo estás mirando, los cambios se aplicarán al cargarlo.

Conjuntos de imágenes
---------------------

Un ZIP con imágenes, o una carpeta de imágenes sueltas, se carga como una tabla con una fila por
imagen y estas columnas, las mismas que da **Import Images** del add-on *Image Analytics*:

.. list-table::
   :header-rows: 1
   :widths: 24 76

   * - Columna
     - Contenido
   * - ``category``
     - La categoría, como clase. No aparece si no hay categorías.
   * - ``image name``, ``image``
     - Nombre y ruta de la imagen. Con *Image Analytics* instalado, **Image Viewer** e **Image
       Embedding** la reconocen.
   * - ``size``, ``width``, ``height``
     - Tamaño en bytes y medidas en píxeles.
   * - ``folder``
     - Solo si hay más de un nivel de carpetas, como ``train`` y ``test``.

- **Etiquetas**: de dónde sale la categoría. Normalmente, de las carpetas. Si el dataset tiene
  una tabla que describe sus imágenes, puedes elegirla: cada imagen recibe sus columnas.
- **Imágenes por categoría**: carga solo unas cuantas de cada una, repartidas por toda la lista.
  Sirve para probar deprisa con un conjunto grande.

Las imágenes dañadas se omiten, con un aviso.

Formatos
--------

CSV, TSV, TAB de Orange, ARFF, XLSX, XLSM, XLS y JSON (una lista de registros o una lista por
columna), también comprimidos; ZIP con una o varias tablas, y ZIP o carpetas con imágenes JPG, PNG,
GIF, BMP, TIFF o WebP. En los ZIP se ignora lo que añade macOS (``__MACOSX``).

Algunos JSON del repositorio son mapas o grafos, no tablas: el widget lo dice y no los carga.

Conexión, descargas y espacio
-----------------------------

- La **lista** de datasets va incluida en el add-on y se actualiza sola de vez en cuando.
  **Actualizar** la pide en el momento. GitHub admite 60 consultas por hora desde una misma red; si
  se agotan, se usa la última lista y las descargas siguen funcionando.
- Lo **descargado** se guarda en tu ordenador: volver a cargarlo es inmediato y no necesita
  conexión. **Descargas** dice cuánto ocupa, abre la carpeta y permite borrarlo. Los archivos más
  antiguos se borran solos a partir de 2 GB; las imágenes no, porque los datos cargados las usan.
- El **tutorial** se pide a la web del libro solo cuando la ventana está abierta y el panel, a la vista.
  Después se guarda, así que también se puede leer sin conexión.
- El widget solo se conecta con GitHub, donde también está la web del libro, y no envía ningún dato tuyo.

Guardado con el workflow
------------------------

Se guardan el dataset cargado, las opciones, los cambios en las columnas y los pasos hechos del
tutorial. Al abrir el workflow se
vuelve a cargar: desde tu ordenador si está descargado y, si no, desde GitHub. Si mientras tanto el
archivo ha cambiado en el repositorio, se sigue usando la versión descargada y el widget avisa de
que hay otra; en un ordenador que no la tenga, se carga la actual.

Lo que ocurre cuando hay problemas
----------------------------------

.. list-table::
   :header-rows: 1
   :widths: 40 60

   * - Situación
     - Qué hace el widget
   * - No hay conexión
     - Puedes explorar la lista y cargar lo que ya esté descargado.
   * - Un tutorial no se puede abrir
     - Lo explica y ofrece **Reintentar**. El dataset funciona igual.
   * - El archivo ya no está en el repositorio
     - Lo dice y recomienda **Actualizar**.
   * - Una tabla muy grande
     - Avisa de cuánto ocupa antes de cargarla. Prueba primero con **Máximo de filas**.
   * - ZIP dañado, con contraseña o sin nada que cargar
     - Mensaje claro y sin salida.
   * - Una tabla no nombra todas las imágenes
     - Las que faltan se quedan sin sus valores, con un aviso.
