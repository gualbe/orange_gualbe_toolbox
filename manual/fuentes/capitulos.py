# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_toolbox. See the LICENSE and NOTICE files for details.
"""Texto del manual, capítulos 1 a 10. No se ejecuta solo: lo leen manual.py (Word) y
manual_web.py (web), que le dan las piezas con las que escribir: H, P, B, T, FIG, caja…"""

# ------------------------------------------------------------- 1
H("1. Antes de empezar", 1)
P("Toolbox Gualbe añade a Orange seis widgets que cubren el camino completo de un análisis: encontrar y traer los datos, dejarlos limpios, balancear las clases, comparar modelos con rigor y explicar el modelo elegido. Este manual enseña a usarlos **haciendo**: cada capítulo presenta un widget y después lo pone a trabajar en ejercicios guiados, con el resultado que debes obtener.")
caja("consejo", "Los resultados de este manual se han obtenido ejecutando cada ejercicio con Orange 3.40 y Toolbox Gualbe 0.9.0. Con otra versión de Orange puede variar algún decimal. Los tiempos de cálculo dependen siempre de tu ordenador.", titulo="Sobre los resultados")
H("¿Qué widget necesito?", 2)
T(["Quiero…", "Widget", "Capítulo"], [
  ["Abrir un CSV, un Excel, un ARFF o una dirección web, y corregir tipos y roles", "**File Import Pro**", "2"],
  ["Corregir valores, renombrar columnas o ver varias tablas a la vez", "**Data Table Pro**", "3"],
  ["Entrenar con clases muy desiguales", "**SMOTE**", "4"],
  ["Saber qué modelo es mejor y si la diferencia es real o casual", "**Test & Score Pro**", "5"],
  ["Entender por qué un modelo predice lo que predice", "**Nomogram Pro**", "6"],
  ["Encontrar datos para practicar o enseñar, también de imágenes", "**Gualbe Datasets**", "7"],
  ["Ver todo el proceso junto", "Los de los capítulos 2 a 6, encadenados", "8"]], [10.2, 4.6, 2.2])
H("Instalación", 2)
i = Pasos(); i("Abre Orange y ve al menú **Options → Add-ons…**", "Pulsa **Add more…**, escribe `orange_gualbe_toolbox` y acepta.", "Marca el add-on en la lista, pulsa **OK** y **reinicia Orange**.", "Comprueba que en el panel izquierdo aparece la categoría **Toolbox Gualbe**, de color morado, con sus seis widgets.")
P("Si usas Orange desde Python, instálalo en su mismo entorno con `pip install orange_gualbe_toolbox`.")
H("Lo imprescindible de Orange", 2)
B("**Añadir un widget**: haz clic en él en el panel izquierdo, o haz clic derecho en el lienzo y escribe su nombre.",
  "**Conectar**: arrastra desde el borde derecho de un widget hasta el borde izquierdo de otro.",
  "**Abrir**: doble clic sobre el widget. **Renombrar**: selecciónalo y pulsa **F2**.",
  "**Ayuda**: con el widget abierto, pulsa **F1** o el icono **?** de su barra inferior. Los seis tienen su ayuda en español.",
  "**Este manual**: se abre desde el menú **Help → Add-on User Manuals → Toolbox Gualbe**. Es la versión web, así que hace falta conexión.")
H("Elegir qué viaja por una conexión", 3)
P("Muchos widgets tienen varias salidas o entradas, y Orange elige una pareja por su cuenta. Cuando no sea la que quieres, haz **doble clic sobre la línea** y arrastra de la casilla de salida a la de entrada correctas. Si la entrada admite un solo enlace, el anterior se quita solo.", sig=True)
FIG("dialogo", "La ventana **Edit Links**: aquí la salida __Data__ de Data Table Pro va a la entrada __Data__ de Impute.", 9)
caja("atencion", "Al conectar **Data Table Pro** con otro widget, Orange elige por defecto **Selected Data** (solo las filas seleccionadas). Si no hay nada seleccionado, al siguiente widget no le llega nada. Para enviar la tabla completa, cambia el enlace a **Data → Data**. Es el tropiezo más habitual y saldrá en varios ejercicios.")
H("Lo que comparten los seis widgets", 2)
T(["Elemento", "Para qué sirve"], [
  ["**Apply Automatically** o **Send Automatically**", "Con la casilla marcada, cada cambio se aplica al momento. Desmárcala para preparar varios cambios y aplicarlos de una vez con el botón."],
  ["Barra inferior", "Acceso a la ayuda y al informe, número de filas que entran y salen, y mensajes."],
  ["Mensajes", "Rojo: error, no hay resultado. Amarillo: aviso, hay resultado pero conviene leerlo. Azul: información. Pasa el ratón por encima para leer el texto entero."],
  ["Iconos de tipo", "**N** numérica, **C** categórica, **S** texto, **T** fecha u hora."],
  ["Roles", "**Atributo**: sirve para predecir. **Clase** u **objetivo**: lo que se predice. **Meta**: acompaña a la fila (nombre, código…), pero los modelos no la usan."]], [5.2, 11.8])
H("Los datos de los ejercicios", 2)
P("Junto a este manual hay una carpeta llamada `datos` con tres archivos. Cópiala donde te resulte cómodo. Otros usan tablas que ya vienen con Orange: se abren con el widget **File**, en su lista desplegable. Los dos del capítulo 7 bajan los datos de Internet.")
T(["Archivo", "Contenido", "Ejercicios"], [
  ["`clientes_telecom.csv`", "400 clientes **ficticios** de una compañía telefónica; hay que predecir si abandonan. Está sucio a propósito.", "1, 3, 4, 6 y caso final"],
  ["`ventas.xlsx`", "Ventas **ficticias** de seis tiendas, con dos hojas y celdas combinadas.", "2 y 4"],
  ["`pasajeros_aereos.csv`", "Pasajeros mensuales de líneas aéreas, 1949-1960 (serie clásica de Box y Jenkins), en miles, preparada para predecir los tres meses siguientes.", "8"],
  ["`zoo`, `heart_disease`, `housing`", "Tablas de ejemplo incluidas en Orange.", "5, 7, 9 y 10"],
  ["`wine`, `traffic_signs_imagenes`", "Del repositorio gualbe/datasets de GitHub. Se cargan con **Gualbe Datasets**.", "11 y 12"]], [5.0, 9.0, 3.0])
H("Ejemplos listos para abrir", 2)
P("El add-on trae cinco flujos ya montados, con sus datos y con notas que los explican. Abre **Help → Example Workflows** y elige uno de los que empiezan por **Toolbox Gualbe**. Usan los **mismos datos** que los ejercicios, así que sirven para ver el resultado antes de empezar o para comparar el tuyo.")
T(["Ejemplo", "Qué muestra", "Relacionado con"], [
  ["**1**. Importar un CSV difícil y limpiarlo", "Las ciudades antes y después de corregirlas, y un Excel en otra pestaña", "Ejercicios 1 a 4"],
  ["**2**. Por qué se marcharía este cliente", "El nomograma del cliente de riesgo", "Caso práctico, pasos 4 y 5"],
  ["**3**. SMOTE solo en el entrenamiento", "El mismo modelo, con y sin SMOTE. Omite la ciudad y rellena los huecos tras separar los datos: por eso sus cifras no son las del ejercicio", "Ejercicio 6"],
  ["**4**. Predecir el futuro sin hacer trampas", "La ventana deslizante con hueco, con las mismas cifras", "Ejercicio 8"],
  ["**5**. Empezar con un dataset de GitHub", "Un dataset del repositorio y las variables que distinguen sus clases. Necesita conexión la primera vez", "Ejercicio 11"]], [5.2, 7.2, 4.6], 9)
