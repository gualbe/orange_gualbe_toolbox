# Fuentes del manual

Programas y capturas con los que se hacen `../Manual_Toolbox_Gualbe.docx` y `.pdf`. Hacen falta un
Mac con LibreOffice y un Python con los paquetes de `requisitos.txt` (python-docx, Pillow y PyMuPDF).
Para repetir capturas, además, Orange.app. Desde esta carpeta, la primera vez:

```bash
python3 -m venv ~/venv-manual && ~/venv-manual/bin/pip install -r requisitos.txt
export MANUAL_PYTHON=~/venv-manual/bin/python
```

## Cambiar el texto

1. Edite `manual.py`.
2. Ejecute `./montar.sh` y revise `manual.pdf` y las miniaturas `pag/hoja*.png` en la carpeta
   temporal que indica al terminar.
3. Si está bien, `./montar.sh --guardar` sustituye el Word y el PDF del manual.

Los cambios hechos a mano en el Word se pierden al guardar: páselos antes a `manual.py`.

## Repetir capturas

`./capturas.sh ejercicio_5.py` ejecuta el ejercicio en Orange con el add-on de este repositorio, sin
tocar los ajustes de Orange del usuario. Las cifras salen en la pantalla y las capturas quedan en una
carpeta temporal; con `--guardar` (`./capturas.sh --guardar ejercicio_5.py`) sustituyen a las de
`cap/`. Después hay que montar el manual.

| Programa | Capturas |
|---|---|
| `ejercicio_1_2.py` | `e1_*` y `e2_*` |
| `ejercicio_3.py` a `ejercicio_10.py` | `e3_*` a `e10_*`; el 7 también hace `informe0` |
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
  `paginas.py`: números de página del índice y miniaturas. Los llama `montar.sh`.
- `crear_datos.py <carpeta>`: genera los ficheros de `../datos/`; da siempre los mismos datos. Se
  ejecuta con el Python de Orange y necesita el add-on Timeseries.

La captura `cap/ejemplo2.png` es la del segundo ejemplo de Help → Example Workflows, dibujada con
`assets/generar_ejemplos.py --imagenes <carpeta>`.

Al publicar una versión nueva del add-on, cambie también el número de versión en `manual.py`.
