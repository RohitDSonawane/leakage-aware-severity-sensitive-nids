"""Phase 7: cost ranking of saved models. Reads saved confusion matrices only. Usage: python analyse7.py"""
import hashlib
import json

import numpy as np

from cost import ATT, FAMILIES, PAIRS, S, V2, accuracy, alarm_matrix, every_mistake, expected, inverse_frequency, macro_f1, matrix, miss_costs, priors, reversed_pair
from stats import jackknife, judge
from scipy.stats import t as student

M, R, WIDEN = ("LR", "DT", "RF", "GB"), range(5), np.sqrt(1 + 5 / 3)
RATES, POS = S["attack_rates"], S["band_positions"]
OUT = V2 / "results/phase7"
load = lambda p: json.loads((V2 / "results" / p).read_text(encoding="utf-8"))


def total(cms, keep=None):
    return sum(cms[r] for r in (R if keep is None else keep))


def grid(cms, rule="severity", bands=None, wrong=None, mix=None, inf=0.0, keep=None):
    """cost[model, rate, position]"""
    t = [total(c, keep) for c in cms]
    own = t[0].sum(1) if mix == "dataset" else None
    out = np.empty((len(t), len(RATES), len(POS)))
    for i, rate in enumerate(RATES):
        p = priors(rate, own, inf)
        for j, s in enumerate(POS):
            c = matrix(miss_costs(s, bands), wrong) if rule == "severity" else every_mistake() if rule == "every" else inverse_frequency(t[0])
            out[:, i, j] = [expected(x, p, c) for x in t]
    return out


def share(cms, ref=macro_f1, keep=None, pairs=PAIRS, **k):
    g, f = grid(cms, keep=keep, **k), [ref(total(c, keep)) for c in cms]
    return float(np.mean([reversed_pair(f, g[:, i, j], a, b) for a, b in pairs for i in range(len(RATES)) for j in range(len(POS))]))


def interval(f):
    e, se, df = jackknife(f, 5)
    h = student.ppf(.975, df) * se * WIDEN
    return e, e - h, e + h


def clear_swaps(cms, pairs=PAIRS, **k):
    n, rows = 0, []
    parts = {None: grid(cms, **k), **{j: grid(cms, keep=[i for i in R if i != j], **k) for j in R}}
    pick = lambda keep: parts[None if keep is None else next(j for j in R if j not in keep)]
    for a, b in pairs:
        s = interval(lambda keep: macro_f1(total(cms[a], keep)) - macro_f1(total(cms[b], keep)))
        for i, rate in enumerate(RATES):
            for j, q in enumerate(POS):
                d = interval(lambda keep: pick(keep)[a, i, j] - pick(keep)[b, i, j])
                if (s[1] > 0 and d[1] > 0) or (s[2] < 0 and d[2] < 0):
                    n += 1
                    rows.append([a, b, rate, q])
    return n / (len(pairs) * len(RATES) * len(POS)), rows


def block(cms, names=M, pairs=PAIRS):
    g = grid(cms)
    f = [macro_f1(total(c)) for c in cms]
    sev = dict(rule="severity")
    out = {"macro_f1": dict(zip(names, np.round(f, 4).tolist())), "accuracy": dict(zip(names, [round(float(accuracy(total(c))), 5) for c in cms])),
           "cost_per_million_flows": {n: (g[k] * 1e6).round(2).tolist() for k, n in enumerate(names)},
           "cheapest": [[names[int(np.argmin(g[:, i, j]))] for j in range(len(POS))] for i in range(len(RATES))],
           "swap_share": {"severity/macro_f1": share(cms, pairs=pairs), "severity/accuracy": share(cms, accuracy, pairs=pairs),
                          **{f"{r}/{n}": share(cms, h, rule=r, pairs=pairs) for r in ("every", "inverse") for n, h in (("macro_f1", macro_f1), ("accuracy", accuracy))},
                          "infiltration/macro_f1": share(cms, inf=S["infiltration_share"], pairs=pairs), "dataset_mix": share(cms, mix="dataset", pairs=pairs),
                          "wrong_family_0": share(cms, wrong=0, pairs=pairs), "wrong_family_10": share(cms, wrong=10, pairs=pairs)},
           "by_pair": {f"{names[a]}-{names[b]}": float(np.mean([[reversed_pair(f, g[:, i, j], a, b) for j in range(len(POS))] for i in range(len(RATES))])) for a, b in pairs},
           "swaps_by_rate": [float(np.mean([reversed_pair(f, g[:, i, j], a, b) for a, b in pairs for j in range(len(POS))])) for i in range(len(RATES))],
           "open_bands": {f"BF={x},Bot={y}": share(cms, bands={"Brute Force": x, "Bot": y}, pairs=pairs) for x in S["open_bands"]["Brute Force"] for y in S["open_bands"]["Bot"]}}
    out["clear_swap_share"], out["clear_swaps"] = clear_swaps(cms, pairs)
    out["with_infiltration_cheapest"] = [[names[int(np.argmin(q[:, i, j]))] for j in range(len(POS))] for q in [grid(cms, inf=S["infiltration_share"])] for i in range(len(RATES))]
    return out


