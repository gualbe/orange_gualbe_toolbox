# Manual web: generador común

Escribe el manual de usuario como un sitio HTML estático a partir de las mismas fuentes que
el Word y el PDF. Es común a los add-ons `orange_gualbe_*`: **toda esta carpeta se copia
igual** y no nombra ninguno. Lo propio de cada uno va en su adaptador,
`manual/fuentes/manual_web.py`.

| Fichero | Qué hace |
|---|---|
| `sitio.py` | Clase `Sitio`: recibe el manual en orden y escribe la carpeta |
| `rst.py` | `ayuda(sitio, ruta.rst)`: lleva a la página una de la ayuda de `doc/widgets/` |
| `comprobar.py` | El test. Solo usa la biblioteca estándar |
| `estatico/` | Estilos, scripts y fuentes tipográficas (OFL, con sus licencias) |

Necesita Pillow y docutils, además de lo que ya use el manual. El resultado va a `docs/`, en la
raíz del repo. Se publican la web y el PDF. El Word se queda en el equipo donde se genera
(`*.docx`, en `.gitignore`): no lo pongas en `descargas`. `Sitio` solo sustituye una carpeta que haya escrito él, y si algo falla deja la
anterior entera.

## Lo que ofrece `Sitio(salida, config)`

La configuración está descrita en la propia clase. Después, en el orden del manual:

| Llamada | Resultado |
|---|---|
| `capitulo("3. Título", resumen)` | Página nueva, con entrada en la barra lateral |
| `pagina("Ejercicio 2. Título", resumen, icono)` | Página propia dentro del capítulo: un widget, un ejercicio… |
| `h(2, texto)` | Apartado, de 2 a 4. Los de nivel 2 salen en la barra lateral |
| `p(texto, nota=False)` | Párrafo; con `nota`, pequeño y gris |
| `puntos([...])` | Lista. Un elemento puede ser `(texto, [subelementos])` |
| `pasos([...], desde=1)` | Pasos numerados. Devuelve el número con el que sigue la lista siguiente |
| `tabla(cabecera, filas, primera=True)` | Con `primera`, la primera columna da nombre a la fila. `cabecera` puede ser `None` |
| `ficha([(nombre, valor)])` | Resumen de un ejercicio o de un widget |
| `caja(tono, rótulo, *párrafos)` | Recuadro: verde, rojo, azul, violeta, acento o gris |
| `figura(ruta, pie, alt, ancho, borde, numerada)` | Se amplía al pulsarla. PNG → WebP; SVG, tal cual. Con una lista de `(ruta, ancho, alt)` como `ruta`, varias lado a lado con un solo pie y un solo número |
| `codigo(texto)`, `iconos([(icono, nombre, texto)])` | |
| `descarga(ruta, rótulo, con=[])` | Botón. Un `.ows` con datos de su carpeta sale en un zip con ellos, y se avisa de que hay que descomprimirlo. Si los datos son una subcarpeta (`{'ajuste': 'fotos'}` o `fotos/a.jpg`), va entera y en su sitio. `con`: más ficheros o carpetas para el zip |
| `with bloque("lado"):` | Dos columnas: un `bloque("texto")` y una figura. `"dos"`: figuras en pareja, cada una con su pie |
| `html(trozo)` | Lo que no cubra lo anterior |
| `escribe()` | Lo escribe todo, con el índice del buscador |

En los textos valen `**negrita**`, `*cursiva*`, `` `código` ``, `[texto](destino)` y las URL.
«capítulo 3», «apartado 4.1» y «ejercicio 2» se enlazan solos si ese título existe. Un destino
puede ser también el título de una página, con `_` en lugar de espacios.

## Cómo hacer el adaptador

1. Si el contenido y el Word van mezclados, sepáralos: una función con el contenido, que reciba
   el objeto con el que escribe. La portada y el índice del Word se quedan aparte.
2. Escribe una clase (o un módulo) con **los mismos nombres y argumentos** que tu maquetador de
   Word, y que llame a `Sitio`. Ignora lo que solo tiene sentido en papel: cuerpos, anchos de
   columna, saltos de página.
3. Decide qué títulos abren página propia: los widgets y los ejercicios.
4. Al acabar la página de cada widget, añade su ayuda con `ayuda()`. De la ayuda bilingüe
   (bloques `lang-es` y `lang-en`) toma solo el español, y se salta las imágenes que ya estén en
   la página. Opciones: `rubricas={"clase": nivel}`; `negritas=True`, si los apartados de tu
   ayuda son párrafos en negrita. Los `:ref:` se leen y se enlazan solos si el título es el mismo
   en la ayuda y en el manual (sin contar el número). Para los demás, `referencias={"etiqueta":
   "Título en el manual"}` o `{"etiqueta": ("Título en el manual", "texto")}`. Al terminar,
   `escribe()` enumera los que se han quedado sin enlace. Las citas de Sphinx (`[ABC]_` y
   `.. [ABC] Pérez, A. (1965). …`, en la misma página) se leen «(Pérez, 1965)», y las referencias
   salen como lista; si una no empieza por autores y año, se queda con su etiqueta. Una fórmula
   sangrada sale como código. De un título de apartado «Inglés / Español», queda el español.
5. Añade los workflows de ejemplo, con su captura y `descarga()`, que ya incluye sus datos.
6. Pon la llamada al final del guion de `manual/fuentes/` que monta el manual, seguida de
   `comprobar.py`.

No copies textos del manual al adaptador. Ahí solo van la portada y los resúmenes de las
tarjetas (sin resumen, la tarjeta usa el primer párrafo de la página).

## El test

```bash
python3 manual/fuentes/web/comprobar.py [docs] [manual.docx]
```

Compara el sitio con el Word, párrafo a párrafo y celda a celda. Para eso los títulos del Word
deben llevar los estilos de título. Si no hay Word, como en un clon nuevo, avisa y revisa lo
demás. Falla si hay un Word en la web o un enlace a uno. También revisa enlaces, anclas, imágenes, textos
alternativos, recursos externos, rutas personales, marcas o citas sin convertir y descargas (los
datos de cada workflow, en su sitio), y prueba el buscador de verdad (solo en macOS).
