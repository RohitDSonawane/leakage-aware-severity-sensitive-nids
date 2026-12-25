"""Pilot and tuning, on training and validation data only.

Usage: python tune.py pilot | python tune.py tune      Restartable.
"""
import sys
import time

import numpy as np

from core import MODELS, RES, X, Cell, Store, cells, confusion, fit, macro_f1


def pilot():
    for r in range(3):
        for code in X["main"]["versions"]:
            st = Store(RES / "pilot" / f"{code}_r{r}.json")
            if len(st.data) == 12:
                continue
            c = Cell(code, "P3", r)
            xv, yv = c.rows(c.val), c.y[c.val]
            for draw in range(3):
                _, x, y = c.training(X["train_rows"], draw)
                for m in MODELS:
                    if f"{m}_{draw}" not in st:
                        st.put(f"{m}_{draw}", macro_f1(confusion(yv, fit(m, X["settings"][m][0], x, y, 10 * r + draw).predict(xv))))
                        print(code, r, m, draw, round(st.data[f"{m}_{draw}"], 4), flush=True)


def tune():
    for code, p, r in cells():
        st = Store(RES / "tune" / f"{code}_{p}_r{r}.json")
        if len(st.data) == len(MODELS):
            continue
        c, t = Cell(code, p, r), time.time()
        xv, yv = c.rows(c.val), c.y[c.val]
        _, x, y = c.training(X["tune_rows"], 50)
        for m in MODELS:
            if m not in st:
                s, it = [], []
                for i, setting in enumerate(X["settings"][m]):
                    f = fit(m, setting, x, y, 10 * r)
                    s.append(macro_f1(confusion(yv, f.predict(xv))))
                    if m == "LR":
                        it.append(int(f[-1].n_iter_.max()))
                st.put(m, {"scores": s, "best": int(np.argmax(s)), "iterations": it})
        print(code, p, r, {m: (v["best"], round(max(v["scores"]), 4)) for m, v in st.data.items()}, round(time.time() - t), "s", flush=True)


if __name__ == "__main__":
    {"pilot": pilot, "tune": tune}[sys.argv[1]]()