FIG("ejemplo2", "El ejemplo 2 recién abierto: las notas dicen qué mirar en cada widget.", 15.5)

# ------------------------------------------------------------- 2
H("2. File Import Pro: traer los datos", 1)
FICHA("owfileimport", "Lee un archivo o una dirección web, **deduce** formato, codificación, separador, cabecera, tipos y roles, y te deja corregirlo todo a la vista.", "ninguna.", "__Data__, la tabla importada.")
H("La ventana de File Import Pro", 2)
FIG("e1_vent", "Ventana de File Import Pro con la importación avanzada desplegada.")
LEYENDA("**Origen**: un archivo (con **…** o arrastrándolo a la ventana) o una URL.", "**Formato**: automático. En los Excel aparece aquí la **Hoja**.", "**Importación avanzada**: plegada por defecto. Entre paréntesis, lo que ha detectado.", "**Resumen**: filas, columnas, valores perdidos y reparto de tipos.", "**Columnas**: haz clic en el nombre, el tipo o el rol para cambiarlos.", "**Vista previa**: las primeras 100 filas, tal como quedarán.", "**Aplicar**: solo o con el botón.")
P("Admite CSV, TSV, TAB de Orange, Excel (XLSX y XLS) y ARFF, también comprimidos. Con una URL, los enlaces para compartir de Google Sheets, Google Drive y Dropbox se convierten solos en descargas directas.")

EJER(1, "Importar un CSV difícil", "Leer bien un archivo con líneas de título, punto y coma, coma decimal, tildes y un código propio para los datos que faltan.", "`clientes_telecom.csv`", "Inicial")
P("El archivo viene de un programa de gestión y empieza así:", sig=True)
CODIGO("Exportación del programa de clientes (datos ficticios)", "Fecha de corte: 30/09/2026", "código;nombre;ciudad;alta;antigüedad_meses;contrato;cuota;llamadas_soporte;…", "C0001;Suárez, Sofía;Málaga;19/09/2025;12;Mensual;32,40;1;s/d;No;Sí")
i = Pasos()
i("Coloca en el lienzo **File Import Pro** y **Data Table**, y conéctalos.", "Abre File Import Pro y arrastra a su ventana `clientes_telecom.csv` (o búscalo con **…**).",
  "Observa el resultado: el widget ha tomado la primera línea como cabecera, y casi todas las columnas se llaman __Columna 2__, __Columna 3__… El aviso amarillo de abajo confirma que algo no encaja.")
FIG("e1_mal", "Primer intento: las dos líneas de título estropean la cabecera.", 14)
i("Despliega **Importación avanzada** y pon **Saltar filas** a **2**. Los nombres aparecen al instante. No has tenido que indicar la codificación (Windows-1252), el separador (;) ni la coma decimal: están detectados.",
  "Queda un aviso: 19 valores de `consumo_gb` no son números. Son los «s/d» (sin dato). Ve al final de la casilla **Valores perdidos**, añade `, s/d` y pulsa Intro. El aviso desaparece.")
FIG2("e1_av", "e1_col", "Izquierda: las dos opciones que hay que cambiar. Derecha: las columnas, ya con su tipo y su rol.", 5.6, 10.8)
i("En la tabla de columnas, haz clic en el **Rol** de `alta` y elige **Meta**: la fecha de alta ya está resumida en `antigüedad_meses`.", "Baja hasta `abandono` y pon su rol en **Clase**: es lo que querremos predecir.", "Abre **Data Table** para ver la tabla que ha salido.")
caja("comprueba", "- **400 filas**, **11 columnas** y **0,4 %** de valores perdidos.", "- 4 columnas numéricas, 4 categóricas, 2 de texto y 1 de fecha.", "- `consumo_gb` tiene un 4,8 % de perdidos (19 de 400), y no queda ningún aviso.")
FIG("e1_flujo", "El flujo del ejercicio 1.", 7)
caja("reto", "Mira la columna **Únicos** de `ciudad`. ¿Cuántos valores distintos hay? La empresa solo trabaja en cinco ciudades: ¿qué está pasando? (Solución en el capítulo 10; lo arreglaremos en el ejercicio 3).")
caja("idea", "Empieza siempre por mirar la vista previa y los avisos. Casi todos los problemas de un CSV se resuelven con **Saltar filas**, **Valores perdidos** y los roles. Guarda el flujo: las opciones se guardan con él.")

EJER(2, "Un Excel con hojas y celdas combinadas", "Elegir la hoja correcta y corregir un código numérico que en realidad es una categoría.", "`ventas.xlsx`", "Inicial")
i = Pasos()
i("Añade otro **File Import Pro** y abre `ventas.xlsx`. Solo verás una columna: la primera hoja, «Léeme», es una portada.")
FIG("e2_a", "La hoja «Léeme» no contiene la tabla que buscamos.", 13.5)
i("En **Formato → Hoja**, elige **Ventas 2025**.", "Lee el aviso: la hoja tiene 3 celdas combinadas y su valor se ha **copiado a todas las filas** que abarcan. Por eso `zona` está completa, aunque en Excel solo se vea escrita una vez por grupo.",
  "Fíjate en `tienda`: 101, 102, 201… parecen números, pero son **códigos**; no tiene sentido calcular su media. Haz clic en su **Tipo** y elige **Categórico**.")
FIG("e2_b", "La hoja correcta, con `tienda` ya como categórica.", 14.5)
caja("comprueba", "- **24 filas** y **6 columnas**: 2 numéricas, 3 categóricas y 1 de fecha.", "- `importe` tiene un 4,2 % de perdidos: es una celda con el error `#N/A` de Excel, que se convierte en valor perdido.")
caja("consejo", "Para cambiar varias columnas a la vez, selecciónalas con **Ctrl** o **Mayús** (**Cmd** en Mac) y usa **Cambiar las seleccionadas**. **Restaurar lo detectado** deshace todos tus cambios.")
caja("reto", "¿A qué tienda y trimestre corresponde el importe que falta?")
H("Problemas frecuentes", 2)
T(["Qué ves", "Qué hacer"], [
  ["Todo sale en una sola columna", "Elige el **Separador** a mano en Importación avanzada."],
  ["Letras raras en lugar de tildes", "Cambia la **Codificación**; suele ser Windows-1252 o UTF-8."],
  ["Una columna de números sale como texto o categórica", "Revisa **Decimal** y **Miles**, y añade a **Valores perdidos** los textos que indiquen «sin dato»."],
  ["Un identificador largo pierde cifras", "Cambia su tipo a **Texto**."],
  ["Día y mes intercambiados", "Fija el **Orden de fechas**."],
  ["Una URL devuelve una página web", "La dirección lleva a una página, no al archivo. Copia el enlace de descarga."]], [6.8, 10.2])

