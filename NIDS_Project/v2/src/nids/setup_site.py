"""Set-up for a new network: group local flows, take one label per group, retrain, set the alarm level.

The recipe is the one tested in Phase 6B ("cluster"). In the demo the dataset plays the analyst.
Reads training and validation rows only.

python setup_site.py 200      retrain and print the scores before and after, on validation rows
"""
import sys
import time

import numpy as np

from base import CFG, FAMILIES, SIX, SPLIT, macro_f1
from adapt import Site, mixed_fit, pick
from core6 import confusion, setting, training, validation
from detector import decide
from run6 import cut

SEED = 10 * SPLIT


def gb(old="R17"):
    return setting(old, SPLIT, "GB")


def candidates(new="R18"):
    """The local flows from which the flows to label are chosen, in their natural mix."""
    return Site(new, SPLIT).draw(CFG["candidates"], "mix", 1)


def adapt(n, train, pool):
    """Returns the retrained model, the picked positions in `pool` and the size of each group."""
    i, size = pick("cluster", n, "GB", gb(), train, *pool, SEED)
    return mixed_fit("GB", gb(), train, pool[0][i], pool[1][i], size, SEED), i, size


def levels(p, y, w):
    """Alarm levels from validation rows. A hair is added, so that rounding in another language cannot flip a flow that sits exactly on the level."""
    return {k: cut(p, y, w, float(k)) + CFG["level_tie"] for k in CFG["false_alarm_levels"]}


def summary(p, y, w, level=None):
    """Score, share of attacks noticed by family and false alarms, for the page."""
    d, n = decide(p, level), np.bincount(y, weights=w, minlength=len(FAMILIES))
    hit = np.bincount(y[d["alarm"]], weights=w[d["alarm"]], minlength=len(FAMILIES))
    rec = {FAMILIES[i]: float(100 * hit[i] / n[i]) if n[i] else None for i in range(1, len(FAMILIES))}
    named = np.where(d["alarm"], p.argmax(1) if level is None else d["family"], 0)
    return {"macro_f1": 100 * macro_f1(confusion(y, named, w)), "recall": rec, "recall_avg": float(np.mean([rec[FAMILIES[i]] for i in SIX if n[i]])), "false_alarms": float(100 * hit[0] / n[0])}


def set_up(n, home, tell=lambda step, share: None, new="R18"):
    """The whole set-up, with progress. Returns the new model and a report; `home` is the detector's model before."""
    t = time.time()
    tell("reading the old training flows", .05)
    train = training("R17", SPLIT)
    tell("grouping 50,000 local flows", .15)
    pool = candidates(new)
    tell(f"labelling {n} flows and retraining", .3)
    f, i, _ = adapt(n, train, pool)
    del train
    tell("scoring validation flows before and after", .7)
    x, y, w = validation(new, SPLIT)
    before, after = home.predict_proba(x), f.predict_proba(x)
    got = np.bincount(pool[1][i], minlength=len(FAMILIES))
    lv = levels(after, y, w)
    return f, {"labels": n, "picked": got.tolist(), "missing": [FAMILIES[k] for k in SIX if not got[k]], "scored_on": "2018 validation part, not the test part", "validation_flows": len(y),
               "before": summary(before, y, w), "after": summary(after, y, w), "after_at_1pct": summary(after, y, w, lv["0.01"]), "levels": lv, "seconds": round(time.time() - t, 1)}


if __name__ == "__main__":
    from detector import load_model
    r = set_up(int(sys.argv[1]), load_model("home")[0], lambda s, p: print(f"{100 * p:3.0f}% {s}", flush=True))[1]
    print(r)
