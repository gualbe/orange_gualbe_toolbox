# orange_gualbe_toolbox — Toolbox Gualbe

Utilidades visuales de ciencia de datos para Orange Data Mining. Responde siempre en español de España. Esta carpeta es la de la
sesión de trabajo `toolbox-mant`; la coordinadora del grupo vive en
`../orange-hub` y te manda las peticiones.

Antes de tocar widgets, ayuda o empaquetado lee
`../orange-hub/conocimiento/trampas-orange.md`.

## Identidad

- Distribución y namespace: `orange_gualbe_toolbox` / `orangecontrib.orange_gualbe_toolbox` (en PyPI
  normalizado como `orange-gualbe-toolbox`).
- Categoría: «Toolbox Gualbe», color `#7B68EE`.
- Dependencias: `Orange3>=3.32.0`, `imbalanced-learn`, `pandas>=2.0` (File Import Pro usa
  `format="ISO8601"`), `openpyxl`, `xlrd`, `baycomp`, `scipy>=1.9` (Wilcoxon con `method`)
  y `matplotlib`. Sin más límites de versión. `statsmodels` solo se usa en los tests.
- Repo público https://github.com/gualbe/orange_gualbe_toolbox (rama `main`, fuente de
  verdad) · PyPI https://pypi.org/project/orange-gualbe-toolbox/
- Idioma de la ayuda: `es`.

## Decisiones fijadas por el usuario

- Todos los widgets deben ser visuales, intuitivos, fáciles de usar y con su ayuda.
- SMOTE elige el algoritmo solo y lo indica en el widget: `SMOTE` con atributos
  numéricos, `SMOTENC` con mixtos y `SMOTEN` si todos son categóricos.

### Decisiones del widget SMOTE (tomadas en el alta, 2026-11-09)

- La salida conserva el dominio y las filas originales (valores, metas, pesos e
  ids); las sintéticas van al final. No se añade ninguna columna de «origen»
  porque cambiaría el dominio.
- En las filas sintéticas las metas son desconocidas y el peso es 1 si la tabla
  tiene pesos (SMOTE no los usa; el widget lo avisa).
- El widget calcula el objetivo por clase y siempre pasa un `dict` a
  imbalanced-learn, así la vista previa y el resultado no pueden divergir.
  Las estrategias equivalen a `not majority`, `minority` y `not minority`, más un
  porcentaje de la mayoritaria que vale también con más de dos clases. `all` no se
  ofrece: al sobremuestrear equivale a `not majority`. Empates en la minoritaria:
  gana el primer valor de la clase.
- Solo cuentan para el mínimo de *k* + 1 las clases que van a crecer.
- Con valores perdidos no se imputa nada: error con instrucciones y sin salida.
- imbalanced-learn se importa dentro de la tarea: si falla, es un mensaje del
  widget y no desaparece del lienzo.
- Las tablas dispersas siguen dispersas a la salida. Solo `SMOTE` trabaja en
  disperso; `SMOTENC` y `SMOTEN` convierten a denso internamente.

### Decisiones del widget File Import Pro (tomadas en su alta, 2026-11-09)

- Se llamó «File Import» hasta la 0.5.4; desde la 0.5.5, «File Import Pro». Solo cambió el nombre
  visible: la clase `OWFileImport` y el módulo `owfileimport.py` no se renombran, para que los
  workflows guardados se abran con sus ajustes. La página de ayuda lleva las dos etiquetas
  (`.. _file import pro:`, que es la que busca F1, y `.. _file import:`) y las palabras clave
  incluyen «file import».

- Pedido por el usuario: integrar lo mejor de File y CSV File Import, con carga desde
  URL, vista previa, configuración de columnas, importación avanzada y los formatos
  CSV, TSV, TAB, XLS/XLSX y ARFF; optimizado y muy robusto ante datos anómalos.
- Motor sin Qt en `_fileimport.py`. Todos los formatos terminan en un DataFrame más
  una lista de `ColumnMeta`; convertir a `Table` es otro paso, así que editar columnas
  nunca vuelve a leer el archivo.
