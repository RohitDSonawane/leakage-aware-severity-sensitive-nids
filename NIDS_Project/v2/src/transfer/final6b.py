"""Phase 6B test run for the chosen variant: labels picked by cluster against random picks.

Usage: python final6b.py freeze | python final6b.py final     Restartable.
"""
import json
import os
import sys
import time
from datetime import datetime

import numpy as np

from adapt import Site, mixed_fit, pick
from common import sha256
from core6 import K, RES, T, V2, Store, confusion, macro_f1, proba, setting, test, training, validation
from run6 import alarm, cut
from run6b import OUT, SITE, WAYS

FILES = ["configs/transfer.json", "configs/experiments.json", "src/experiments/core.py", "src/transfer/core6.py", "src/transfer/adapt.py", "src/transfer/run6.py", "src/transfer/run6b.py",
         "src/transfer/final6b.py", "src/transfer/analyse6b.py", "reports/Phase6B_Design.md", "results/phase6b/choice.json", "data/splits/R18_pool.parquet", "data/matrix/R18.npy"]


def checksums():
    return {f: sha256(V2 / f) for f in FILES}


def open_test():
    fz, now = json.loads((OUT / "freeze.json").read_text(encoding="utf-8"))["sha256"], checksums()
    changed = [k for k in fz if fz[k] != now[k]]
    with open(OUT / "test_openings.log", "a", encoding="utf-8") as f:
        f.write(f"{datetime.now().isoformat(timespec='seconds')} {'REFUSED ' + str(changed) if changed else 'opened'}\n")
    if changed:
        sys.exit(f"changed since the freeze: {changed}")
    os.environ["PHASE6_TEST_OPEN"] = "yes"


def final():
    open_test()
    for r in range(K):
        for old, new in WAYS:
            st, t = Store(OUT / "final" / f"{old}_{new}_r{r}.json"), time.time()
            if "complete" in st:
                continue
            train, pool, te, va = training(old, r), Site(new, r).draw(SITE, "mix", 1), test(new, r), validation(new, r)
            for m in ("RF", "GB"):
                g = setting(old, r, m)
                for n in T["few_labels"][:2]:
                    for how in ("random", "cluster"):
                        if f"{m}/{n}/{how}" in st:
                            continue
                        i, w = pick(how, n, m, g, train, *pool, 10 * r)
                        f = mixed_fit(m, g, train, pool[0][i], pool[1][i], w, 10 * r)
                        p = proba(f, te[0])
                        st.put(f"{m}/{n}/{how}", {"confusion": confusion(te[1], p.argmax(1), te[2]).tolist(), "alarm": alarm(p, *te[1:], cut(proba(f, va[0]), *va[1:], .01)),
                                                  "labels": np.bincount(pool[1][i], minlength=9).tolist()})
            st.put("complete", True)
            print(old, new, r, {k: round(macro_f1(np.array(v["confusion"])), 3) for k, v in st.data.items() if k != "complete"}, round(time.time() - t), "s", flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "freeze":
        assert not (OUT / "freeze.json").exists(), "already frozen"
        (OUT / "freeze.json").write_text(json.dumps({"frozen_at": datetime.now().isoformat(timespec="seconds"), "sha256": checksums()}, indent=1), encoding="utf-8")
        print("frozen", len(FILES), "items")
    else:
        final()