# ------------------------------------------------------------- 3
H("3. Data Table Pro: ver y limpiar", 1)
FICHA("owdatatablepro", "Muestra una o varias tablas en pestañas y permite **editarlas** como en una hoja de cálculo, sin tocar el archivo original.", "__Data__ (admite varias tablas; cada una abre una pestaña).", "__Data__, la tabla completa de la pestaña activa, y __Selected Data__, sus filas seleccionadas.")
H("La ventana de Data Table Pro", 2)
FIG("e3_vent", "Data Table Pro con las barras y los colores activados.")
LEYENDA("**Tabla**: qué pestaña está activa y cuántos cambios llevas.", "**Buscar y reemplazar**: también con expresiones regulares.", "**Prefijo y sufijo** para columnas de texto y categóricas.", "**Columna**: nombre, tipo y rol de la columna seleccionada.", "**Vista**: filtro, barras y colores. Más abajo, **Cambios**: deshacer, rehacer, orden original y restablecer.", "**Pestañas**: un lápiz junto al nombre indica que la tabla tiene cambios.", "**Mensajes**: el resultado de la última operación.")
T(["Acción", "Cómo se hace"], [
  ["Ordenar filas", "Clic en el nombre de la columna; otro clic invierte el orden"],
  ["Mover una columna", "Arrastra su cabecera"],
  ["Editar una celda", "Doble clic, escribe y pulsa Intro. Vacía o con `?` queda como desconocida"],
  ["Seleccionar una columna entera", "Clic derecho en la cabecera → **Seleccionar la columna**"],
  ["Deshacer y rehacer", "**Ctrl+Z** y **Ctrl+Y**, hasta 50 pasos"], ["Buscar; coincidencia siguiente y anterior", "**Ctrl+F**; **F3** y **Mayús+F3**"], ["Copiar para pegar en una hoja de cálculo", "**Ctrl+C**"]], [6.2, 10.8])
P("En Mac, usa **Cmd** en lugar de **Ctrl**.")

EJER(3, "Limpiar los datos de clientes", "Dar la vuelta a los nombres, unificar las ciudades mal escritas y renombrar una columna.", "La salida del ejercicio 1", "Medio")
i = Pasos()
i("Partiendo del ejercicio 1, añade **Data Table Pro** y **Distributions**, y conéctalos en cadena.", "Haz doble clic en la línea entre Data Table Pro y Distributions y cambia el enlace a **Data → Data**.")
FIG("e3_flujo", "El flujo del ejercicio 3.", 9)
P("**Primera parte: de «García, Ana» a «Ana García».**", sig=True)
i("Clic derecho en la cabecera de `nombre` → **Seleccionar la columna**.",
  "En **Buscar** escribe `^(.+), (.+)$` y en **Reemplazar**, `\\2 \\1`. Marca **Expresión regular** y elige el ámbito **Columnas seleccionadas**.",
  "Pulsa **Buscar**: el widget encuentra 400 coincidencias. Pulsa **Reemplazar todo**.")
FIG("e3_busca", "La búsqueda preparada, con la columna `nombre` seleccionada.")
caja("consejo", "La expresión se lee así: `^` es el principio y `$` el final; cada `(.+)` captura un trozo de texto. El primero es el apellido y el segundo, el nombre. `\\2 \\1` los escribe en orden inverso.", titulo="Cómo se lee la expresión")
P("**Segunda parte: cinco ciudades, no doce.**", sig=True)
i("Selecciona la columna `ciudad` del mismo modo.", "Haz estos cinco reemplazos, uno detrás de otro, siempre con el ámbito **Columnas seleccionadas** y sin marcar **Distinguir mayúsculas**:")
T(["Buscar", "Reemplazar", "Expresión regular", "Celdas que cambian"], [
  ["`^sev.*la$`", "`Sevilla`", "Sí", "17 (sevilla, SEVILLA y Sevlla)"], ["`^granada$`", "`Granada`", "Sí", "1"], ["`Malaga`", "`Málaga`", "No", "12"], ["`Cadiz`", "`Cádiz`", "No", "5"], ["`Cordoba`", "`Córdoba`", "No", "4"]], [4.2, 3.6, 3.7, 5.5])
P("**Tercera parte: últimos retoques.**", sig=True)
i("Selecciona `cuota` y, en el panel **Columna**, cambia el nombre a `cuota_mensual` y pulsa **Aplicar**.", "Marca **Barras en las columnas numéricas** y **Colores de las categóricas**, y haz clic dos veces en la cabecera `llamadas_soporte` para ver primero a quienes más llaman.", "Abre **Distributions** y elige `ciudad`.")
FIG("e3_dist", "Después de limpiar, cinco ciudades en lugar de doce.", 9)
caja("comprueba", "- El panel **Tabla** dice **7 cambios**.", "- Sevilla 130, Málaga 105, Cádiz 66, Córdoba 58 y Granada 41. En total, 400.", "- El cliente con más llamadas (6) es el C0248, Ana Vázquez, de Córdoba.")
caja("reto", "Selecciona `cuota_mensual` e intenta añadirle el sufijo ` €`. ¿Qué responde el widget y por qué?")
caja("idea", "Los cambios se guardan con el flujo y se repiten al abrirlo, siempre que llegue **la misma tabla**. Si los datos han cambiado, el widget los descarta y avisa, para no editar filas equivocadas.")

EJER(4, "Dos tablas y una selección", "Trabajar con varias tablas en pestañas y enviar solo las filas elegidas.", "Ejercicios 1 y 2", "Inicial")
i = Pasos()
i("Coloca los dos **File Import Pro** de los ejercicios 1 y 2 y cámbiales el nombre con **F2**: `Clientes` y `Ventas`.", "Conecta ambos a un mismo **Data Table Pro**: se abren dos pestañas con esos nombres.",
  "Añade dos **Data Table** y llámalos `Tabla completa` y `Selección`. Conecta el primero con **Data → Data** y el segundo con **Selected Data → Data**.")
FIG("e4_flujo", "Dos orígenes, una sola ventana y dos salidas.", 7)
i("Abre la pestaña **Ventas** y haz clic dos veces en `importe` para ordenar de mayor a menor. El importe desconocido queda al final.", "Selecciona las cinco primeras filas: arrastra sobre ellas o haz clic en la primera y **Mayús** + clic en la quinta.")
FIG("e4", "Las cinco ventas más altas, seleccionadas en la pestaña «Ventas».", 12.5)
i("Abre `Tabla completa` y `Selección` y comprueba lo que ha llegado a cada una.", "Vuelve a Data Table Pro, abre la pestaña **Clientes** y mira otra vez las dos tablas.")
caja("comprueba", "- Con «Ventas» activa: 24 filas en `Tabla completa` y 5 en `Selección`. La mayor venta es de **2514,84**.", "- Con «Clientes» activa: 400 filas en `Tabla completa` y ninguna en `Selección`, porque ahí no has seleccionado nada.")
caja("reto", "¿De qué zonas son esas cinco ventas?")
caja("idea", "Las salidas siguen siempre a la **pestaña activa**. El filtro rápido solo cambia lo que ves: __Data__ lleva todas las filas aunque el filtro esté puesto. Buscar, reemplazar y el prefijo, en cambio, actúan solo sobre las filas visibles.")

# ------------------------------------------------------------- 4
H("4. SMOTE: equilibrar las clases", 1)
FICHA("owsmote", "Crea filas nuevas de las clases con pocos casos, para que el modelo no las ignore.", "__Data__, con una clase categórica y sin valores perdidos.", "__Data__: todas las filas originales, sin cambios, y al final las sintéticas.")
H("La idea en un dibujo", 2)
P("Si solo 20 de cada 100 clientes abandonan, un modelo que diga siempre «no abandona» acierta el 80 % de las veces y no sirve para nada. SMOTE toma una fila de la clase pequeña, busca sus vecinas más parecidas **de la misma clase** y crea una fila intermedia.", sig=True)
FIG("smote_idea", "Cómo genera SMOTE una fila sintética (datos simulados para el dibujo).", 14.5)
H("La ventana de SMOTE", 2)
FIG("e5_vent", "La ventana de SMOTE con las clases ya equilibradas.", 14.5)
LEYENDA("**Datos**: filas, atributos y clase.", "**Algoritmo**: se elige solo. SMOTE si todo es numérico, SMOTENC si hay mezcla y SMOTEN si todo es categórico.", "**Estrategia**: qué clases crecen y hasta dónde.", "**Parámetros**: número de vecinos y semilla.", "**Titular**: filas antes y después, y razón entre la clase mayor y la menor.", "**Barras**: la parte rayada son las filas sintéticas.")

