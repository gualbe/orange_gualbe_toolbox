# Desarrollo de orange_gualbe_toolbox

## Entorno

```bash
git clone https://github.com/gualbe/orange_gualbe_toolbox.git
cd orange_gualbe_toolbox
python -m venv .venv && source .venv/bin/activate
pip install Orange3 PyQt5 sphinx
pip install -e .
python -m Orange.canvas
```

## Pruebas

Cada `tests/test_*.py` se ejecuta con el Python de Orange y sale con un código distinto de 0 si algo falla:

```bash
python tests/test_smote.py
```

`tests/test_testscorepro.py` necesita además `statsmodels`. El paquete de código fuente (sdist) lleva las pruebas con
sus datos; las que necesitan `assets/` o `manual/`, que solo están en el repositorio, se saltan y lo dicen.

## Cabecera e imágenes

La cabecera del README, `assets/banner.svg`, sale de la descripción de `pyproject.toml` y del icono y el color de la
categoría:

```bash
python3 assets/cabecera.py
```

Las capturas de los widgets que usa la ayuda (`assets/*.png`) se hacen con los widgets reales:

```bash
QT_QPA_PLATFORM=offscreen QT_SCALE_FACTOR=2 python assets/generar_imagenes.py
```

## Workflows de ejemplo

Se describen en `assets/generar_ejemplos.py`, que los monta con los widgets reales y los guarda en
`orangecontrib/orange_gualbe_toolbox/tutorials/`. Con el Python de Orange.app:

```bash
python assets/generar_ejemplos.py
```

## Lista de Gualbe Datasets

La lista de datasets que va en el paquete (`gualbe_datasets.json.gz`) se genera con `assets/generar_catalogo.py`, que
necesita conexión.

## Ayuda de los widgets

La ayuda (F1 / icono "?") se genera con Sphinx dentro del propio paquete y debe reconstruirse antes de empaquetar:

```bash
pip install sphinx
python -m sphinx -b html doc orangecontrib/orange_gualbe_toolbox/_help/html
```

## Manual de usuario

El PDF (`manual/`) y la versión web (`docs/`, que publica GitHub Pages) salen del mismo texto con
`manual/fuentes/montar.sh`; no se editan a mano. El guion hace también un Word, que se queda en el equipo donde se
genera: no se sube. Lo explica [`manual/fuentes/LEEME.md`](manual/fuentes/LEEME.md). No confundas `docs/` con `doc/`, la
ayuda de los widgets.

En Orange, el manual se abre desde **Help → Add-on User Manuals** (`orangecontrib/orange_gualbe_toolbox/_manuales.py`).

## Mantenimiento y publicación en PyPI

Este repositorio es la **fuente de verdad** del add-on. La publicación en
[PyPI](https://pypi.org/project/orange-gualbe-toolbox/) es automática mediante
[Trusted Publishing](https://docs.pypi.org/trusted-publishers/): al publicar una
release `vX.Y.Z` en GitHub, el workflow `.github/workflows/publish.yml` genera la
ayuda, construye el paquete, lo sube a PyPI y adjunta los ficheros a la release.
El workflow rechaza la publicación si la etiqueta no coincide con la versión de
`pyproject.toml`.
