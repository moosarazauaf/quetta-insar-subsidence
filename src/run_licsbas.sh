#!/usr/bin/env bash
# LiCSBAS time series for one frame, from the clipped GEOC folder made by get_licsar_clips.py.
# usage: bash src/run_licsbas.sh 042A_05933_131313 [short]
# 'short' keeps only pairs of at most 24 days (TS_GEOCml1_short); without it, all pairs incl. near-annual ones
set -euo pipefail
source "$(dirname "$0")/env.sh"
F=$1
W="$P/work/$F"
mkdir -p "$W"
cd "$W"
# LiCSBAS reads GEOC/ in the working folder; keep raw clips under data/ and link them in
[ -e GEOC ] || cmd //c mklink //J GEOC "$(cygpath -w "$P/data/licsar/$F/GEOC")" > /dev/null
N=4
T=TS_GEOCml1; X=""
# LiCSBAS drops pairs at or above --maxbtemp, so 25 keeps the 24-day pairs
[ "${2:-}" = short ] && { T=TS_GEOCml1_short; X="--maxbtemp 25"; }
run() { echo "== $*"; "$PY" "$LB" "$@" > "log_${1%%_*}_$T.txt" 2>&1 || { tail -20 "log_${1%%_*}_$T.txt"; exit 1; }; }
[ -d GEOCml1 ] || run LiCSBAS02_ml_prep.py -i GEOC -o GEOCml1 -n 1 --n_para $N
run LiCSBAS11_check_unw.py -d GEOCml1 -t $T -u 0.3 -c 0.05 $X
run LiCSBAS12_loop_closure.py -d GEOCml1 -t $T -l 1.5 --n_para $N --nopngs
run LiCSBAS13_sb_inv.py -d GEOCml1 -t $T --inv_alg WLS --n_para $N --nopngs
run LiCSBAS14_vel_std.py -t $T
run LiCSBAS15_mask_ts.py -t $T
run LiCSBAS16_filt_ts.py -t $T --n_para $N
echo "done $F $T"
