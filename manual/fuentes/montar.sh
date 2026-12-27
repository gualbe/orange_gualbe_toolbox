#!/usr/bin/env bash
# Monta el manual (PDF y web) con el texto de capitulos.py y las capturas de cap/. Hace también el
# Word del que sale el PDF y con el que se compara la web: se queda en este equipo, no se sube.
# Uso: montar.sh [--web] [--guardar]
#   Deja en $TRABAJO/manual/ el Word y el PDF, en $TRABAJO/docs/ la web y en $TRABAJO/pag/ las
#   miniaturas. Con --web hace solo la web, con el PDF y el Word que ya hay en manual/ (sin Word,
#   como en un clon nuevo, la web no se compara con él y se avisa). Con --guardar, además, sustituye los ficheros de manual/ y la carpeta docs/ del repositorio.
set -euo pipefail
AQUI="$(cd "$(dirname "$0")" && pwd)"; REPO="$(cd "$AQUI/../.." && pwd)"
SOLO_WEB=0; GUARDAR=0
for x in "$@"; do case "$x" in
  --web) SOLO_WEB=1;; --guardar) GUARDAR=1;; *) echo "Uso: montar.sh [--web] [--guardar]"; exit 2;;
esac; done
TRABAJO="${TRABAJO:-${TMPDIR:-/tmp}/manual_toolbox}"; mkdir -p "$TRABAJO/manual"
TRABAJO="$(cd "$TRABAJO" && pwd)"; export TRABAJO PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1
PY="${MANUAL_PYTHON:-python3}"; SOFFICE="${SOFFICE:-/Applications/LibreOffice.app/Contents/MacOS/soffice}"
"$PY" -c 'import docutils, docx, PIL, pymupdf' 2>/dev/null || { echo "Faltan paquetes en $PY: vea LEEME.md (MANUAL_PYTHON)"; exit 1; }
"$PY" "$AQUI/imagenes.py"

if [[ $SOLO_WEB == 1 ]]; then
  rm -f "$TRABAJO"/manual/*.docx
  cp "$REPO/manual/Manual_Toolbox_Gualbe.pdf" "$TRABAJO/manual/"
  if [[ -f "$REPO/manual/Manual_Toolbox_Gualbe.docx" ]]; then cp "$REPO/manual/Manual_Toolbox_Gualbe.docx" "$TRABAJO/manual/"; fi
else
  PDF='pdf:writer_pdf_Export:{"ExportBookmarks":{"type":"boolean","value":"true"},"UseTaggedPDF":{"type":"boolean","value":"true"}}'
  rm -f "$TRABAJO/toc.json"; estable=0
  for v in 1 2 3 4; do      # la primera vuelta averigua las páginas del índice; se repite hasta que no cambian
    "$PY" "$AQUI/manual.py"
    zip -qd "$TRABAJO/manual.docx" '*/' >/dev/null 2>&1 || true      # Word puede rechazar entradas de carpeta
    "$SOFFICE" "-env:UserInstallation=file://$TRABAJO/lo" --headless --convert-to "$PDF" --outdir "$TRABAJO" "$TRABAJO/manual.docx" >/dev/null 2>&1
    r=0; "$PY" "$AQUI/paginas.py" indice || r=$?
    if [[ $r == 0 ]]; then estable=1; break; elif [[ $r != 3 ]]; then exit "$r"; fi
  done
  [[ $estable == 1 ]] || { echo "El índice no se estabiliza"; exit 1; }
  "$PY" "$AQUI/paginas.py" hojas; echo "Índice estable"
  for x in docx pdf; do cp "$TRABAJO/manual.$x" "$TRABAJO/manual/Manual_Toolbox_Gualbe.$x"; done
fi

WORD="$TRABAJO/manual/Manual_Toolbox_Gualbe.docx"; [[ -f "$WORD" ]] || WORD=""
web() { "$PY" "$AQUI/manual_web.py" "$1" "$TRABAJO/manual"; "$PY" "$AQUI/web/comprobar.py" "$1" ${WORD:+"$WORD"}; "$PY" "$AQUI/direcciones.py" "$1"; }
web "$TRABAJO/docs"; echo "Resultado en $TRABAJO"
if [[ $GUARDAR == 1 ]]; then      # solo si lo anterior está bien
  [[ $SOLO_WEB == 1 ]] || cp "$TRABAJO"/manual/Manual_Toolbox_Gualbe.{docx,pdf} "$REPO/manual/"
  web "$REPO/docs"; echo "Manual sustituido"
fi