EJER(5, "Equilibrar los animales del zoo", "Conocer las estrategias y resolver el error más frecuente.", "`zoo`, incluida en Orange", "Inicial")
FIG("e5_flujo", "El flujo del ejercicio 5.", 9)
i = Pasos()
i("Conecta **File → SMOTE → Data Table**. En **File**, elige `zoo.tab` en la lista.", "Abre **SMOTE**. Aparece un error: hay 4 anfibios y, con 5 vecinos, hacen falta al menos 6.")
FIG("e5_error", "El mensaje dice qué clase falla y cómo resolverlo.", 10)
i("Haz lo que propone: baja **Vecinos más cercanos (k)** a **3**.", "Mira el gráfico: las siete clases llegan a 41 filas.", "Cambia la **Estrategia** y observa cómo se mueven las barras antes de seguir. En la tabla tienes lo que debe salir.")
T(["Estrategia (con k = 3)", "Filas finales", "Sintéticas", "Desbalanceo"], [["Sin SMOTE", "101", "0", "10,2:1"], ["Igualar todas a la clase mayoritaria", "287", "186", "1,0:1"], ["Solo la clase minoritaria", "138", "37", "8,2:1"], ["Todas menos la clase minoritaria", "250", "149", "10,2:1"], ["Hasta un porcentaje de la mayoritaria (80 %)", "239", "138", "1,2:1"]], [8.0, 3.0, 3.0, 3.0])
caja("comprueba", "- El algoritmo elegido es **SMOTEN**, porque los 16 atributos son categóricos.", "- En **Data Table**, las filas sintéticas están al final y su nombre aparece como `?`: un animal inventado no tiene nombre.")
caja("reto", "¿Cuántas filas salen si pides llegar al **50 %** de la mayoritaria?")

EJER(6, "¿Ayuda SMOTE a detectar abandonos?", "Comparar un modelo entrenado con y sin SMOTE, evaluando siempre con clientes reales.", "La salida del ejercicio 3", "Avanzado")
caja("atencion", "Balancea **solo los datos de entrenamiento**. Si las filas sintéticas llegan a la evaluación, el resultado será demasiado optimista. Por eso separamos primero los datos y conectamos SMOTE después.", titulo="La regla de oro")
FIG("e6_flujo", "Flujo del ejercicio 6: los mismos clientes de prueba evalúan las dos versiones.")
i = Pasos()
i("Conecta **Data Table Pro → Impute** y corrige el enlace a **Data → Data**. En **Impute**, elige **Average/Most frequent**: SMOTE no admite valores perdidos.",
  "Añade **Data Sampler**: **Fixed proportion of data** al **70 %** y marca **Stratify sample (when possible)**. Pulsa **Sample Data**.",
  "Conecta Data Sampler a **SMOTE** con **Data Sample → Data**.",
  "Añade dos **Test & Score Pro** y llámalos `Con SMOTE` y `Sin SMOTE`. Conecta SMOTE al primero (**Data → Data**) y Data Sampler al segundo (**Data Sample → Data**).",
  "Conecta también Data Sampler a **los dos** con **Remaining Data → Test Data**: es el 30 % que el modelo no ha visto.",
  "Añade **Logistic Regression** y **Random Forest** (en este, marca **Replicable training**) y conéctalos a los dos Test & Score Pro.",
  "En cada Test & Score Pro elige **Sobre datos de test**, métrica **Recall** y clase objetivo **Sí**. El **recall** es la parte de los abandonos reales que el modelo detecta.")
FIG("e6_smote", "SMOTE iguala las dos clases del entrenamiento: 56 abandonos pasan a 224.", 12)
FIG("e6_sin", "**Sin SMOTE**: solo se detecta el 16,7 % de los abandonos.", 13.5)
FIG("e6_con", "**Con SMOTE**: la regresión logística detecta el 41,7 %.", 13.5)
caja("comprueba", "- Entran 280 filas en SMOTE y salen 448. Las 120 filas de prueba son las mismas en los dos casos.", "- Recall de la regresión logística: **0,167** sin SMOTE (4 de 24 abandonos) y **0,417** con SMOTE (10 de 24).", "- A cambio, los aciertos totales (CA) bajan de **0,783** a **0,725** y AUC pasa de 0,789 a 0,765.")
caja("idea", "SMOTE no hace al modelo más listo: lo hace **más sensible** a la clase pequeña, y a cambio da más falsas alarmas. Úsalo cuando dejar escapar un caso cueste más que revisar uno de más. Con solo 24 abandonos en la prueba, toma las cifras como orientación.")
caja("reto", "Pon la estrategia **Hasta un porcentaje de la mayoritaria** al 50 %. ¿Cómo quedan el recall y los aciertos de la regresión logística?")

# ------------------------------------------------------------- 5
H("5. Test & Score Pro: comparar modelos", 1)
FICHA("owtestscorepro", "Evalúa varios modelos y responde a la pregunta importante: **¿la diferencia es real o puede deberse al azar?**", "__Data__, __Test Data__ (opcional), uno o varios __Learner__ y __Preprocessor__ (opcional).", "las de Test & Score (__Predictions__ y __Evaluation Results__) y además __Scores__, __Fold Scores__, __Pairwise Comparisons__, __Ranks__, __Best Learner__ y __Horizon Scores__.")
H("La ventana de Test & Score Pro", 2)
FIG("e7_vent", "Ventana de Test & Score Pro tras evaluar cuatro modelos.")
LEYENDA("**Muestreo**: cómo se reparten los datos entre entrenar y evaluar.", "**Comparar**: métrica, clase objetivo y nivel de significación α.", "**Opciones avanzadas**: corrección, equivalencia práctica (ROPE) y semilla.", "**Exportar informe** en HTML o PDF.", "**Conclusión** en lenguaje llano: qué modelo gana y con qué certeza.", "**Pestañas** con los gráficos y los tests.", "**Puntuaciones**: el mejor valor de cada métrica va resaltado.")
P("El widget escribe los decimales con punto (0.909); en el texto de este manual van con coma.")
H("Qué muestreo elegir", 3)
T(["Situación", "Muestreo"], [["Caso general", "**Validación cruzada**, 10 particiones (viene puesta)"], ["Tienes un conjunto de prueba aparte", "**Sobre datos de test**"], ["Muy pocas filas", "**Dejar uno fuera**"], ["Series temporales: predecir el futuro", "**Ventana deslizante**"], ["Nunca para decidir: da resultados optimistas", "**Sobre datos de entrenamiento**"]], [8.5, 8.5])

