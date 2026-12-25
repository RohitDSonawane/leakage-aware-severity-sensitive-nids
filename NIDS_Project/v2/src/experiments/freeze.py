"""Fix everything before the test part is opened. Usage: python freeze.py   (once, after tuning)"""
import json
import math
import sys
from datetime import datetime

import numpy as np

from core import MODELS, RES, V2, X, cells
from common import sha256

FILES = ["configs/experiments.json", "configs/selection.json", "configs/splits.json", "configs/feature_map.json", "results/phase3/split_manifest.json",
         "src/experiments/core.py", "src/experiments/final.py", "src/experiments/analyse5.py", "src/selection/lib.py", "src/selection/stats.py", "src/splits/roles.py"]


def current():
    out = {f: sha256(V2 / f) for f in FILES}
    out |= {f"tune/{'_'.join(map(str, (c, p)))}_r{r}": sha256(RES / "tune" / f"{c}_{p}_r{r}.json") for c, p, r in cells()}
    out |= {f"data/{c}_{k}": sha256(V2 / f"data/splits/{c}_{k}.parquet") for c in ("O17L", "R17", "W17") for k in ("splits", "index")}
    return out


def margin(planned, sd):
    return planned if sd <= planned else math.ceil(sd * 200) / 200


if __name__ == "__main__":
    path = RES / "freeze.json"
    if path.exists():
        sys.exit("already frozen")
    sd = {}
    for v in X["main"]["versions"]:
        for m in MODELS:
            q = [np.var([json.loads((RES / "pilot" / f"{v}_r{r}.json").read_text())[f"{m}_{d}"] for d in range(3)], ddof=1) for r in range(3)]
            sd[f"{v}_{m}"] = float(np.sqrt(np.mean(q)))
    rms = float(np.sqrt(np.mean(np.square(list(sd.values())))))
    planned = {"T1": .005, "T2a": .01, "T2b": .01, "T2c": .01, "T5": .01}
    fz = {"frozen_at": datetime.now().isoformat(timespec="seconds"), "variation_sd": sd, "variation_rms": rms,
          "margins": {k: margin(v, rms) for k, v in planned.items()}, "planned_margins": planned, "sha256": current()}
    path.write_text(json.dumps(fz, indent=1), encoding="utf-8")
    print({k: v for k, v in fz.items() if k != "sha256"}, len(fz["sha256"]), "files")