- Texto siempre con el motor C de pandas a través de `_Feed`, un objeto con `read()`
  y sin atributo `mode` (así pandas no lo envuelve en `TextIOWrapper`). En esa misma
  lectura transcodifica a UTF-8, cuenta filas irregulares con numpy, informa del
  progreso y permite cancelar. No añadir una segunda pasada sobre el archivo.
- Sin salida Data Frame: solo sirve para *Python Script*, duplica memoria y se obtiene
  con `table_to_frame`.
- Inferencia: textos con hasta 100 valores (y `filas ** 0.7`) son categóricos, si no
  texto; enteros con dos valores, categóricos (como File); columna con al menos un
  95 % de números, numérica; columnas vacías, omitidas con aviso. Nombres `class`,
  `clase`, `target` u `objetivo` se proponen como clase. El texto siempre es meta.
- Filas con campos de más o de menos: se conservan y se informa de cuántas son.
- La columna de pesos de la cabecera de Orange se importa como meta.
- Celdas combinadas de Excel: el valor se copia a todas las que abarca.
- Fechas fuera de 1677–2262: perdidas con aviso (límite de pandas en nanosegundos).
- El contenido manda sobre la extensión. URL solo http/https, también al redirigir,
  con límite de tiempo y de tamaño (500 MB por defecto, configurable).
- El estado se guarda por origen en `source_configs`: la clave es el nombre del
  archivo (sobrevive a mover el workflow) o la URL.

### Decisiones del widget Test & Score Pro (tomadas en su alta, 2026-11-09)

- Pedido por el usuario: partir de Test & Score, con más visualización, comparaciones, tests
  no paramétricos y bayesianos, informe exportable y tablas de resultados en la salida.
- Partes sin Qt: `_tsp_stats.py` (tests), `_tsp_engine.py` (evaluación y salidas),
  `_tsp_plots.py` (figuras) y `_tsp_report.py` (informe). Mismos `scorers` y `Results` que el
  nativo: las puntuaciones y las salidas Predictions y Evaluation Results deben coincidir.
- Rigor: las particiones no son independientes. El test principal con particiones es el t de
  Nadeau-Bengio. El t clásico solo se ofrece como referencia, con aviso. Friedman, Nemenyi y
  Wilcoxon sobre particiones son orientativos y lo dicen, también en la propia figura.
- Bayesiano: `baycomp` con validación cruzada (ρ = 1/k); en el resto, su misma posterior con
  ρ = n_test / n_total, que `baycomp` no permite elegir.
- Sin particiones (dejar uno fuera, sobre entrenamiento, sobre test): McNemar o tests por filas
  e intervalos por remuestreo de filas. McNemar compara aciertos y los tests por filas, error
  absoluto: la recomendación no afirma evidencia sobre otra métrica.
- Orientación: por dentro, puntuaciones orientadas (positivo = A mejor). Lo que ve el usuario
  (tabla, salida, informe) es siempre valor(A) − valor(B) en las unidades de la métrica; en
  errores y rangos, negativo significa que A es mejor. Cada test decide con su propio estadístico.
- Lo que solo difiere por redondeo (tolerancia relativa 1e-13) es igual; una diferencia constante
  es «no evaluable», no evidencia. La tolerancia va siempre valor a valor: una escala global,
  incluso por bloque, hace que un solo valor enorme borre las diferencias reales del resto.
  Dos valores son indistinguibles si sus intervalos valor ± tolerancia tienen un punto común.
  Una diferencia es constante si lo tienen todas; las diferencias limpias (`clean_differences`)
  son las que usan el t, Wilcoxon y el bayesiano.
- Los empates de Wilcoxon y de los rangos usan una tolerancia 10 veces más estricta
  (`TIE_FACTOR`): la constante necesita margen para el ruido, pero un empate falso cambia el
  valor p. Se agrupa por cercanía, no con una rejilla.
- Suelo absoluto por métrica (`noise_floor`), para cuando la métrica vale casi cero, como en un
  ajuste perfecto: 1e-13 × su escala natural (1 en las acotadas y LogLoss, 100 en MAPE, SMAPE y
  CVRMSE, escala de `y` en RMSE y MAE). En MSE no vale el cuadrado de la escala, porque ocultaría
  diferencias reales con `y` muy desplazada: su ruido es 2·δ·RMSE + δ², con δ = 1e-13·máx|y|, valor
  a valor por partición. Una métrica desconocida no lleva suelo.