EJER(7, "Cuatro modelos frente a frente", "Elegir un modelo con criterio y saber leer cada gráfico.", "`heart_disease`, incluida en Orange", "Medio")
FIG("e7_flujo", "Flujo del ejercicio 7.", 10.5)
i = Pasos()
i("Conecta **File** (con `heart_disease.tab`) a **Test & Score Pro**.", "Añade **Logistic Regression**, **Random Forest** (marca **Replicable training**), **Naive Bayes** y **Tree**, y conéctalos también.", "Abre Test & Score Pro y lee **primero la conclusión** de la franja azul.")
P("La regresión logística tiene el mejor AUC (**0,909**), pero la franja añade el matiz decisivo: supera **con evidencia** solo al árbol; de Naive Bayes y Random Forest **no se puede distinguir**.")
i("Recorre las pestañas con esta guía:")
FIG2("e7_comp", "e7_rangos", "Pestañas **Comparación** (izquierda) y **Rangos** (derecha).", 8.2, 8.2)
FIG2("e7_matriz", "e7_bayes", "Pestañas **Matriz** (izquierda) y **Bayesiano** (derecha).", 8.2, 8.2)
T(["Pestaña", "Cómo se lee", "Qué dice aquí"], [
  ["**Comparación**", "Cada punto es una partición; el rombo, el valor global; la barra, el intervalo de confianza.", "Tres modelos se solapan; el árbol queda lejos."],
  ["**Rangos**", "1 es el mejor puesto. Los modelos unidos por una barra gruesa no se distinguen.", "La barra une a los tres primeros. Es orientativo."],
  ["**Matriz**", "Fila contra columna. Azul: gana la fila; naranja: pierde; gris: sin evidencia. El número es el valor p ajustado.", "Los tres vencen al árbol (0,001 y 0,002)."],
  ["**Bayesiano**", "Probabilidad de que el mejor modelo gane (azul), empate en la práctica (gris) o pierda (naranja).", "Frente a Naive Bayes, un 75 % de que sean equivalentes."]], [2.8, 8.4, 5.8])
i("Conecta **Confusion Matrix** a la salida **Evaluation Results** para ver en qué se equivoca cada modelo.", "Pulsa **Exportar informe…** y guárdalo como PDF: incluye datos, parámetros, gráficos y tests.")
FIG("informe", "Primera página del informe en PDF.", 12.5)
caja("comprueba", "- AUC: regresión logística **0,909**, Naive Bayes **0,907**, Random Forest **0,895** y árbol **0,712**.", "- Frente a Random Forest, la probabilidad de que la regresión logística sea mejor es del **73 %**.")
caja("atencion", "«No se puede distinguir» **no** significa «son iguales»: significa que faltan pruebas. Para afirmar que dos modelos son equivalentes, mira la parte gris de la pestaña **Bayesiano**; se considera concluyente a partir del 95 %.")
caja("reto", "Cambia la **Métrica** a **F1**. ¿Se vuelve a entrenar? ¿Cambia el ganador?")

EJER(8, "Predecir el futuro con una ventana deslizante", "Evaluar modelos de series temporales sin hacer trampas y comparar su error a uno, dos y tres meses vista.", "`pasajeros_aereos.csv`", "Avanzado")
P("Cada fila es un mes. Los atributos son los pasajeros de ese mes (`t`) y de meses anteriores (`t-1`, `t-2`, `t-9`…). Los objetivos son los de uno, dos y tres meses después: `t+1`, `t+2` y `t+3`. Mezclar las filas al azar sería tramposo: el modelo aprendería de meses posteriores a los que debe predecir.")
FIG("e8_flujo", "Flujo del ejercicio 8.", 7.2)
i = Pasos()
i("Abre `pasajeros_aereos.csv` con **File Import Pro**. Pon el rol de `mes` en **Meta**.", "Selecciona las tres últimas columnas y, en **Cambiar las seleccionadas → Rol**, elige **Clase**.",
  "Conéctalo a **Test & Score Pro** junto con **Linear Regression**, **Random Forest** (con **Replicable training**) y **Constant**, que predice siempre la media y sirve de referencia mínima.",
  "El widget avisa de que hay varios objetivos. Elige **Ventana deslizante (series temporales)**.", "En el recuadro nuevo, pon **Medir en** → **Tiempo** y **meses**, **Test** a **12 meses** y **Hueco** a **2 meses**. Deja lo demás como está.", "En **Comparar**, elige la métrica **Root mean square error** (RMSE: el error típico, en miles de pasajeros).")
FIG2("e8_opc", "e8_vent", "Izquierda: las opciones de la ventana. Derecha: en cada iteración se entrena con el pasado (azul), se dejan 2 meses de hueco y se evalúa con el año siguiente (naranja).", 5.8, 10.6)
caja("atencion", "Cada fila de entrenamiento lleva como objetivo lo que ocurrió hasta **tres meses después**. Sin hueco, las últimas usarían pasajeros de meses que ya son de prueba y que, al predecir de verdad, aún no conocerías. Para un plazo de 3 meses bastan **2 de hueco**: siempre uno menos que el plazo más largo.", titulo="¿Por qué un hueco de 2 meses?")
i("Abre la pestaña **Horizontes** y compara los modelos a cada plazo.", "En **Comparar → Objetivo**, cambia de `t+1` a `t+3` y relee la conclusión.")
FIG("e8_horiz", "Error de cada modelo a uno, dos y tres meses vista (menos es mejor).", 10)
T(["RMSE (miles de pasajeros)", "t+1", "t+2", "t+3"], [["Linear Regression", "**19,8**", "**21,0**", "**20,2**"], ["Random Forest", "47,7", "52,8", "47,8"], ["Constant", "162,9", "166,3", "166,4"]], [7.4, 3.2, 3.2, 3.2])
caja("comprueba", "- **5 iteraciones** y **45 entrenamientos** (5 iteraciones × 3 modelos × 3 objetivos).", "- La regresión lineal gana en los tres horizontes y supera **con evidencia** a los otros dos según el test de **Diebold-Mariano**, el adecuado para pronósticos.")
P("¿Por qué pierde Random Forest? La serie crece año tras año, y un bosque de árboles no puede predecir valores mayores que los que ha visto al entrenar. La regresión lineal sí prolonga la tendencia.")
T(["Opción", "Cuándo cambiarla"], [["**Avance**: creciente o deslizante", "**Creciente** aprovecha toda la historia. **Deslizante** olvida lo antiguo: útil si la serie cambia con el tiempo."], ["**Hueco**", "Al predecir a varios plazos: uno menos que el más largo. También si los datos más recientes te llegan con retraso."], ["**Paso**", "Por defecto, igual al test. Menor da más iteraciones, con tests solapados."], ["**Inicio** y **Fin**", "Para estudiar solo un periodo."]], [5.6, 11.4])
caja("reto", "Cambia **Avance** a deslizante. ¿Mejora o empeora la regresión lineal a un mes vista?")

# ------------------------------------------------------------- 6
H("6. Nomogram Pro: explicar el modelo", 1)
FICHA("ownomogrampro", "Dibuja un modelo como un juego de **escalas de puntos**: cada valor suma puntos y el total se convierte en la predicción.", "__Model__, __Data__ (opcional, de referencia) e __Instance__ (opcional, el caso que quieres ver).", "__Features__, __Instance__ (con la predicción) y __Contributions__.")
H("Cómo se lee", 2)
FIG("e9_vent", "Nomograma de una regresión logística que predice enfermedad cardíaca.")
LEYENDA("**Modelo**: dice si el nomograma es **exacto** o **aproximado**, y cuánto te puedes fiar.", "**Clase objetivo**: la que se explica.", "**Escala**: puntos o unidades del modelo.", "**Atributos**: orden y cuántos se muestran.", "**Vista** y **Valores típicos**, para volver al punto de partida.", "**Puntos**: la regla de 0 a 100.", "**Atributos**: una escala larga pesa mucho. En gris, dónde están los datos.", "**Puntos totales**: la suma.", "**Predicción**: el rombo negro es siempre la del modelo real; el círculo azul, la suma de puntos.")
B("**Arrastra** un punto para cambiar un valor, o haz **doble clic en el nombre** del atributo para escribirlo.", "**Azul**: ese valor sube la predicción respecto a la media. **Rojo**: la baja. La columna **Contribución** dice cuánto.")
T(["Modelo", "Nomograma"], [["Regresión logística, regresión lineal, Naive Bayes, SGD, PLS y SVM lineal con dos clases", "**Exacto**: la suma de puntos reproduce el modelo. El widget lo comprueba con los datos."], ["Árboles, Random Forest, Gradient Boosting, AdaBoost, kNN, redes neuronales y otros", "**Aproximado**: indica su fidelidad (R²). Alta desde 0,95; media desde 0,80; por debajo, baja."]], [8.5, 8.5])

