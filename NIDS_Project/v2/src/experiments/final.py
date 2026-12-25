"""Final fits and the only place where test rows are scored.

Usage: python final.py        Needs freeze.json with matching checksums. Restartable.
"""
import json
import os
import sys
import time
from datetime import datetime

import numpy as np
import pandas as pd

from core import FAMILIES, MODELS, NAMES, PRED, RES, V2, X, Cell, Store, cells, confusion, fit, proba, rank_ig, scores, top
from freeze import current
from roles import TOOLS

ALL = np.arange(len(NAMES))
DROP = {"no_socket": [c for c in ALL if NAMES[c] not in X["drop"]["no_socket"]],
        "no_size": [c for c in ALL if not any(w in NAMES[c] for w in X["drop"]["no_size_words"])]}


def open_test():
    fz = json.loads((RES / "freeze.json").read_text(encoding="utf-8"))
    now = current()
    changed = [k for k in fz["sha256"] if fz["sha256"][k] != now.get(k)]
    with open(RES / "test_openings.log", "a", encoding="utf-8") as f:
        f.write(f"{datetime.now().isoformat(timespec='seconds')} {'REFUSED ' + str(changed) if changed else 'opened'}\n")
    if changed:
        sys.exit(f"changed since the freeze: {changed}")
    os.environ["PHASE5_TEST_OPEN"] = "yes"


def alarms(val_y, val_p, y, p):
    """Alarm score = 1 - P(Benign). Thresholds come from validation benign flows."""
    out, sv, st = {}, 1 - val_p[:, 0], 1 - p[:, 0]
    for rate in X["false_alarm_rates"]:
        t = float(np.quantile(sv[val_y == 0], 1 - rate, method="higher"))
        hit = st > t
        out[str(rate)] = {"threshold": t, "test_false_alarm_rate": float(hit[y == 0].mean()), "attack_recall": float(hit[y != 0].mean()),
                          "caught": np.bincount(y[hit], minlength=len(FAMILIES)).tolist(), "flows": np.bincount(y, minlength=len(FAMILIES)).tolist()}
    return out


def save(name, pred, p):
    f = PRED / f"{name}.npz"
    np.savez_compressed(f.with_suffix(".tmp.npz"), pred=pred.astype(np.int8), benign=p[:, 0])
    os.replace(f.with_suffix(".tmp.npz"), f)


def setting(code, protocol, repeat, model):
    t = json.loads((RES / "tune" / f"{code}_{protocol}_r{repeat}.json").read_text(encoding="utf-8"))
    return X["settings"][model][t[model]["best"]]