- 10 particiones por defecto (el nativo, 5), porque con menos los tests apenas tienen potencia.
  Semilla 42 por defecto, la del nativo, para que las particiones coincidan.
- Un hilo por modelo, solo con 5.000 filas o más y sin preprocesador compartido. Cambiar métrica,
  α o ROPE no reentrena; tampoco se reentrena un modelo que no ha cambiado.
- Salidas nuevas: Scores, Fold Scores, Pairwise Comparisons, Ranks y Best Learner.
- Informe: `_tsp_report.py` describe el contenido como una lista de bloques y lo dibuja en HTML;
  `_tsp_pdf.py` lo maqueta en PDF. Cualquier cambio de contenido se hace en los bloques, para que
  los dos formatos digan lo mismo. Un solo formato numérico: coma decimal y científica uniforme.
- PDF con `QPainter` sobre `QPdfWriter`, midiendo alturas, en el hilo de la tarea. `QTextDocument` no
  mantiene un título con su contenido y `QtWebEngine` obliga al hilo de la interfaz. A4 apaisado por
  las tablas anchas y los gráficos. `render_pdf` devuelve un registro de posiciones para los tests.
- Maquetación: títulos, introducciones (`keep_next`) y pies de tabla (`keep_previous`) van con su
  contenido; no se parte una tabla de 8 filas o menos ni la que ocupa menos del 45 % de la altura
  útil; las largas repiten cabecera y dejan al menos 3 filas por página; los números no se parten.
  Al cambiar la maquetación, abre las páginas renderizadas: los tests no ven recortes en los gráficos.

### Decisiones de la ventana deslizante de Test & Score Pro (0.4.0, 2026-11-11)

- Pedido por el usuario: validación por ventana deslizante para series temporales, elegible junto a los
  demás muestreos, con entrenamiento inicial en %, filas o hasta fecha, inicio por fila o fecha, avance
  creciente o de tamaño fijo, test, fin por fecha y multi-horizonte (varias variables objetivo).
- Muestreo `WINDOW = 6`, añadido al final para no romper ajustes guardados. Motor sin Qt en
  `_tsp_window.py`: `plan_windows` calcula las ventanas sin entrenar (vista previa) y la evaluación usa
  ese mismo plan con `WindowValidation`, subclase de `Validation` de Orange: cada iteración es una
  partición de Results y el preprocesador se ajusta solo con el entrenamiento de cada iteración.
- Orden por una variable de tiempo (la de Orange3-Timeseries si la hay) o por el de las filas. Sin
  fecha: fuera con aviso; desordenadas: se ordenan. Un corte nunca separa filas con la misma fecha.
- Test, hueco y paso en filas o en tiempo (meses y años de calendario). Todas las fronteras se cuentan
  desde el origen, nunca desde otra frontera: si no, un inicio a fin de mes pierde días (0.4.1).
- El último test incompleto se descarta por defecto (seleccionable). Más de 2.000 entrenamientos
  (iteraciones × modelos × objetivos) esperan al botón Evaluar.
- Multi-horizonte: un modelo por objetivo e iteración; los demás objetivos pasan a metas, nunca a
  atributos. Las filas sin valor en algún objetivo se descartan al recibir los datos, antes de
  formar ventanas o particiones, para todos los objetivos a la vez (todos usan las mismas filas), y
  se informa de cuántas faltaban en cada uno (0.4.2). Una iteración sin entrenamiento o sin test
  para algún objetivo se omite con aviso; nunca para la evaluación. Objetivos numéricos y categóricos
  mezclados: error. En la comparación entran los modelos que van bien en todos los objetivos.
  Cambiar el objetivo analizado no reentrena.
- Tests: el principal es Diebold-Mariano con la corrección HLN y la varianza a largo plazo hasta
  h − 1 (h = posición del objetivo, o fijo en Opciones avanzadas), sobre la pérdida de la métrica
  elegida. No se ofrecen Nadeau-Bengio ni McNemar; t, Wilcoxon, bayesiano (ρ = 0) y Friedman sobre
  iteraciones son orientativos y lo dicen. Con tests solapados, DM usa la predicción más reciente.
