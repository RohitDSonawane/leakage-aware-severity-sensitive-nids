"""Quick selectors and references for one version and repeat.

Usage: python quick.py O17L|R17 repeat     Saves after every fit and can be restarted.
"""
import json
import os
import sys
import time

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier

from lib import CFG, FAMILIES, OUT, Data, confusion, f1_by_family, macro_f1, rank_ig, rank_rf, top

ALL9 = list(range(len(FAMILIES)))


class Judge:
    """Trains a fresh model on the sample and scores the full validation part."""

    def __init__(self, d, jobs=10):
        self.d, self.jobs, self.xv, self.yv = d, jobs, np.asarray(d.X[d.val]), d.y[d.val]

    def score(self, x, y, cols, seed, model="rf"):
        cols = np.asarray(cols)
        if model == "rf":
            m = RandomForestClassifier(**CFG["judge"], random_state=seed, n_jobs=self.jobs)
        else:
            m = HistGradientBoostingClassifier(random_state=seed, early_stopping=False, l2_regularization=1.0)
        cm = confusion(self.yv, m.fit(x[:, cols], y).predict(self.xv[:, cols]))
        return {"macro_f1": macro_f1(cm), "macro_f1_nine": macro_f1(cm, ALL9), "f1": f1_by_family(cm).round(5).tolist(),
                "confusion": cm.astype(int).tolist()}


class Store:
    def __init__(self, path):
        self.path = path
        self.data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"rankings": {}, "scores": {}}

    def save(self):
        t = self.path.with_suffix(".tmp")
        with open(t, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(self.data))
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(t, self.path)


def main(code, repeat):
    d, st = Data(code, repeat), Store(OUT / "runs" / f"quick_{code}_r{repeat}.json")
    j, main_k = Judge(d), CFG["main_size"]
    st.data["features_varying"] = None
    for draw in range(CFG["sample"]["draws"]):
        pick, _ = d.sample(CFG["sample"]["rows"], repeat, draw)
        x, y = np.asarray(d.X[pick]), d.y[pick]
        seed = 1000 * repeat + draw

        def run(name, cols, model="rf"):
            if name not in st.data["scores"]:
                t = time.time()
                st.data["scores"][name] = {"columns": np.asarray(cols).tolist(), **j.score(x, y, cols, seed, model), "seconds": round(time.time() - t, 1)}
                st.save()
                print(code, repeat, name, round(st.data["scores"][name]["macro_f1"], 4), st.data["scores"][name]["seconds"], "s", flush=True)

        for sel, f in (("IG", rank_ig), ("RF", rank_rf)):
            key = f"{sel}_d{draw}"
            if key not in st.data["rankings"]:
                st.data["rankings"][key] = f(x, y, seed).tolist()
                st.save()
            s = np.array(st.data["rankings"][key])
            for k in CFG["sizes"] if draw == 0 else [main_k]:
                run(f"{sel}_k{k}_d{draw}", top(s, k))
            if draw == 0:
                run(f"{sel}_k{main_k}_boost", top(s, main_k), "boost")
        if draw == 0:
            vary = np.flatnonzero(x.min(0) != x.max(0))
            st.data["features_varying"] = len(vary)
            run("all", np.arange(x.shape[1]))
            run("all_boost", np.arange(x.shape[1]), "boost")
            for k, n in CFG["random_subsets"].items():
                rng = np.random.default_rng([CFG["seed"], 7, repeat, int(k)])
                for i in range(n):
                    run(f"random_k{k}_{i}", np.sort(rng.choice(vary, int(k), replace=False)))
    st.data["complete"] = True
    st.save()


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]))
