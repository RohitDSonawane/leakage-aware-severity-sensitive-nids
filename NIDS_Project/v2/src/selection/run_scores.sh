#!/bin/sh
# After run_all.sh: score GA and swapped subsets, then analyse. Restartable.
cd "$(dirname "$0")/../.." || exit 1
for r in 0 1 2 3 4; do for c in R17 O17L; do ../.venv/Scripts/python.exe src/selection/score_ga.py $c $r || exit 1; done; done
