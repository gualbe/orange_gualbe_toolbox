# Fuentes del manual

Programas y capturas con los que se hacen `../Manual_Toolbox_Gualbe.pdf` y la versión web, `docs/` en la
raíz del repositorio (no es `doc/`, la ayuda de Orange). Hacen falta un Mac con
LibreOffice y un Python con los paquetes de `requisitos.txt` (python-docx, Pillow, PyMuPDF y docutils).
Para repetir capturas, además, Orange.app. Desde esta carpeta, la primera vez:

```bash
python3 -m venv ~/venv-manual && ~/venv-manual/bin/pip install -r requisitos.txt
export MANUAL_PYTHON=~/venv-manual/bin/python
```

## Cambiar el texto

1. Edite `capitulos.py`: de él salen el Word, el PDF y la web. La portada y el índice del Word están
   en `manual.py`, y lo que solo tiene la web (portada y tarjetas), en `manual_web.py`.
2. Ejecute `./montar.sh` y revise, en la carpeta temporal que indica al terminar, `manual/`, las
   miniaturas `pag/hoja*.png` y la web, `docs/index.html`.
3. Si está bien, `./montar.sh --guardar` sustituye el PDF, `docs/` y el Word. El Word
   se queda en este equipo: git no lo sube y la web no lo ofrece. Después, `git add -A docs`.

Si solo cambia la ayuda (`doc/widgets/*.rst`) o un workflow de ejemplo, que la web también incluye,
basta con `./montar.sh --web --guardar`: el Word y el PDF no se tocan.

Los cambios hechos a mano en el Word o en `docs/` se pierden al guardar. `montar.sh` comprueba que la
web tiene todo el texto y las figuras del Word, los enlaces, el buscador y las descargas, y no guarda
nada si algo falla. También comprueba (`direcciones.py`) que siguen valiendo las direcciones de la web
publicada: si cambia el número de un capítulo o el texto de un título, apunte la antigua en `RUTAS` o
`ANCLAS`, en `manual_web.py`. Aun así, mire las páginas cambiadas, también con la ventana estrecha.

## Repetir capturas

`./capturas.sh ejercicio_5.py` ejecuta el ejercicio en Orange con el add-on de este repositorio, sin
tocar los ajustes de Orange del usuario. Las cifras salen en la pantalla y las capturas quedan en una
carpeta temporal; con `--guardar` (`./capturas.sh --guardar ejercicio_5.py`) sustituyen a las de
`cap/`. Después hay que montar el manual.

| Programa | Capturas |
|---|---|
| `ejercicio_1_2.py` | `e1_*` y `e2_*` |
| `ejercicio_3.py` a `ejercicio_10.py` | `e3_*` a `e10_*`; el 7 también hace `informe0` |
| `ejercicio_11_12.py` | `gd_*`; necesita conexión a Internet |
| `caso_final.py` | `e11_*` |
| `iconos_dialogo.py` | `icono_*` y `dialogo_enlaces` |
| `smote_idea.py` | `smote_idea` |

Las cifras de los ejercicios salen siempre iguales con la misma versión de Orange. Lo que cambia es
el tiempo de cálculo: la frase «tarda N veces menos» de Test & Score Pro (`e6_con`, `e7_*` y
`e11_ts`) puede aparecer o no y mover la tabla. Si guarda esas capturas, revise los recortes en
`imagenes.py`.

## El resto

- `arnes.py`, `comun.py`, `prep.py`, `ts.py` y `nm.py`: montan los flujos por código, manejan los
  widgets y hacen las capturas.
- `imagenes.py`: recorta y numera las capturas de `cap/`. `wdoc.py`: piezas del Word.
  `manual_web.py`: las mismas piezas para la web, más la ayuda completa y los ejemplos.
  `paginas.py`: números de página del índice y miniaturas. Los llama `montar.sh`.
- `crear_datos.py <carpeta>`: genera los ficheros de `../datos/`; da siempre los mismos datos. Se
  ejecuta con el Python de Orange y necesita el add-on Timeseries.
- `web/`: el generador de la web, común a todos los add-ons `orange_gualbe_*`. No se cambia aquí:
  se copia entero de `orange_gualbe_fs` (vea `web/LEEME.md`).

Las capturas `cap/ejemplo1.png` a `ejemplo5.png` son las de los cinco ejemplos de Help → Example
Workflows, dibujadas con `assets/generar_ejemplos.py --imagenes <carpeta>`. El Word solo usa la 2.

Al publicar una versión nueva del add-on, cambie también el número de versión en `manual.py` y,
si ha repetido los ejercicios con ella, en el recuadro «Sobre los resultados» de `capitulos.py`. La
web toma el suyo de `pyproject.toml`.
