#!/usr/bin/env bash
# Ejecuta un ejercicio en Orange, con ajustes y HOME aislados y el add-on de este repositorio.
# Uso: capturas.sh [--guardar] <programa.py> [argumentos]
#   Las capturas van a $TRABAJO/capturas; con --guardar, sustituyen a las de cap/. Las cifras salen en pantalla.
set -euo pipefail
AQUI="$(cd "$(dirname "$0")" && pwd)"; TRABAJO="${TRABAJO:-${TMPDIR:-/tmp}/manual_toolbox}"
ORANGE="${ORANGE_PYTHON:-/Applications/Orange.app/Contents/MacOS/python}"; PY="${MANUAL_PYTHON:-python3}"
export SALIDA="$TRABAJO/capturas"; if [[ "${1:-}" == "--guardar" ]]; then SALIDA="$AQUI/cap"; shift; fi
[[ $# -ge 1 && -f "$AQUI/$1" ]] || { sed -n 2,4p "$0"; exit 1; }
scr="$AQUI/$1"; shift; mkdir -p "$SALIDA" "$TRABAJO"
RUN="$(mktemp -d "$TRABAJO/orange.XXXXXX")"; mkdir -p "$RUN"/{home,tmp}; trap 'rm -rf "$RUN"' EXIT
QT_QPA_PLATFORM=offscreen QT_SCALE_FACTOR=2 PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 HOME="$RUN/home" TMPDIR="$RUN/tmp/" \
  "$ORANGE" -u -W ignore "$scr" "$@" 2>&1 | { grep -v -E "propagateSize|qt.qpa.fonts" || true; }
if [[ -f "$SALIDA/informe.pdf" ]]; then      # ejercicio 7: la primera página del informe es una figura
  "$PY" -c 'import sys, pymupdf; pymupdf.open(sys.argv[1] + "/informe.pdf")[0].get_pixmap(dpi=150).save(sys.argv[1] + "/informe0.png")' "$SALIDA"
  rm "$SALIDA/informe.pdf"
fi
echo "Capturas en $SALIDA"
