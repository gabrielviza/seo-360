#!/usr/bin/env bash
# Ejecuta SEO 360 desde cualquier carpeta de trabajo (macOS, Linux y Windows con Git Bash).
#   SEO360_HOME  carpeta de trabajo (por defecto, la carpeta actual)
#   PYTHON       intérprete a usar (por defecto .venv de la carpeta de trabajo, si existe; si no, python3 o python)
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORK="${SEO360_HOME:-$PWD}"
if [ -z "$PYTHON" ]; then
  if [ -x "$WORK/.venv/bin/python" ]; then PYTHON="$WORK/.venv/bin/python"
  elif [ -x "$WORK/.venv/Scripts/python.exe" ]; then PYTHON="$WORK/.venv/Scripts/python.exe"
  elif command -v python3 >/dev/null 2>&1 && python3 -c "import sys" >/dev/null 2>&1; then PYTHON=python3
  else PYTHON=python; fi
fi
export SEO360_HOME="$WORK"
export PYTHONPATH="$DIR${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONIOENCODING=utf-8
if ! "$PYTHON" -c "import openpyxl, PIL" 2>/dev/null; then
  echo "Falta openpyxl/pillow. Crea el entorno en la carpeta de trabajo:" >&2
  echo "  macOS/Linux:  python3 -m venv \"$WORK/.venv\" && \"$WORK/.venv/bin/pip\" install -r \"$DIR/requirements.txt\"" >&2
  echo "  Windows:      python -m venv .venv && .venv/Scripts/pip install -r \"$DIR/requirements.txt\"" >&2
  exit 3
fi
exec "$PYTHON" -m seo360 "$@"