- Salidas: Predictions y Fold Scores con iteración, fechas de la ventana y objetivo; nueva Horizon
  Scores. Pestañas Ventanas, Iteraciones y Horizontes tras Puntuaciones (`settings_version` 2).

### Decisiones del widget Data Table Pro (tomadas en su alta, 0.5.0, 2026-11-13)

- Pedido por el usuario: partir del Data Table nativo, con varias tablas en pestañas, ordenar y
  reordenar, editar, buscar y reemplazar (regex), prefijo y sufijo, renombrar, tipo y rol; visual,
  versátil, robusto y eficiente con cientos de miles de filas.
- Dos salidas, «Data» y «Selected Data», que son siempre las de la PESTAÑA ACTIVA (decisión del
  usuario en la 0.6.0; antes hubo cinco pares numerados y luego dos). Al cambiar de pestaña se
  envían las de la nueva; cada pestaña conserva su selección; la pestaña activa se guarda con el
  workflow (`active_tab`, que se recupera cuando han llegado las entradas). Las pestañas no llevan
  número. `replaces` conserva los enlaces antiguos desde «Data 1» y «Selected Data 1»; los de las
  demás salidas numeradas se pierden al abrir el workflow. Al quitar el enlace de la pestaña activa,
  salen las de la que queda abierta.
  Cada salida se llama como el nodo de origen (de `_OWBaseWidget__process_signal_input`) o la tabla.
- Motor sin Qt en `_dtp_engine.py`: cada tabla se pasa una vez a columnas de numpy y todo opera
  por columnas o por valor distinto. Modelo Qt perezoso propio (el `TableModel` de Orange es de
  solo lectura). Selección siempre por rangos: `isColumnSelected` y `selectedIndexes` de Qt
  recorren todas las filas y son lentísimos con tablas grandes.
- Ordenar es estable desde el orden actual; desconocidos al final; las categóricas, por el orden
  de sus valores. Las columnas se reordenan en la cabecera y la salida respeta el orden dentro de
  cada rol.
- Prefijo y sufijo solo en texto y categóricas: las numéricas y de fecha no se tocan, con aviso.
  Reemplazar en una categórica cambia cada valor distinto y el nuevo ocupa el lugar del antiguo;
  por «» o «?», desconocido. Un reemplazo que no da un valor válido en una numérica o de fecha se
  rechaza y se cuenta.
- Precisión: el editor recibe el texto visible si es exacto y, si redondea, el valor completo
  (`edit_text`); confirmar sin cambios no es una edición. Buscar y reemplazar trabajan sobre el
  TEXTO VISIBLE (0.5.2: sobre el valor completo tocaban dígitos ocultos); las celdas sin
  coincidencia o cuyo número no cambia no se tocan, y reescribir una celda que se veía redondeada
  se avisa con un recuento (`last_rounded`). El formato vectorizado debe dar lo mismo que `str_val`
  y `repr_val`: redondeo de numpy, 0.0 y −0.0 distintos (agrupar por bits), fechas sin dividir los
  nanosegundos entre 1e9.
- Fechas: sin zona escrita se toma la de la columna; una hora en una columna de solo fechas activa
  `have_time`.
- Tipo y rol en varias columnas: atómicos (o todas o ninguna, con error). Un prefijo que supera el
  máximo de valores se revierte.
- Columnas de texto siempre meta (Orange lo exige). Número a fecha: segundos desde 1970. Las
  conversiones fallidas se cuentan por columna.
- «Columnas seleccionadas» (ámbito, tipo y rol): las columnas enteras seleccionadas; si no hay,
  con filas completas la columna de la celda actual y, si no, las de las celdas seleccionadas.
- Deshacer y rehacer con instantáneas de las columnas afectadas, hasta 50 pasos, también para lo
  restaurado del workflow. Cada operación de datos va a un registro serializable (filas sueltas
  comprimidas con zlib) que se guarda con el workflow (`stored_changes`, por identificador de
  pestaña) junto con la firma (columnas y número de filas) y una huella de TODO el contenido (no de
  una muestra; sin ids, que cambian al releer). Al abrir: primero por nombre exacto; por huella solo
  en `handleNewSignals`, con todas las entradas ya presentes y un único candidato (si hay varios, se
  avisa y no se aplica). Firma o huella distintas: se descarta con aviso. Cambios sin entrada: se
  avisa y se conservan. Los avisos se acumulan por pestaña. El orden se repite tras los datos.
