"""Phase 4 tests T3 and T4 and supporting tables. Usage: python analyse.py"""
import json
from itertools import combinations

import numpy as np
from scipy.stats import spearmanr

from lib import CFG, OUT, shared_features
from score_ga import load
from stats import corrected_t, jaccard, jackknife, judge, overlap_drop, phi, verdicts

V, R, K, MAIN = ("O17L", "R17"), CFG["repeats"], CFG["sizes"], CFG["main_size"]
names = shared_features()
q = {(v, r): load(f"quick_{v}_r{r}") for v in V for r in R}
g = {(v, r): load(f"ga_scores_{v}_r{r}")["scores"] for v in V for r in R}
sets = {(s, k, v): [q[v, r]["scores"][f"{s}_k{k}_d0"]["columns"] for r in R] for s in ("IG", "RF") for k in K for v in V}
sets |= {("GA", MAIN, v): [g[v, r]["GA"]["columns"] for r in R] for v in V}
res = {"T3": [], "T4": [], "stability": {}, "scores": {}, "rank_correlation": {}, "run_to_run": {}, "chosen_all_five": {}, "swapped": {}}

for s, k in [(s, k) for s in ("IG", "RF") for k in K] + [("GA", MAIN)]:
    a, b = sets[s, k, "O17L"], sets[s, k, "R17"]
    row = judge(*jackknife(lambda keep: overlap_drop(a, b, keep), len(R)), CFG["margins"]["T3_jaccard"])
    pair = lambda z: float(np.mean([jaccard(z[i], z[j]) for i, j in combinations(R, 2)]))
    res["T3"].append({"selector": s, "size": k, "within_O17L": pair(a), "within_R17": pair(b),
                      "between": float(np.mean([jaccard(a[i], b[j]) for i in R for j in R if i != j])), **row})
    res["stability"][f"{s}_k{k}"] = {v: float(phi(sets[s, k, v], len(names))) for v in V}
verdicts(res["T3"])


def mean(v, f, m="macro_f1"):
    x = [f(r)[m] for r in R]
    return {"mean": float(np.mean(x)), "sd": float(np.std(x, ddof=1)), "each": [round(i, 5) for i in x]}


for v in V:
    t = res["scores"][v] = {}
    S = lambda n: (lambda r: q[v, r]["scores"][n])
    for m, end in (("macro_f1", ""), ("macro_f1_nine", "_nine")):
        t["all" + end] = mean(v, S("all"), m)
        t[f"GA_k{MAIN}" + end] = mean(v, lambda r: g[v, r]["GA"], m)
        for s in ("IG", "RF"):
            for k in K:
                t[f"{s}_k{k}" + end] = mean(v, S(f"{s}_k{k}_d0"), m)
        for k, n in CFG["random_subsets"].items():
            t[f"random_k{k}" + end] = mean(v, lambda r: {m: float(np.mean([q[v, r]["scores"][f"random_k{k}_{i}"][m] for i in range(n)]))}, m)
    t["boost"] = {n: mean(v, lambda r: load(f"boost_{v}_r{r}")["scores"][n]) for n in ("all", "GA", "IG", "RF")}
    t["f1_by_family"] = {n: np.mean([f(r)["f1"] for r in R], axis=0).round(4).tolist() for n, f in
                         {"all": S("all"), "GA": lambda r: g[v, r]["GA"], "IG": S(f"IG_k{MAIN}_d0"), "RF": S(f"RF_k{MAIN}_d0")}.items()}
    ga, ig, rf = (np.array(t[n]["each"]) for n in (f"GA_k{MAIN}", f"IG_k{MAIN}", f"RF_k{MAIN}"))
    res["T4"].append({"version": v, "comparison": "GA - IG", "each": (ga - ig).round(5).tolist(), **judge(*corrected_t(ga - ig, 1 / 3), CFG["margins"]["T4_macro_f1"])})
    for n in ("all", f"random_k{MAIN}"):
        t[f"GA_minus_{n}_no_verdict"] = judge(*corrected_t(ga - np.array(t[n]["each"]), 1 / 3), .01)
        t[f"IG_minus_{n}_no_verdict"] = judge(*corrected_t(ig - np.array(t[n]["each"]), 1 / 3), .01)
    t["GA_minus_RF_no_verdict"] = judge(*corrected_t(ga - rf, 1 / 3), .01)
    t["boost"]["GA_minus_IG_no_verdict"] = judge(*corrected_t(np.array(t["boost"]["GA"]["each"]) - t["boost"]["IG"]["each"], 1 / 3), .01)
    t["best_random_beats_GA_in_repeats"] = int(sum(max(q[v, r]["scores"][f"random_k{MAIN}_{i}"]["macro_f1"] for i in range(CFG["random_subsets"][str(MAIN)])) > g[v, r]["GA"]["macro_f1"] for r in R))
    res["run_to_run"][v] = {s: {"score_sd": float(np.sqrt(np.mean([np.var([q[v, r]["scores"][f"{s}_k{MAIN}_d{d}"]["macro_f1"] for d in range(3)], ddof=1) for r in R]))),
                                "overlap": float(np.mean([jaccard(q[v, r]["scores"][f"{s}_k{MAIN}_d{a}"]["columns"], q[v, r]["scores"][f"{s}_k{MAIN}_d{b}"]["columns"]) for r in R for a, b in combinations(range(3), 2)]))} for s in ("IG", "RF")}
    res["chosen_all_five"][v] = {s: [names[c] for c in sorted(set.intersection(*map(set, sets[s, MAIN, v])))] for s in ("IG", "RF", "GA")}
    res["swapped"][v] = {s: {"own": t[f"{s}_k{MAIN}"]["mean"], "other_versions_features": mean(v, lambda r: g[v, r][f"{s}_swapped"])["mean"],
                             "each_difference": [round(g[v, r][f"{s}_swapped"]["macro_f1"] - (g[v, r]["GA"] if s == "GA" else q[v, r]["scores"][f"{s}_k{MAIN}_d0"])["macro_f1"], 5) for r in R]} for s in ("IG", "RF", "GA")}
verdicts(res["T4"])
rank = lambda v, r, s: q[v, r]["rankings"][f"{s}_d0"]
for s in ("IG", "RF"):
    c = lambda a, b: float(spearmanr(a, b).statistic)
    res["rank_correlation"][s] = {**{f"within_{v}": float(np.mean([c(rank(v, i, s), rank(v, j, s)) for i, j in combinations(R, 2)])) for v in V},
                                  "between": float(np.mean([c(rank("O17L", i, s), rank("R17", j, s)) for i in R for j in R if i != j]))}
(OUT / "analysis.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
print(json.dumps({k: res[k] for k in ("T3", "T4", "stability", "rank_correlation", "run_to_run", "swapped")}, indent=None).replace('}, {', '},\n{').replace(']}}, "', ']}},\n"'))
for v in V:
    print(v, {k: [round(x["mean"], 4), round(x["sd"], 4)] for k, x in res["scores"][v].items() if isinstance(x, dict) and "sd" in x and "nine" not in k}, res["scores"][v]["best_random_beats_GA_in_repeats"])