EJER(9, "¿Qué hace subir el riesgo cardíaco?", "Leer un nomograma exacto y usarlo para preguntar «¿y si…?».", "`heart_disease`, incluida en Orange", "Inicial")
FIG("e9_flujo", "Flujo del ejercicio 9.", 11)
i = Pasos()
i("Conecta **File** (`heart_disease.tab`) a **Logistic Regression**, y esta a **Nomogram Pro** (**Model → Model**). Conecta también File a Nomogram Pro (**Data → Data**).", "Conecta Nomogram Pro a un **Data Table** y cambia el enlace a **Contributions → Data**.", "Abre Nomogram Pro. Comprueba que la clase objetivo es **1** (hay estrechamiento de las arterias) y pulsa **Valores típicos**. Muestra los **6** más importantes.",
  "Lleva `major vessels colored` (vasos principales coloreados en la fluoroscopia) de 0 a **2**.", "Lleva `max HR` (pulso máximo) de 153 a **110**.")
FIG("e9_mov", "Después de los dos cambios, los puntos totales y la probabilidad se han desplazado a la derecha.", 13.5)
T(["Paciente", "Probabilidad de la clase 1"], [["Valores típicos", "21,8 %"], ["… con 2 vasos coloreados", "73,2 %"], ["… y además un pulso máximo de 110", "**85,3 %**"]], [9.5, 7.5])
caja("comprueba", "- El recuadro **Modelo** dice **Nomograma exacto**, y el círculo y el rombo coinciden.", "- En la tabla de contribuciones, la contribución más alta es la de `major vessels colored`.")
caja("atencion", "El nomograma explica **el modelo**, no la realidad. Que un valor suba la predicción no demuestra que sea la **causa** de la enfermedad, y este ejercicio no sirve para diagnosticar a nadie.")
caja("reto", "Sin tocar lo anterior, cambia `chest pain` de `asymptomatic` a `non-anginal`. ¿Cuánto queda?")

EJER(10, "El precio de la vivienda y los límites de un nomograma", "Usar un nomograma aproximado y reconocer cuándo no fiarse de la suma de puntos.", "`housing`, incluida en Orange", "Medio")
FIG("e10_flujo", "Flujo del ejercicio 10.", 9)
i = Pasos()
i("Conecta **File** (`housing.tab`) a **Random Forest** (con **Replicable training**) y a **Data Table**. Lleva el modelo a **Nomogram Pro** y conecta también File con **Data → Data**.", "Conecta Data Table a Nomogram Pro con **Selected Data → Instance** y selecciona la **fila 1**.", "Abre Nomogram Pro y muestra los **5** atributos más importantes. Lee el recuadro **Modelo**: es **aproximado**, con **R² = 0,932**, fidelidad media.")
FIG("e10_a", "La zona de la fila 1: el modelo real (rombo) y la suma de puntos (círculo) casi coinciden.", 15.5)
P("La predicción (`MEDV`) es el valor mediano de las viviendas de cada zona de Boston, en miles de dólares de los años setenta: **25,0** según el modelo, frente a 24,0 en los datos. Los atributos que más pesan son `LSTAT` (porcentaje de población con pocos recursos) y `RM` (número medio de habitaciones). `CRIM` y `NOX` se dibujan como **curvas** porque su efecto sube y baja: en ellas el punto se arrastra **en vertical**.")
i("Haz doble clic en `RM` y escribe **7**. La predicción del modelo sube a **32,8**.", "Selecciona ahora la **fila 8** en Data Table y lee el aviso amarillo: «En esta instancia la suma aditiva (16,62) se aleja de la predicción del modelo real (23,52)».")
FIG("e10_c", "La zona de la fila 8: el círculo y el rombo se separan.", 11.5)
caja("comprueba", "- Fila 8: la suma de puntos da **16,6** y el modelo real, **23,5**. El valor verdadero es 27,1.", "- La banda azul es la dispersión entre los 10 árboles del bosque: de 16,2 a 27,1.")
caja("idea", "Un nomograma aproximado resume el comportamiento **general**. Si el rombo y el círculo se separan, el modelo está combinando atributos de una forma que las escalas no pueden mostrar. Quédate siempre con el **rombo**.")
caja("reto", "Vuelve a la fila 1 y pon `RM` en **8**. ¿Qué predice el modelo? ¿Puedes fiarte de la suma de puntos?")

# ------------------------------------------------------------- 7
H("7. Gualbe Datasets: datos para practicar", 1)
FICHA("owgualbedatasets", "Explora los casi mil datasets del repositorio **gualbe/datasets** de GitHub, los enseña por dentro y los carga: tablas, conjuntos de imágenes y archivos ZIP.", "ninguna.", "__Data__, el dataset cargado.")
P("Es el único widget del add-on que necesita **conexión a Internet**, y solo la primera vez que cargas cada dataset: después queda guardado en tu ordenador.")
H("La ventana de Gualbe Datasets", 2)
FIG("gd_vista", "Gualbe Datasets con un dataset en vista previa.")
LEYENDA("**Repositorio**: cuántos datasets hay y de cuándo es la lista. **Actualizar** la pide de nuevo y **Descargas** gestiona lo que ya tienes guardado.", "**Explorar por**: carpetas del repositorio o categorías (contenido, tarea, características, formato y tamaño).", "**Solo con tutorial**: deja a la vista únicamente los datasets explicados en el libro. Hay 195.", "**Buscar**, dentro de la carpeta o categoría elegida.", "**Tarjetas**: azul, una tabla; rosa, un conjunto de imágenes. Una flecha verde marca lo ya descargado; un libro, que tiene tutorial.", "**Dataset elegido**: su ruta en GitHub, el formato y sus cifras.", "**Cargar**: lo envía por la salida.", "**Pestañas**: imágenes, vista previa, columnas, información y opciones de lectura. Solo aparecen las que hacen falta. Arrastra la línea de encima para repartir el espacio.", "**Tutorial**: la página del libro sobre ese dataset. Se oculta con ✕ y vuelve con el botón **Tutorial**.")
caja("consejo", "**Un clic enseña; doble clic carga.** Mirar un dataset no cambia la salida, así que puedes curiosear sin estropear el flujo.", titulo="La regla que hay que recordar")
H("El tutorial del dataset", 3)
P("El panel de la derecha enseña la página del **libro de datasets** (`gualbe.github.io/libro-datasets-orange`) sobre lo que estás viendo: qué contiene, qué se puede predecir, qué significa cada columna y un flujo de Orange para trabajarlo. No es solo para leer: lo que aparece como botón o enlace **actúa sobre el widget y sobre el lienzo**.")
FIG2("gd_tut_columnas", "gd_tut_flujo", "Izquierda: el diccionario, con el rol de cada columna. Derecha: el flujo recomendado y sus pasos.", 8.0, 8.0)
T(["En la página", "Qué hace"], [
  ["**Ver** y **Cargar**", "Abren o cargan ese archivo, sin buscarlo entre las tarjetas."],
  ["Nombre de una columna", "La localiza en la vista previa."],
  ["**Atributo ▾**, **Clase ▾**…", "Cambian el rol de la columna sin salir del diccionario."],
  ["Nombre de un widget", "Lo añade al lienzo, ya conectado a estos datos."],
  ["**Montar este flujo en el lienzo**", "Añade todos los widgets del dibujo, conectados, y una nota con los pasos."],
  ["Casilla de un paso", "Lo marca como hecho. Se guarda con el workflow."]], [6.0, 11.0])
