# source this: puts the conda env's DLLs on PATH (needed for numpy/MKL without `conda activate`)
P="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PATH="$P/.env:$P/.env/Library/bin:$P/.env/Scripts:$PATH"
export PY="$P/.env/python.exe"
export LB="$P/src/licsbas.py"