def main():
    p5 = {(v, p): [load(f"phase5/final/{v}_{p}_r{r}.json") for r in R] for v, p in (("R17", "P3"), ("R17", "P4"), ("O17L", "P3"))}
    p6 = [load(f"phase6/final/r{r}.json") for r in R]
    cms = {f"{v} {p}": [[np.array(x[m]["confusion"], float) for x in d] for m in M] for (v, p), d in p5.items()}
    for a, b in (("R17", "R18"), ("R18", "R18"), ("R18", "R17")):
        cms[f"{a}->{b}"] = [[np.array(x[f"{a}/{m}"][b]["confusion"], float) for x in p6] for m in M]
    main_ = cms["R17 P3"]
    e, se, df = jackknife(lambda keep: share(main_, keep=keep), 5)
    t6 = judge(e, se * WIDEN, df, S["margin"])
    t6["verdict"] = "supported" if t6["p_supported"] < .05 and e > S["margin"] else "negligible" if t6["p_negligible"] < .05 else "inconclusive"
    t6["each_repeat"] = [share(main_, keep=[r]) for r in R]
    res = {"status": S["status"], "sha256": {f: hashlib.sha256((V2 / f).read_bytes()).hexdigest() for f in ("configs/severity.json", "reports/Phase7_Design.md", "src/severity/cost.py")},
           "T6": t6, "settings": {k: block(c) for k, c in cms.items()}}

    # Alarm levels: caught or missed only
    lev = {}
    def levels(name, get_cm, get_alarm):
        for m in M:
            base = total(get_cm(m))
            q = {"default": alarm_matrix(np.r_[base[0, 1:].sum(), base.sum(1)[1:] - base[1:, 0]], base.sum(1))}
            for rate in ("0.01", "0.001"):
                a = get_alarm(m, rate)
                q[rate] = alarm_matrix(np.sum([x["caught"] for x in a], 0), np.sum([x["flows"] for x in a], 0))
            row = {}
            for k, c in q.items():
                fa, rec = c[0, 1] / c[0].sum(), float(np.mean([c[i, i] / c[i].sum() for i in ATT]))
                row[k] = {"false_alarm_rate": fa, "family_recall": rec, "cost_per_million": [[round(1e6 * expected(c, priors(r), matrix(miss_costs(s))), 1) for s in POS] for r in RATES],
                          "alerts_per_day": [round(S["flows_per_day"] * (r * rec + (1 - r) * fa)) for r in RATES], "real_share": [r * rec / (r * rec + (1 - r) * fa) if fa or rec else None for r in RATES]}
            row["never_alarm"] = [[round(1e6 * float((priors(r)[1:] * miss_costs(s)[1:]).sum()), 1) for s in POS] for r in RATES]
            lev[f"{name}/{m}"] = row
    levels("R17 P3", lambda m: cms["R17 P3"][M.index(m)], lambda m, r: [x[m]["alarms"][r] for x in p5["R17", "P3"]])
    for a, b in (("R17", "R18"), ("R18", "R17")):
        levels(f"{a}->{b}", lambda m: cms[f"{a}->{b}"][M.index(m)], lambda m, r: [x[f"{a}/{m}"][b]["alarms"][r]["reset"] for x in p6])
    res["alarm_levels"] = lev

    # Before and after adaptation
    res["adaptation"] = {}
    for a, b in (("R17", "R18"), ("R18", "R17")):
        d = [load(f"phase6b/final/{a}_{b}_r{r}.json") for r in R]
        for m in ("RF", "GB"):
            z = lambda q: alarm_matrix(np.sum([x["caught"] for x in q], 0), np.sum([x["flows"] for x in q], 0))
            c = {"no labels": z([x[f"{a}/{m}"][b]["alarms"]["0.01"]["reset"] for x in p6]), **{f"{n} smart": z([x[f"{m}/{n}/cluster"]["alarm"] for x in d]) for n in (200, 2000)},
                 "home model": z([x[f"{b}/{m}"][b]["alarms"]["0.01"]["reset"] for x in p6])}
            res["adaptation"][f"{a}->{b}/{m}"] = {k: [round(1e6 * expected(x, priors(r), matrix(miss_costs(.5)))) for r in RATES] for k, x in c.items()}
    (OUT / "analysis.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    return res


if __name__ == "__main__":
    r = main()
    print("T6", {k: (round(v, 4) if isinstance(v, float) else v) for k, v in r["T6"].items()})
    for k, b in r["settings"].items():
        print("\n##", k)
        for q in ("macro_f1", "accuracy", "swap_share", "by_pair", "swaps_by_rate", "open_bands", "clear_swap_share", "cheapest", "with_infiltration_cheapest"):
            print(q, b[q])
        print("cost low/mid/high severity", {m: [[row[0], row[2], row[4]] for row in v] for m, v in b["cost_per_million_flows"].items()})
    print("\n## levels")
    for k, v in r["alarm_levels"].items():
        for q in ("default", "0.01", "0.001"):
            x = v[q]
            print(k, q, "FA %.5f rec %.4f" % (x["false_alarm_rate"], x["family_recall"]), "mid cost", [c[2] for c in x["cost_per_million"]], "alerts", x["alerts_per_day"], "real", [z and round(float(z), 4) for z in x["real_share"]])
        print(k, "never", [c[2] for c in v["never_alarm"]])
    print("\n## adaptation", *r["adaptation"].items(), sep="\n")