caja("consejo", "Montar un flujo se quita con un solo **Deshacer** en el lienzo. Los widgets llegan con sus opciones de fábrica: los pasos de la nota dicen qué cambiar en cada uno.", titulo="Prueba sin miedo")

EJER(11, "Encontrar un dataset y ponerlo a trabajar", "Buscar por tarea, leer la ficha antes de cargar y comprobar qué variables distinguen las clases.", "`wine`, del repositorio de GitHub", "Inicial")
FIG("gd_flujo", "Flujo del ejercicio 11.", 7)
i = Pasos()
i("Conecta **Gualbe Datasets** a **Rank** y a **Scatter Plot**.", "Abre Gualbe Datasets, pulsa **Categorías** y elige **Tarea → Clasificación multiclase**. Hay 73 datasets.", "Escribe `wine` en el buscador: quedan tres. Haz **un clic** en **Wine (cultivares italianos)**.",
  "Abre la pestaña **Columnas**. No has tenido que decir cuál es la clase: `Wine` ya lo es, porque lo indica la ficha del dataset. Lee la columna **Significado**.")
FIG("gd_columnas", "La pestaña **Columnas**, con el tipo, el rol y el significado de cada variable.", 15)
i("Pulsa **Cargar**. El botón pasa a decir **✓ Cargado**.", "Abre **Rank**: ordena las variables según cuánto ayudan a distinguir las tres variedades de uva.", "En **Scatter Plot**, elige las dos primeras: `Flavanoids` en el eje X y `Proline` en el eje Y.")
FIG2("gd_rank", "gd_puntos", "Izquierda: las variables, de más a menos informativas. Derecha: las dos mejores separan bastante bien las tres variedades.", 7.0, 9.4)
caja("comprueba", "- **178 filas** y **14 columnas**: 13 numéricas y una categórica, sin valores perdidos.", "- En Rank, `Flavanoids` va primero (0,429 en **Gain ratio**) y `Proline`, segundo (0,391).")
caja("reto", "Haz un solo clic en **wine_quality_red**, sin cargarlo. ¿Cuántas filas tiene y qué hay que predecir? ¿Qué enseña Scatter Plot en ese momento?")
H("Un paso más: el flujo del tutorial", 3)
i = Pasos()
i("Vuelve a hacer clic en **Wine (cultivares italianos)**. En el tutorial, pulsa **Flujo** en el índice de arriba.", "Pulsa **Montar este flujo en el lienzo**. Aparecen cinco widgets conectados a tus datos y una nota con los pasos.", "Sigue la nota. Si no te convence, pulsa **Deshacer** una vez y todo queda como estaba.")
FIG("gd_montado", "El flujo del tutorial de Wine, montado en el lienzo con un clic.", 7.5)

EJER(12, "Un conjunto de imágenes", "Mirar un ZIP de imágenes sin descargarlo, probar con unas pocas y entender la tabla que sale.", "`traffic_signs_imagenes`, del repositorio de GitHub", "Medio")
i = Pasos()
i("Conecta **Gualbe Datasets** a **Data Table**.", "En **Carpetas**, abre `ciencia_de_datos → 11_imagenes` y haz clic en la tarjeta rosa **Señales de tráfico**. En la pestaña **Imágenes** aparece una muestra de cada categoría.", "Haz clic en una categoría de la lista para ver solo las suyas.")
FIG("gd_i_vista", "Un conjunto de imágenes, visto sin descargarlo.", 15)
i("Pon **Imágenes por categoría** en **5** y pulsa **Cargar**. Es la forma de probar deprisa con un conjunto grande.", "Mira **Data Table**: cada fila es una imagen. `category` es la clase; `image` dice dónde está el archivo, y `width` y `height`, sus medidas.", "Vuelve a poner **Todas** y pulsa **Cargar** otra vez.")
caja("comprueba", "- Con 5 por categoría salen **15 filas**. Con todas, **70**: 19 `regulatory`, 28 `warning` y 23 `yield`.", "- Son 6 columnas: la clase, el nombre, la ruta, el tamaño, el ancho y el alto.")
caja("consejo", "Para seguir, instala el add-on **Image Analytics**: **Image Viewer** muestra las imágenes e **Image Embedding** las convierte en números con los que ya se puede entrenar un modelo y evaluarlo en Test & Score Pro.", titulo="Y después, ¿qué?")
caja("reto", "En **Etiquetas**, elige **La tabla traffic_signs.csv**. ¿Qué columna nueva aparece y qué contiene?")
caja("idea", "Antes de cargar un dataset, mira cuántas filas tiene, qué hay que predecir y qué significa cada columna. Todo eso está a un clic y evita muchos errores después.")

# ------------------------------------------------------------- 8
H("8. Caso práctico: retener clientes", 1)
P("Reunimos todo en un proyecto completo. La compañía telefónica quiere saber **qué clientes corren riesgo de marcharse** y qué puede hacer. Datos: `clientes_telecom.csv`, los mismos (y ficticios) de los ejercicios 1 y 3.")
FIG("e11_flujo", "Flujo completo: importar, limpiar, completar, comparar y explicar.", 15.5)
H("Paso 1. Importar y limpiar", 2)
P("Reutiliza el flujo del ejercicio 3 hasta **Data Table Pro**: 400 clientes, cinco ciudades y la clase `abandono`. No hace falta renombrar `cuota`; en las figuras de este capítulo conserva su nombre original.")
H("Paso 2. Completar los datos que faltan", 2)
P("Conecta **Impute** (con el enlace **Data → Data**) y elige **Average/Most frequent**. Los 19 consumos desconocidos toman el valor medio.")
H("Paso 3. Comparar modelos", 2)
i = Pasos()
i("Conecta Impute a **Test & Score Pro** y añade **Logistic Regression**, **Random Forest** (con **Replicable training**) y **Naive Bayes**.", "Deja la validación cruzada de 10 particiones y la métrica **AUC**, que mide lo bien que el modelo ordena a los clientes por riesgo.")
FIG("e11_ts", "Resultado de la comparación.", 14)
P("La regresión logística obtiene el mejor AUC (**0,805**), por delante de Naive Bayes (0,781) y Random Forest (0,710). El test principal no la distingue de ninguno de los dos, así que el AUC no obliga a elegirla. La elegimos por otra razón: su nomograma será **exacto** y podremos explicar cada predicción.")
caja("atencion", "Fíjate en los aciertos (CA): 0,825. Parece mucho, pero como el 80 % de los clientes no abandona, decir siempre «No» ya acertaría 0,800. Con clases desiguales, no te quedes solo con los aciertos.")
H("Paso 4. Explicar el modelo", 2)
i = Pasos()
i("Conecta Impute a **Logistic Regression** (**Data → Data**), y esta y también Impute a **Nomogram Pro**.", "Abre el nomograma y comprueba que la clase objetivo es **Sí**.", "Pulsa **Valores típicos** y después simula un cliente de riesgo: contrato **Mensual**, **3** meses de antigüedad y **4** llamadas a soporte.")
FIG("e11_riesgo", "Un cliente de riesgo: poca antigüedad, contrato mensual y muchas llamadas a soporte.", 14)
H("Paso 5. Preguntar «¿y si…?»", 2)
T(["Cliente", "Riesgo de abandono"], [["Valores típicos (24 meses, contrato mensual, 1 llamada)", "20,5 %"], ["De riesgo (3 meses, contrato mensual, 4 llamadas)", "**75,9 %**"], ["El mismo, con solo 1 llamada", "40,8 %"], ["El mismo, con contrato de dos años y 4 llamadas", "28,4 %"], ["El mismo, con contrato de dos años y 1 llamada", "**8,0 %**"]], [11.5, 5.5])
H("Paso 6. Contar las conclusiones", 2)
B("**Quién**: clientes recientes, con contrato mensual y varias llamadas a soporte.", "**Qué probar**: ofrecer contratos más largos y resolver antes las incidencias.", "**Con qué cautela**: el modelo muestra asociaciones, no causas. Antes de invertir, conviene probar la medida con un grupo pequeño.")
caja("consejo", "Exporta el informe de Test & Score Pro y guarda el nomograma como imagen con el icono de guardar de su barra inferior: con esos dos documentos tienes la evidencia y la explicación.")
caja("reto", "Repite la evaluación con SMOTE como en el ejercicio 6 y decide: si una llamada de retención es barata y perder un cliente es caro, ¿qué versión usarías?")

