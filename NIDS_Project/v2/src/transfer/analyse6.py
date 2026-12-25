"""Phase 6 tables and verdicts. Usage: python analyse6.py"""
import json

import numpy as np

from core6 import FAMILIES, K, MODELS, RES, SCORED, T
from analyse5 import contrast, two_way
from lib import f1_by_family, macro_f1
from stats import verdicts

R17, R18 = "R17", "R18"


def binary_f1(cm):
    tp, fp, fn = cm[1:, 1:].sum(), cm[0, 1:].sum(), cm[1:, 0].sum()
    return float(2 * tp / (2 * tp + fp + fn))


def main():
    d = [json.loads((RES / "final" / f"r{r}.json").read_text(encoding="utf-8")) for r in range(K)]
    C = lambda name, t: [np.array(x[name][t]["confusion"]) for x in d]
    mg, res = T["margin"], {"loss": [], "repair": [], "no_socket": [], "few_labels": [], "cells": {}, "slowed": {}, "missing_alone": []}
    for m in MODELS:
        for home, away in ((R18, R17), (R17, R18)):   # same test flows, model trained at home or away
            res["loss"].append({"test": home, "model": m, **contrast([(1, C(f"{home}/{m}", home)), (-1, C(f"{away}/{m}", home))], mg)})
        res["repair"].append({"model": m, **two_way([(1, C(f"R17/{m}", R18)), (-1, C(f"O17L/{m}", R18))], mg)})
    for m in ("RF", "GB"):
        for s, t in ((R17, R18), (R18, R17)):
            res["no_socket"].append({"train": s, "model": m, **two_way([(1, C(f"{s}/{m}/no_socket", t)), (-1, C(f"{s}/{m}", t))], mg)})
    for n in T["few_labels"]:
        for m in ("LR", "RF", "GB"):
            if all(R18 in x[f"few{n}/{m}/alone"] for x in d):
                res["few_labels"].append({"labels": n, "model": m, **two_way([(1, C(f"few{n}/{m}/added", R18)), (-1, C(f"few{n}/{m}/alone", R18))], mg)})
            else:
                res["missing_alone"].append([n, m])
    for k in ("loss", "repair", "no_socket", "few_labels"):
        verdicts(res[k])
    for name in d[0]:
        if name == "complete":
            continue
        for t in (R17, R18):
            if not all(t in x[name] for x in d):
                continue
            cm = sum(C(name, t))
            c = {"macro_f1": macro_f1(cm), "each": [round(macro_f1(q), 4) for q in C(name, t)], "binary_f1": binary_f1(cm), "auc": float(np.mean([x[name][t]["auc"] for x in d])),
                 "f1": dict(zip(FAMILIES, f1_by_family(cm).round(4).tolist())), "recall": dict(zip(FAMILIES, (np.diag(cm) / np.maximum(cm.sum(1), 1)).round(4).tolist())),
                 "macro_recall": float((np.diag(cm) / np.maximum(cm.sum(1), 1))[SCORED].mean()),
                 "false_alarm_rate": float(cm[0, 1:].sum() / cm[0].sum()), "flagged": dict(zip(FAMILIES, (1 - cm[:, 0] / np.maximum(cm.sum(1), 1)).round(4).tolist())), "confusion": cm.round().tolist()}
            if "alarms" in d[0][name][t]:
                c["alarms"] = {}
                for rate in map(str, T["false_alarm_rates"]):
                    for how in ("carried", "reset"):
                        a, b = (np.sum([x[name][t]["alarms"][rate][how][q] for x in d], 0) for q in ("caught", "flows"))
                        fa, tp = float(a[0] / b[0]), float(a[1:].sum() / b[1:].sum())
                        c["alarms"][f"{rate}/{how}"] = {"false_alarm_rate": fa, "attack_recall": tp, "recall": dict(zip(FAMILIES[1:], np.divide(a[1:], b[1:], out=np.zeros(8), where=b[1:] > 0).round(4).tolist())),
                                                        "precision_at_attack_share": {str(s): round(s * tp / (s * tp + (1 - s) * fa), 4) if tp + fa else None for s in T["attack_shares"]}}
            res["cells"][f"{name}>{t}"] = c
            if "slowed" in d[0][name][t]:
                for k in map(str, T["slow_down"]):
                    s = sum(np.array(x[name][t]["slowed"][k]["confusion"]) for x in d)
                    a, b = (np.sum([x[name][t]["slowed"][k]["alarm"][q] for x in d], 0) for q in ("caught", "flows"))
                    res["slowed"][f"{name}>{t} x{k}"] = {"macro_f1": macro_f1(s), "attacks_flagged": float(s[1:, 1:].sum() / s[1:].sum()), "attack_recall_at_1pct": float(a[1:].sum() / b[1:].sum()),
                                                         "flagged": dict(zip(FAMILIES, (1 - s[:, 0] / np.maximum(s.sum(1), 1)).round(4).tolist()))}
    for m in MODELS:
        for home, away in ((R18, R17), (R17, R18)):
            a, own, same = (res["cells"][k]["macro_f1"] for k in (f"{away}/{m}>{home}", f"{away}/{m}>{away}", f"{home}/{m}>{home}"))
            res.setdefault("retention", {})[f"{away}->{home}/{m}"] = {"cross": a, "own_domain": own, "same_test_home_model": same, "R_transfer": a / own, "R_same_test": a / same}
    (RES / "analysis.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    for k in ("loss", "repair", "no_socket", "few_labels"):
        for r in res[k]:
            print(k, [r[c] for c in ("test", "train", "labels", "model") if c in r], round(100 * r["effect"], 2), [round(100 * float(c), 2) for c in r["ci95"]], r["verdict"])
    for k, v in res["retention"].items():
        print(k, {a: round(b, 3) for a, b in v.items()})


if __name__ == "__main__":
    main()
