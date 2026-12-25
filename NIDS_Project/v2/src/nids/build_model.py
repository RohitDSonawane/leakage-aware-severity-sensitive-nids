"""Trains the three models of split 0, sets their alarm levels and records their checksums.

python build_model.py     needs about a minute; reads training and validation rows only

Checks without test rows: the alarm levels must equal the ones saved in Phases 6 and 6B, digit for digit.
The full proof on the test part is proof(), called by export_site.py in the one logged opening.
"""
import time

import joblib
import numpy as np

from base import CFG, DATA, FAMILIES, NAMES, NET, RES, SPLIT, V2, load, save, sha256
from core6 import confusion, fit, proba, training, validation
from drift import Reference
from run6 import alarm, cut
from setup_site import SEED, adapt, candidates, gb, levels

SAVED = {"home": ("phase6/final/r0.json", "R17/GB"), "labels200": ("phase6b/final/R17_R18_r0.json", "GB/200/cluster"), "labels2000": ("phase6b/final/R17_R18_r0.json", "GB/2000/cluster")}


def saved(name, code):
    f, k = SAVED[name]
    d = load(V2 / "results" / f)[k]
    if name == "home":
        return d[code]["confusion"], {r: d[code]["alarms"][r]["reset"] for r in d[code]["alarms"]}
    return d["confusion"], {"0.01": d["alarm"]}


def proof(name, model, code, te, thresholds):
    """Exact comparison with the saved results: every cell of the confusion matrix and every alarm count."""
    p, (cm, al) = proba(model, te[0]), saved(name, code)
    mine = confusion(te[1], p.argmax(1), te[2]).tolist()
    got = {r: alarm(p, *te[1:], thresholds[r]) for r in al}
    return {"model": name, "network": code, "flows": len(te[1]), "confusion_identical": mine == cm, "alarms_identical": got == al, "largest_cell_difference": float(np.abs(np.array(mine) - np.array(cm)).max())}


def main():
    t, folder = time.time(), DATA / "models"
    folder.mkdir(parents=True, exist_ok=True)
    train, pool = training("R17", SPLIT), candidates()
    models, about = {"home": fit("GB", gb(), *train, SEED)}, {"home": {"labels": 0, "picked": None}}
    picks = {}
    for name, n in CFG["models"].items():
        if n:
            models[name], i, size = adapt(n, train, pool)
            about[name] = {"labels": n, "picked": np.bincount(pool[1][i], minlength=len(FAMILIES)).tolist()}
            picks |= {f"{name}_i": i, f"{name}_size": size, f"{name}_x": pool[0][i], f"{name}_y": pool[1][i]}
    print("trained", round(time.time() - t), "s", flush=True)
    np.savez_compressed(DATA / "picks.npz", **picks)
    Reference.fit(train[0][train[1] == 0]).write(DATA / "drift_home.npz")
    Reference.fit(pool[0]).write(DATA / "drift_2018.npz")   # after a set-up: the local flows as they came, unlabelled
    del train, pool
    lv, th = {n: {} for n in models}, {n: {} for n in models}
    for net, code in NET.items():
        va = validation(code, SPLIT)
        for name, f in models.items():
            if name != "home" and code != "R18":
                continue
            lv[name][net] = levels(f.predict_proba(va[0]), *va[1:])
            p = proba(f, va[0])
            th[name][code] = {r: cut(p, *va[1:], float(r)) for r in CFG["false_alarm_levels"]}   # as Phase 6 did: 32-bit
            for r, a in saved(name, code)[1].items():
                assert th[name][code][r] == a["threshold"], (name, code, r, th[name][code][r], a["threshold"])
        del va
    for name, f in models.items():
        assert list(f.classes_) == list(range(len(FAMILIES))) and f.n_iter_ == 100
        joblib.dump(f, folder / f"{name}.joblib", compress=3)
        about[name] |= {"file": f"{name}.joblib", "sha256": sha256(folder / f"{name}.joblib"), "flow_tool": CFG["flow_tool"], "features": NAMES, "families": FAMILIES,
                        "trained_on": "200,000 flows of the 2017 training part" + (f" and {about[name]['labels']:,} labelled flows of the 2018 training part" if name != "home" else ""),
                        "levels": lv[name], "phase6_thresholds": th[name]}
    save(RES / "models.json", {"split": SPLIT, "note": "levels: from 64-bit probabilities, used by the engine and the website. phase6_thresholds: the same rule on 32-bit ones, equal to the saved Phase 6 and 6B values.", "models": about}, 1)
    print("saved; alarm levels equal the saved ones", round(time.time() - t), "s", {n: a["picked"] for n, a in about.items()})


if __name__ == "__main__":
    main()