# ------------------------------------------------------------- 9
H("9. Consulta rápida", 1)
H("Problemas habituales", 2)
T(["Problema", "Causa probable", "Solución"], [
  ["No aparece la categoría Toolbox Gualbe", "Orange no se ha reiniciado", "Cierra Orange del todo y ábrelo de nuevo"],
  ["Tras Data Table Pro no llega nada", "El enlace es __Selected Data__ y no hay selección", "Doble clic en la línea y **Data → Data**"],
  ["SMOTE: valores perdidos", "Hay celdas vacías en los atributos", "Añade **Impute** antes"],
  ["SMOTE: la clase tiene menos de k + 1 filas", "Hay muy pocos casos de esa clase", "Baja **k** al valor que indica el mensaje"],
  ["Test & Score Pro: varias variables objetivo", "Solo la ventana deslizante admite varias", "Elige ese muestreo o deja una con **Select Columns**"],
  ["Test & Score Pro no arranca y muestra **Evaluar**", "Hay más de 2.000 entrenamientos previstos", "Reduce iteraciones o pulsa **Evaluar**"],
  ["Nomogram Pro: fidelidad baja", "El modelo combina atributos", "Úsalo solo como orientación y fíjate en el rombo"],
  ["Los cambios de Data Table Pro no se recuperan", "La tabla de entrada ha cambiado", "Es una protección: repítelos sobre los datos nuevos"],
  ["Gualbe Datasets: no carga un dataset", "No hay conexión y no estaba descargado", "Conéctate la primera vez; después ya no hace falta"],
  ["Gualbe Datasets: no aparece el tutorial", "El dataset no está en el libro, o es la primera vez que lo abres y no hay conexión", "Pulsa **Solo con tutorial** para ver los que lo tienen. Si es la conexión, **Reintentar**"],
  ["Gualbe Datasets: el botón dice **Cargar** y no sale nada", "Un clic solo enseña el dataset", "Pulsa **Cargar** o haz doble clic en la tarjeta"]], [5.6, 5.5, 5.9], 9)
H("Glosario", 2)
T(["Término", "Significado"], [
  ["Accuracy (CA)", "Proporción de aciertos."], ["AUC", "Capacidad de ordenar los casos de menos a más probable. 0,5 es azar; 1, perfecto."], ["F1", "Equilibrio entre precisión y recall."],
  ["Learner y Model", "El __learner__ es el algoritmo sin entrenar; el __model__, el ya entrenado."], ["Log-odds", "Logaritmo del cociente entre la probabilidad de que algo ocurra y la de que no. Es la escala en la que suma la regresión logística."],
  ["Precisión", "De los casos señalados por el modelo, cuántos lo eran de verdad."], ["Recall", "De los casos reales, cuántos ha detectado el modelo."], ["RMSE", "Error típico de una predicción numérica, en sus mismas unidades. Menos es mejor."],
  ["ROPE", "Diferencia tan pequeña que, en la práctica, da igual."], ["Validación cruzada", "Repartir los datos en partes y evaluar cada una con un modelo entrenado con las demás."], ["Valor p", "Lo sorprendente que sería una diferencia así si en realidad no hubiera ninguna. Por debajo de α, se considera evidencia."]], [4.2, 12.8])

# ------------------------------------------------------------- 10
H("10. Soluciones de los retos", 1)
T(["Ejercicio", "Solución"], [
  ["1", "Hay **12** valores distintos: las cinco ciudades y siete variantes mal escritas (sevilla, SEVILLA, Sevlla, Malaga, Cadiz, Cordoba y granada). Para el ordenador, cada una es otra ciudad."],
  ["2", "A la tienda **302** (zona Sur) en el trimestre **T2**, la fila 20."],
  ["3", "No cambia ninguna celda y lo explica: es una columna **numérica**, y «29,90 €» dejaría de ser un número. Si de verdad lo quieres, conviértela antes a texto."],
  ["4", "Cuatro son de la zona **Centro** y una, de la zona **Norte** (tienda 102, T4)."],
  ["5", "**167** filas, 66 de ellas sintéticas, con un desbalanceo de 2,0:1. Todas las clases quedan en 21 filas salvo los mamíferos, que siguen con 41."],
  ["6", "Recall **0,333** y CA **0,775**: un punto intermedio entre no usar SMOTE (0,167 y 0,783) e igualar las clases (0,417 y 0,725)."],
  ["7", "No se vuelve a entrenar: solo se recalculan los tests. Sigue ganando la regresión logística, con F1 = **0,844**, y sigue superando con evidencia solo al árbol."],
  ["8", "Empeora ligeramente: el RMSE pasa de 19,8 a **20,5**. En esta serie conviene aprovechar toda la historia. El ganador no cambia."],
  ["9", "La probabilidad baja del 85,3 % al **52,1 %**."],
  ["10", "Predice **43,0**. La suma de puntos da 37,3 y aparece el aviso: hay que quedarse con la predicción del modelo real."],
  ["11", "**1.599** filas y 12 columnas; hay que predecir `quality`, la calidad del vino. Scatter Plot sigue enseñando los 178 vinos de antes, porque mirar un dataset no cambia la salida."],
  ["12", "Aparece `sign`, el nombre de la señal en inglés, como meta. Las categorías siguen siendo la clase."],
  ["Caso final", "No hay una única respuesta. Si llamar es barato y perder un cliente es caro, compensa la versión **con SMOTE**: en el ejercicio 6 detecta más del doble de abandonos, a cambio de más llamadas innecesarias."]], [2.6, 14.4])
H("Para saber más", 2)
B("Ayuda completa de cada widget: **F1** o el icono **?** de su ventana.", "Este manual, desde Orange: **Help → Add-on User Manuals → Toolbox Gualbe**.", "Código, novedades y avisos de errores: https://github.com/gualbe/orange_gualbe_toolbox", "Página del paquete: https://pypi.org/project/orange-gualbe-toolbox/", "Para citar el add-on: https://doi.org/10.5281/zenodo.24144757")
P("Toolbox Gualbe es software libre, con licencia GPL 3.0 o posterior.")
