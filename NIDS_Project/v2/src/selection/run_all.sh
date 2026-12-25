#!/bin/sh
# All Phase 4 runs, one after another. Finished pieces are skipped, so it can be restarted.
cd "$(dirname "$0")/../.." || exit 1
P=../.venv/Scripts/python.exe
for r in 0 1 2 3 4; do
  for c in R17 O17L; do
    $P src/selection/quick.py $c $r || exit 1
    $P src/selection/ga.py $c $r || exit 1
  done
done
