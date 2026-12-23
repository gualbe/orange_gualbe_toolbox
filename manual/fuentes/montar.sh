#!/usr/bin/env bash
# Monta el manual (Word y PDF) con el texto de manual.py y las capturas de cap/.
# Uso: montar.sh [--guardar]
#   Deja manual.docx, manual.pdf y las miniaturas pag/hoja*.png en $TRABAJO; con --guardar, además
#   sustituye los dos ficheros del manual.
set -euo pipefail
AQUI="$(cd "$(dirname "$0")" && pwd)"; TRABAJO="${TRABAJO:-${TMPDIR:-/tmp}/manual_toolbox}"; mkdir -p "$TRABAJO"
TRABAJO="$(cd "$TRABAJO" && pwd)"; export TRABAJO PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1
PY="${MANUAL_PYTHON:-python3}"; SOFFICE="${SOFFICE:-/Applications/LibreOffice.app/Contents/MacOS/soffice}"
"$PY" -c 'import docx, PIL, pymupdf' 2>/dev/null || { echo "Faltan paquetes en $PY: vea LEEME.md (MANUAL_PYTHON)"; exit 1; }
PDF='pdf:writer_pdf_Export:{"ExportBookmarks":{"type":"boolean","value":"true"},"UseTaggedPDF":{"type":"boolean","value":"true"}}'
"$PY" "$AQUI/imagenes.py"
rm -f "$TRABAJO/toc.json"; estable=0
for v in 1 2 3 4; do      # la primera vuelta averigua las páginas del índice; se repite hasta que no cambian
  "$PY" "$AQUI/manual.py"
  zip -qd "$TRABAJO/manual.docx" '*/' >/dev/null 2>&1 || true      # Word puede rechazar entradas de carpeta
  "$SOFFICE" "-env:UserInstallation=file://$TRABAJO/lo" --headless --convert-to "$PDF" --outdir "$TRABAJO" "$TRABAJO/manual.docx" >/dev/null 2>&1
  r=0; "$PY" "$AQUI/paginas.py" indice || r=$?
  if [[ $r == 0 ]]; then estable=1; break; elif [[ $r != 3 ]]; then exit "$r"; fi
done
[[ $estable == 1 ]] || { echo "El índice no se estabiliza"; exit 1; }
"$PY" "$AQUI/paginas.py" hojas; echo "Índice estable. Resultado en $TRABAJO"
if [[ "${1:-}" == "--guardar" ]]; then
  for x in docx pdf; do cp "$TRABAJO/manual.$x" "$AQUI/../Manual_Toolbox_Gualbe.$x"; done; echo "Manual sustituido"
fi
