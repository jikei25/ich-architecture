#!/usr/bin/env bash
# Builds every diagram of the report into a vector PDF next to its source, inside Docker.
#   *.puml -> PlantUML TikZ output (*.puml.tex), wrapped by its fig_*.tex
#   fig_*.tex -> fig_*.pdf (XeLaTeX, standalone)
# Usage: ./build.sh [fig_name ...]   (default: all)
set -euo pipefail
cd "$(dirname "$0")"
TEXLIVE=texlive/texlive:latest
PLANTUML=plantuml/plantuml:latest
for puml in *.puml; do
  [ -e "$puml" ] || continue
  docker run --rm -u "$(id -u):$(id -g)" -v "$PWD:/w" -w /w "$PLANTUML" -tlatex:nopreamble -charset UTF-8 "$puml" >/dev/null
done
names=("$@")
[ ${#names[@]} -gt 0 ] || names=($(ls fig_*.tex | sed 's/\.tex$//'))
for name in "${names[@]}"; do
  docker run --rm -u "$(id -u):$(id -g)" -e HOME=/tmp -v "$PWD:/w" -w /w "$TEXLIVE" \
    xelatex -interaction=nonstopmode -halt-on-error "$name.tex" >"/tmp/$name.log" 2>&1 \
    || { tail -30 "/tmp/$name.log"; echo "FAILED: $name"; exit 1; }
  echo "built $name.pdf"
done
rm -f ./*.aux ./*.log