def cell(code, protocol, repeat):
    st = Store(RES / "final" / f"{code}_{protocol}_r{repeat}.json")
    if "complete" in st:
        return
    c, begun, seed = Cell(code, protocol, repeat), time.time(), 10 * repeat
    pick, x, y = c.training(X["train_rows"])
    te = c.test_rows()
    xt, yt, xv, yv = c.rows(te), c.y[te], c.rows(c.val), c.y[c.val]
    S = {m: setting(code, protocol, repeat, m) for m in MODELS}

    def run(name, model, cols=ALL, treatment="none", rows=None, test=None, keep=False, xy=None):
        if name in st:
            return None
        cols = np.asarray(cols)
        a, b = xy or ((x, y) if rows is None else (x[rows], y[rows]))
        t = time.time()
        m = fit(model, S[model], a[:, cols] if len(cols) < len(ALL) else a, b, seed, treatment)
        t1 = time.time()
        use = slice(None) if test is None else test
        p = proba(m, xt[use][:, cols] if len(cols) < len(ALL) else xt[use])
        t2 = time.time()
        pred = p.argmax(1)
        r = {**scores(confusion(yt[use], pred)), "fit_seconds": round(t1 - t, 1), "score_seconds": round(t2 - t1, 2), "scored_rows": len(p)}
        if model == "LR":
            r["iterations"] = int(m[-1].n_iter_.max())
        if keep:
            r["alarms"] = alarms(yv, proba(m, xv), yt, p)
            save(f"{code}_{protocol}_r{repeat}_{name}", pred, p)
        st.put(name, r)
        return m

    st.data.setdefault("Dummy", scores(confusion(yt, np.zeros(len(yt), int))))
    cross = None
    for m in MODELS:
        if m in st and (f"{m}_to_R17" in st or (code, protocol) != ("O17L", "P3")):
            continue
        st.data.pop(m, None)
        f = run(m, m, keep=True)
        if (code, protocol) == ("O17L", "P3"):
            if cross is None:
                o = Cell("R17", "P3", repeat)
                i = o.test_rows()
                cross = o.rows(i), o.y[i]
            p = proba(f, cross[0])
            save(f"{code}_{protocol}_r{repeat}_{m}_to_R17", p.argmax(1), p)
            st.put(f"{m}_to_R17", {**scores(confusion(cross[1], p.argmax(1))), "alarms": alarms(yv, proba(f, xv), cross[1], p)})
    cross = None
    if code != "W17" and protocol in ("P2", "P3"):
        for m in ("LR", "RF", "GB"):
            for tr in ("weights", "smote"):
                run(f"{m}_{tr}", m, treatment=tr)
    if code != "W17" and protocol == "P3":
        ig = top(rank_ig(x, y, 0), 23)
        for m in ("RF", "GB"):
            for name, cols in {**DROP, "IG23": ig}.items():
                run(f"{m}_{name}", m, cols=cols)
        if repeat == 0 and "RF_shuffled" not in st:
            run("RF_shuffled", "RF", xy=(x, np.random.default_rng(1).permutation(y)))
    if code == "R17" and protocol == "P3":
        gone = pd.read_parquet(V2 / "data/splits/R17_index.parquet", columns=["attempted"])["attempted"].to_numpy()
        for m in MODELS:
            run(f"{m}_attempted_removed", m, rows=~gone[pick], test=~gone[te])
    st.put("complete", True)
    print(code, protocol, repeat, {m: round(st.data[m]["macro_f1"], 4) for m in MODELS}, round(time.time() - begun), "s", flush=True)


def held_out(code, protocol):
    """P5: Bot against Benign. P7: is an unseen tool flagged as any attack?"""
    st = Store(RES / "final" / f"{code}_{protocol}.json")
    tool = pd.read_parquet(V2 / f"data/splits/{code}_index.parquet", columns=["tool"])["tool"].astype(str).to_numpy()
    for r in range(5 if protocol == "P5" else len(TOOLS)):
        for m in ("RF", "GB"):
            if f"{m}_{r}" in st:
                continue
            c = Cell(code, protocol, r)
            _, x, y = c.training(X["train_rows"])
            te = c.test_rows()
            yt, yv = c.y[te], c.y[c.val]
            f = fit(m, setting(code, "P3", 0, m), x, y, r)
            p, pv = proba(f, c.rows(te)), proba(f, c.rows(c.val))
            out = {**scores(confusion(yt, p.argmax(1))), "alarms": alarms(yv, pv, yt, p)}
            if protocol == "P7":
                u, s = tool[te] == TOOLS[r], 1 - p[:, 0]
                out |= {"tool": TOOLS[r], "tool_flows": int(u.sum()), "flagged_as_attack": int((p.argmax(1)[u] != 0).sum()), "right_family": int((p.argmax(1)[u] == yt[u]).sum()),
                        "flagged_at_alarm_rate": {k: int((s[u] > v["threshold"]).sum()) for k, v in out["alarms"].items()}}
            st.put(f"{m}_{r}", out)
    print(code, protocol, "done", flush=True)


if __name__ == "__main__":
    open_test()
    PRED.mkdir(parents=True, exist_ok=True)
    for k in cells():
        cell(*k)
    for v in ("R17", "O17L"):
        held_out(v, "P5")
        held_out(v, "P7")