- Salidas: solo se envía lo que cambia (comparación por identidad con lo último enviado); por eso
  las salidas se guardan por versión del estado y no se invalidan al refrescar.
- El filtro rápido solo cambia la vista: «Data N» lleva todas las filas, pero con el filtro activo
  buscar, reemplazar y el prefijo actúan solo sobre las filas visibles, y el ámbito lo dice.
- Tablas dispersas: se muestran y emiten densas, con aviso, hasta 50 millones de celdas.
- En los tests, borrar los widgets (`deleteLater` + `sendPostedEvents`) antes de salir, o salir con
  `os._exit`; si no, el intérprete puede terminar con SIGBUS. Los temporizadores, siempre hijos del
  widget.

### Decisiones del widget Nomogram Pro (tomadas en su alta, 0.7.0, 2026-11-14)

- Pedido por el usuario: partir del Nomogram nativo y mejorarlo; clasificación y regresión, con
  todos los modelos del panel Model posibles, no solo regresión logística y Naive Bayes.
- Motor sin Qt en `_nomo_engine.py`. Todo se expresa en columnas *raw*, una por clase (una en
  regresión); `TargetView` deriva la puntuación de la clase objetivo, así que cambiar la clase, la
  escala, el orden o los valores no recalcula nada. Caché de los 4 últimos análisis.
- Entradas Model, Data (referencia; si falta, los `original_data` del modelo, avisado como
  información) e Instance (primera fila, por nombre). Salidas Features, Instance (con la predicción
  real como clase) y Contributions.
- Modo exacto: modelos con `skl_model.coef_` (pesos por sondeo de la función de decisión, así vale
  también PLS) y Naive Bayes. Cada atributo del modelo se lleva a su atributo original recorriendo
  `compute_value` solo por `Transformation` de una variable (sin `__call__` propio ni
  `ReplaceUnknownsRandom`); si alguno combina atributos, aproximado con el motivo. Un `Discretizer`
  sobre el original se dibuja por tramos. La exactitud se VERIFICA con los datos (tolerancia
  relativa 1e-7); si falla, pasa a aproximado.
- Puntuación exacta de la clase c: raw_c − media de las demás (con dos clases, el log-odds). El link
  a probabilidad es logístico exacto con dos clases (se ajusta a·s + b y se comprueba); si no, una
  calibración isotónica aproximada, y con más de dos clases solo si es buena en casi todas las filas
  (error medio ≤ 0,05, percentil 95 ≤ 0,10 y máximo ≤ 0,25; si no, el pie muestra la puntuación).
  Nada que no sea finito se presenta como exacto. Sin probabilidades (hinge, LinearSVC): puntuación
  de decisión.
- Modo aproximado: dependencia parcial y ajuste aditivo directo (P-spline con penalización de
  segundas diferencias y λ elegido en un 30 % apartado: el más fuerte a menos de un 5 % del mejor),
  en probabilidad y en log-odds. Automático = el de menor error medio, con un 5 % de ventaja para la
  dependencia parcial. Los dos se miden en las mismas filas apartadas. El ajuste aditivo, como mucho
  1.200 columnas.
- El nomograma es repetible: la muestra es al azar con semilla fija y no depende del orden de las
  filas (`canonical_order`), y ni las filas de fondo de la dependencia parcial (unas 100.000
  predicciones) ni el tamaño de los trozos dependen del reloj. Solo un modelo que pasaría de 40 s usa
  menos filas, con aviso. No volver a un presupuesto de tiempo (0.7.2 y 0.7.4).
- El modelo predice por trozos en un hilo aparte y se comprueba cada 50 ms si hay que parar.
- Datos de referencia: con menos de 20 filas o sin valores conocidos se usan los del entrenamiento, y
  se avisa. Las categorías raras llevan filas aparte, solo para estimar su efecto.
- Contributions: solo los atributos mostrados tienen puntos; fila Base + contribuciones = puntuación.
- La predicción mostrada es siempre la del modelo real; aviso si la suma se aleja (en aproximado,
  más de máx(0,05, 2·error medio) en probabilidad o máx(10 % de la desviación, 2·error medio) en
  regresión). Fidelidad alta con R² ≥ 0,95, media ≥ 0,8, baja por debajo (aviso).
- Puntos: el atributo de mayor rango entre los mostrados ocupa 100; los ocultos se suman en «Otros
  atributos» con su contribución actual. Efectos no monótonos (más de un 3 % del rango): curva con
  x = puntos e y = valor, arrastre en vertical.
- Banda: dispersión 5–95 % de los árboles de un bosque por bagging, o residuos 5–95 % en regresión.
- Clase por defecto: la positiva en las binarias («1», «yes», «sí»…; si no, la segunda).
- La escena se redibuja entera al cambiar la vista y solo su parte dinámica al mover un valor; el
  arrastre lo gestiona la vista (no los items, que se recrean). El ancho reserva la barra vertical.

### Decisiones del widget Gualbe Datasets (tomadas en su alta, 0.9.0, 2026-12-24)

- Pedido por el usuario: explorar visualmente el repositorio https://github.com/gualbe/datasets
  (carpetas, subcarpetas y categorías) y cargar sus datasets en cualquier formato, incluidos conjuntos
  de imágenes y ZIP, con vista previa como en File Import Pro.
- Motor sin Qt en `_gds_engine.py`, piezas visuales en `_gds_view.py`. Las tablas las lee el motor de
  File Import Pro (`_fileimport.py`); un fallo de lectura se corrige allí.
- Un clic solo enseña; Cargar o doble clic cambia la salida. La vista previa baja solo lo necesario
  (peticiones parciales; de un ZIP, su índice y las imágenes de la muestra).
- La lista de datasets va en el paquete (`gualbe_datasets.json.gz`, que genera
  `assets/generar_catalogo.py`) y se actualiza sola, como mucho cada 6 horas. Un dataset es un nombre
  de archivo sin extensión en una carpeta: sus formatos son una sola tarjeta.
- Categorías, títulos y roles salen de `ciencia_de_datos/catalogo.csv` y de las fichas XLSX del
  repositorio; donde no hay, la tarea se deduce del nombre de la carpeta.
- Descargas en `gualbe_datasets`, dentro de los datos de Orange y fuera de la carpeta de la versión:
  2 GB como mucho, sin contar las imágenes, que usan los datos cargados. El workflow guarda la ruta y
  el sha: con copia local no hace falta conexión, y si el archivo cambia en GitHub se avisa.
- Imágenes: las columnas de *Import Images* de Image Analytics (`category`, `image name`, `image` con
  `type=image` y `origin`, `size`, `width`, `height`).
- Tests sin red: `cache_folder` y `server` son atributos de clase que se sustituyen.

### Decisiones del panel de tutoriales de Gualbe Datasets (0.10.0, 2026-12-25)

- Pedido por el usuario: a la derecha, la página del dataset elegido en su libro
  (https://gualbe.github.io/libro-datasets-orange/), con elementos que sirvan para trabajar en el
  workflow, y un filtro que deje solo los datasets con tutorial.
- Partes: `_gds_book.py` (sin Qt: descarga, lectura y composición de la ficha), `_gds_panel.py` (panel) y
  `_gds_canvas.py` (lienzo).
- El libro tiene todos los derechos reservados: en el paquete y en los tests va solo la lista de fichas
  (`"book"` en `gualbe_datasets.json.gz`), nunca su contenido. Las páginas se piden al verlas, con la
  ventana abierta, y se guardan. Los tests usan una ficha inventada con el mismo formato.
- La página se compone de nuevo, sin sus scripts. Sus controles son enlaces `gualbe:<orden>/<dato>`, que
  recibe `_on_book`; los demás se abren en el navegador del usuario. Si el libro cambia de formato, se
  pierden botones, no el texto.
- Se ve con el navegador de Qt, que hay que importar antes de crear la `QApplication`, y esta necesita un
  nombre (`QApplication(["x"])`; con `[]`, Qt aborta). Sin él, o sin pantalla (el de Qt 6.8 se cierra en
  `offscreen`), un `QTextBrowser` sin gráficos. Para probar el navegador en Orange-Gualbe:
  `QT_QPA_PLATFORM=cocoa … tests/test_gualbedatasets.py prueba_tutorial`.
- Montar un flujo es un solo «Deshacer» y no pisa lo que haya en el lienzo. Los widgets del libro que
  abren datos (*Datasets*, *File*, *Import Images*) son este mismo; si hacen falta más archivos, se
  añaden otros Gualbe Datasets, vacíos si el archivo no es de la ficha. Los widgets llegan con sus
  opciones de fábrica y los pasos van en una nota.
- Canales: el rotulado en la flecha; si no, el que el libro rotula en otra flecha del mismo widget; si
  no, el que propone Orange, con los datos preparados de Preprocess antes que su receta. Entre datos y
  *Hierarchical Clustering* se intercala Distances. Lo que no se puede conectar se dice.
- Si faltan widgets de otro add-on o hay que bajar más de 20 MB, se pregunta antes.

### Tareas en segundo plano (0.7.5)

- Los widgets con tareas heredan de `ReleasingConcurrentMixin` (`_concurrent.py`), no de
  `ConcurrentWidgetMixin`: el de Orange conserva en memoria todos los resultados anteriores.

### Workflows de ejemplo (0.8.0)

- Cinco, en `orangecontrib/orange_gualbe_toolbox/tutorials/`, con sus datos al lado. No se editan a
  mano: se describen en `assets/generar_ejemplos.py`, que los monta con los widgets reales. Se
  generan con Orange.app (3.40): generados con la 3.41 no se abrirían bien en la 3.40.
- Los datos son copias exactas de los de `manual/datos/` (lo comprueba un test). Los del ejemplo 5 se
  bajan de GitHub: generarlo necesita conexión y deja en `tests/datos/` la copia con la que se prueba.
- Las notas dan cifras: `comprueba_contenido`, en `tests/test_ejemplos.py`, las contrasta. Si cambia
  un widget, regenera los ejemplos y repite sus capturas (`--imagenes`; ver el manual).

## Manual de usuario

PDF en `manual/`; web en `docs/`, que publica GitHub Pages en
https://gualbe.github.io/orange_gualbe_toolbox/. Desde Orange se abre en Help → Add-on User Manuals
(`_manuales.py`). El Word del que sale el PDF se queda en este equipo: ni en git ni en la web. Ojo: `doc/` es la ayuda de Orange y sí va en el
paquete; `manual/` y `docs/` no. Cómo se rehace todo: `manual/fuentes/LEEME.md`.

- El texto está una sola vez, en `manual/fuentes/capitulos.py`, escrito con piezas (`P`, `T`, `FIG`…)
  que `wdoc.py` convierte en Word y `manual_web.py` en HTML. La web añade la ayuda completa
  (`doc/widgets/*.rst`) y los cinco ejemplos con su descarga.
- `montar.sh` lo monta y lo comprueba en una carpeta temporal; con `--guardar`, sustituye lo del
  repo. `montar.sh --web --guardar` rehace solo la web. No edites a mano el Word ni `docs/`. Después de
  guardar, `git add -A docs`.
- Las cifras y capturas salen de ejecutar los ejercicios en Orange 3.40 (`capturas.sh`). Si cambia el
  comportamiento de un widget, repite los suyos.

## Widgets

| Widget | Fichero / clase | Qué hace |
|---|---|---|
| SMOTE | `owsmote.py` / `OWSmote` | Balancea las clases con instancias sintéticas (SMOTE, SMOTENC o SMOTEN); gráfico antes/después. |
| File Import Pro | `owfileimport.py` / `OWFileImport` (motor en `_fileimport.py`) | Importa desde archivo o URL (CSV, TSV, TAB, XLS/XLSX y ARFF) con vista previa, edición de columnas e importación avanzada. |
| Data Table Pro | `owdatatablepro.py` / `OWDataTablePro` (motor en `_dtp_engine.py`) | Muestra varias tablas en pestañas y las edita: ordenar, reordenar, editar, buscar y reemplazar, tipos y roles; sus salidas Data y Selected Data son las de la pestaña activa. |
| Gualbe Datasets | `owgualbedatasets.py` / `OWGualbeDatasets` (motor en `_gds_engine.py`, vistas en `_gds_view.py`, tutorial en `_gds_book.py`, `_gds_panel.py` y `_gds_canvas.py`) | Explora por carpetas o categorías el repositorio gualbe/datasets de GitHub y carga sus tablas, conjuntos de imágenes y ZIP, con vista previa y el tutorial del libro, que monta su flujo en el lienzo. |
| Nomogram Pro | `ownomogrampro.py` / `OWNomogramPro` (motor en `_nomo_engine.py`) | Nomograma de cualquier modelo de clasificación o regresión: exacto para los aditivos (verificado) y aproximado, con su fidelidad, para el resto; predicción siempre del modelo real. |
| Test & Score Pro | `owtestscorepro.py` / `OWTestScorePro` (`_tsp_*.py`) | Evalúa modelos como Test & Score, también con ventana deslizante para series temporales, y los compara con tests rigurosos, gráficos, tablas de resultados e informe HTML o PDF. |

## Pruebas

```bash
../orange-hub/scripts/probar.sh .            # humo + tests/test_*.py + ayuda + paquete
../orange-hub/scripts/probar.sh . --rapido   # solo humo y tests, en Orange.app
```

Cada `tests/test_*.py` es un script ejecutable con el Python de Orange que sale con
código distinto de 0 si algo falla. `probar.sh` lanza los tests solo en Orange.app:
para Orange-Gualbe.app, ejecuta a mano
`PYTHONNOUSERSITE=1 PYTHONPATH=$PWD /Applications/Orange-Gualbe.app/Contents/MacOS/python tests/test_<widget>.py`.
Las capturas de la ayuda se regeneran con `assets/generar_imagenes.py`; la cabecera del README, con
`assets/cabecera.py`. El README, en inglés y español, y la ficha de PyPI siguen
`../orange-hub/conocimiento/presentacion.md`; lo de construir y publicar va en `DESARROLLO.md`.
`tests/comprobar_wheel_ejemplos.py <wheel>` no lo lanza `probar.sh`: comprueba que Orange encuentra y
abre los ejemplos desde el paquete.

El sdist lleva `tests/` con sus datos (`MANIFEST.in`) y se puede probar desde él; lo que necesita
`assets/` o `manual/` se salta y lo dice («SALTADO: …»). Si un test usa un tipo de dato nuevo, añádelo
a `MANIFEST.in`.

## Ficheros comunes con los otros add-ons

Iguales en todos salvo el nombre del paquete: `.github/workflows/publish.yml`,
`.gitignore`, `LICENSE`, `doc/conf.py` (salvo idioma y estáticos), la estructura de
`pyproject.toml` y la cabecera de `widgets/__init__.py` (`WIDGET_HELP_PATH`). Si un
cambio toca uno de ellos, dilo en el informe a la coordinadora.
Otros no se cambian aquí, se copian: `assets/ejemplos_lienzo.py`, `assets/cabecera.py`, `_manuales.py`,
`tests/test_manuales.py` y `tests/comprobar_wheel_ejemplos.py`, de `../orange-hub/plantilla/`, y el generador de la web,
`manual/fuentes/web/`, entero desde `../orange_gualbe_fs` (si le falta algo, se pide a su sesión).
`../orange-hub/scripts/comparar.sh <ruta>` muestra cuánto difiere.

## Cierre obligatorio de cada mantenimiento

Skill `orange-release`. En resumen: pruebas en verde → `version` en
`pyproject.toml` (parche para correcciones, menor para funciones nuevas), en `CITATION.cff` y en
`manual/fuentes/manual.py` →
sección `## X.Y.Z (AAAA-MM-DD)` en `CHANGELOG.md` → si cambia un widget, su ayuda y,
si procede, la tabla del README → `manual/fuentes/montar.sh --guardar`, porque el PDF y la web llevan la
versión → commit en `main` («Descripción (X.Y.Z)») →
`../orange-hub/scripts/publicar.sh .` (push, release `vX.Y.Z`, CI a PyPI e
instalación en Orange.app y Orange-Gualbe.app). Los cambios que solo afectan al
repo no necesitan versión nueva.

## Pendientes conocidos

Ninguno.
