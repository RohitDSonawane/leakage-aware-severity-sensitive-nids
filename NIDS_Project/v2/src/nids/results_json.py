"""Builds the content of site/data/results.json from saved result files only. No model, no data rows.

Used by: python export_site.py results
"""
import numpy as np

from base import CFG, FAMILIES, ROOT, SCORED, SIX, V2, load, macro_f1, presentation

LEVELS = CFG["false_alarm_levels"]
WAS = {"demo": {"home_2017": 98.6, "home_2018": 14.8, "labels200_2018": 78.9, "labels2000_2018": 82.5},   # figures already reported
       "all5": {"home_2017": 98.8, "home_2018": 28.3, "labels200_2018": 78.7, "labels2000_2018": 82.3}}
pct = lambda x: 100 * float(x)


def share(a, n):
    return pct(a / n) if n else None


def alarm(entries, how):
    """Adds up the saved alarm counts of one or more repeats."""
    if entries is None:
        return None
    c, n = (np.sum([e[k] for e in entries], 0) for k in ("caught", "flows"))
    return {"recall_avg": pct(np.mean(c[SIX] / n[SIX])), "false_alarms": pct(c[0] / n[0]), "recall": {FAMILIES[i]: share(c[i], n[i]) for i in range(1, 9)}, "level_set_on": how}


def entry(cms, alarms):
    cm = np.sum(cms, 0)
    n, hit = cm.sum(1), cm.sum(1) - cm[:, 0]
    return {"macro_f1": pct(macro_f1(cm)), "recall": {FAMILIES[i]: share(hit[i], n[i]) for i in range(1, 9)}, "recall_avg": pct(np.mean(hit[SIX] / n[SIX])),
            "false_alarms": pct(hit[0] / n[0]), "flows": {f: float(round(v)) for f, v in zip(FAMILIES, n)}, "splits": len(cms), **alarms}


def scenes(repeats):
    p6 = [load(V2 / f"results/phase6/final/r{r}.json")["R17/GB"] for r in repeats]
    p6b = [load(V2 / f"results/phase6b/final/R17_R18_r{r}.json") for r in repeats]
    out = {}
    for name, t in (("home_2017", "R17"), ("home_2018", "R18")):
        a = {key: {k: alarm([d[t]["alarms"][k][how] for d in p6], text) for k in LEVELS}
             for key, how, text in (("alarm", "reset", "the tested network"), ("alarm_carried", "carried", "2017, the home network"))}
        out[name] = entry([np.array(d[t]["confusion"]) for d in p6], a) | {"source": "NIDS_Project/v2/results/phase6/final/r{%s}.json, R17/GB" % ",".join(map(str, repeats))}
    for n in (200, 2000):
        k = f"GB/{n}/cluster"
        a = {"alarm": {"0.01": alarm([d[k]["alarm"] for d in p6b], "the tested network"), "0.001": None}}   # Phase 6B saved the 1% level only
        out[f"labels{n}_2018"] = entry([np.array(d[k]["confusion"]) for d in p6b], a) | {"source": "NIDS_Project/v2/results/phase6b/final/R17_R18_r{%s}.json, %s" % (",".join(map(str, repeats)), k)}
    return out


def verdicts(a4, a5, a6, a7):
    """One line per planned test. `counts` are the saved verdicts of its single comparisons."""
    rows = [("T1", "Does repairing the data change the score?", a5["T1"], "phase5", 0.5, "points"),
            ("T2a", "Does a random split make scores too high?", a5["T2a"], "phase5", 1, "points"),
            ("T2b", "Is that effect larger on the original data?", a5["T2b"], "phase5", 1, "points"),
            ("T2c", "Do other ways of splitting change the score?", a5["T2c"], "phase5", 1, "points"),
            ("T3", "Does repair change which features are chosen?", a4["T3"], "phase4", 0.10, "overlap of two feature lists, 0 to 1"),
            ("T4", "Does the genetic algorithm beat Information Gain on unseen data?", a4["T4"], "phase4", 1, "points"),
            ("T5", "Does repair change how well tricks for rare attacks work?", a5["T5"], "phase5", 1, "points"),
            ("T6", "Does the price of mistakes change which model is best?", [a7["T6"]], "phase7", 10, "% of model pairs that change order"),
            ("T7a", "Is performance lost on another network?", a6["loss"], "phase6", 1, "points"),
            ("T7b", "Does repaired training data travel better?", a6["repair"], "phase6", 1, "points"),
            ("T7c", "Does removing port and window features help?", a6["no_socket"], "phase6", 1, "points"),
            ("T7d", "Do old data help beside a few new labels?", a6["few_labels"], "phase6", 1, "points")]
    out = []
    for k, q, t, p, margin, unit in rows:
        n = {v: sum(x["verdict"] == v for x in t) for v in ("supported", "negligible", "inconclusive")}
        assert sum(n.values()) == len(t)
        e, scale = [x["effect"] for x in t], 1 if k == "T3" else 100
        out.append({"id": k, "question": q, "verdict": "supported" if n["supported"] * 2 > len(t) else "inconclusive", "counts": n, "comparisons": len(t),
                    "effect_min": scale * min(e), "effect_max": scale * max(e), "unit": unit, "margin": margin, "source": f"NIDS_Project/v2/results/{p}/analysis.json"})
    return out


def story():
    P = "NIDS_Project/v2/results/"
    d, (a4, a5, a6, a7) = presentation(), [load(V2 / f"results/phase{k}/analysis.json") for k in (4, 5, 6, 7)]
    d5, e1 = load(ROOT / "NIDS_Project/data/stage_d/D5_test_evaluation_report.json"), load(ROOT / "NIDS_Project/data/stage_e/E1_tier_recall_report.json")
    t, cm = d5["test_performance"], np.array(d5["confusion_matrix"])
    names = [n.replace("\u2013", "-") for n in d5["per_class_performance"]]
    crit = [names.index(n) for n in ("Heartbleed", "Infiltration")]
    worst = names.index(t["worst_class_name"].replace("\u2013", "-"))
    v1 = {"accuracy": pct(t["accuracy"]), "macro_f1": pct(t["macro_f1"]), "test_flows": int(cm.sum()), "right": int(np.trace(cm)), "wrong": int(cm.sum() - np.trace(cm)), "classes": len(names),
          "critical_caught": int(sum(cm[i, i] for i in crit)), "critical_total": int(cm[crit].sum()),
          "worst_class": {"name": names[worst], "caught": int(cm[worst, worst]), "total": int(cm[worst].sum()), "recall": pct(t["worst_class_recall"])},
          "model": "Random Forest, 23 features", "source": "NIDS_Project/data/stage_d/D5_test_evaluation_report.json"}
    assert v1["critical_total"] == 6 and v1["critical_caught"] == 5 and "Critical" in str(e1)
    s, C = d["side"]["data"], a5["cells"]
    bot = {"server_flows_original": {"called_benign": s["server_flows_O17L"]["friday / BENIGN"], "called_bot": s["server_flows_O17L"]["friday / Bot"]},
           "server_flows_repaired": {"called_bot": s["server_flows_R17"]["friday / Botnet"], "called_bot_attempted": s["server_flows_R17"]["friday / Botnet - Attempted"], "called_benign": s["server_flows_R17"].get("friday / BENIGN", 0)},
           "day": "Friday 7 July 2017", "bot_f1": {m: {"original": pct(C[f"O17L/P3/{m}"]["f1"]["Bot"]), "repaired": pct(C[f"R17/P3/{m}"]["f1"]["Bot"])} for m in ("LR", "DT", "RF", "GB")},
           "unseen_pc": {v: {m: {"caught": x[0], "total": x[1]} for m, x in d["p5"][k].items()} for v, k in (("original", "O17L"), ("repaired", "R17"))},
           "source": "Presentation/src/side_data.json; " + P + "phase5/analysis.json"}
    repair = {"models": [{"model": x["m"], "original": x["o"], "repaired": x["r"], "difference": x["e"], "ci95": x["ci"], "verdict": x["v"]} for x in d["T1"]],
              "flows": {v: d["families"][k] for v, k in (("original_2017", "O17L"), ("repaired_2017", "R17"), ("repaired_2018", "R18"))},
              "without_bot": d["no_bot"], "old_model_on_repaired": d["cross_tool"],
              "splits_gb": {v: {k: d["splits"][c][p]["GB"] for k, p in (("random", "P1"), ("whole_conversations", "P3"), ("later_traffic", "P4"))} for v, c in (("original", "O17L"), ("repaired", "R17"))},
              "source": P + "phase5/analysis.json; " + P + "phase6/analysis.json"}
    gb = a6["cells"]
    transfer = {"scores": {"2017_on_2017": d["cross"]["R17>R17"], "2017_on_2018": d["cross"]["R17>R18"], "2018_on_2018": d["cross"]["R18>R18"], "2018_on_2017": d["cross"]["R18>R17"]},
                "loss": [{"tested_on": {"R17": 2017, "R18": 2018}[x["t"]], "model": x["m"], "points": x["e"], "ci95": x["ci"], "verdict": x["v"]} for x in d["loss"]],
                "gb_each_split": {k: [pct(v) for v in gb[f"R17/GB>{t}"]["each"]] for k, t in (("2017", "R17"), ("2018", "R18"))},
                "typical_flow": {k: {"reply_bytes_2017": s[f"median_R17_{q}"]["Total Length of Bwd Packet"], "reply_bytes_2018": s[f"median_R18_{q}"]["Total Length of Bwd Packet"]} for k, q in (("DoS Hulk", "dos hulk"),)},
                "slowed_5x_at_home": {m: {"normal_speed": x[0], "slowed": x[1]} for m, x in d["slow"].items()}, "source": P + "phase6/analysis.json; Presentation/src/side_data.json"}
    unseen = {"tools": [{"tool": g["tool"], "flows": g["n"], "gb_normal": g["normal"], "gb_at_1pct": g["at1"], "rf_normal": f["normal"], "rf_at_1pct": f["at1"]} for g, f in zip(d["P7"]["GB"], d["P7"]["RF"])],
              "source": P + "phase5/analysis.json"}
    sm = lambda m, n, how: load(V2 / "results/phase6b/analysis.json")["cells"][f"R17->R18/{m}/{n}/{how}"]
    curve = {"labels": [0, 200, 2000, 10000], "random": d["labels"], "without_old_data": {m: [None, *v] for m, v in d["alone"].items()},
             "smart": {m: [d["labels"][m][0], pct(sm(m, 200, "cluster")["macro_f1"]), pct(sm(m, 2000, "cluster")["macro_f1"]), None] for m in ("RF", "GB")},
             "smart_against_random": [{"model": g["model"], "labels": g["labels"], "points": g["effect"], "ci95": g["ci95"]} for g in d["smart_gain"] if g["way"] == "R17->R18"],
             "trained_on_2018": {m: d["cross"]["R18>R18"][m] for m in ("RF", "GB")}, "source": P + "phase6/analysis.json; " + P + "phase6b/analysis.json"}
    sev, home = load(V2 / "configs/severity.json"), a7["alarm_levels"]["R17 P3/GB"]
    names = {"default": "normal", "0.001": "0.001", "0.01": "0.01"}
    cost = {"attack_rates": sev["attack_rates"], "flows_per_day": sev["flows_per_day"], "unit": "cost per million flows; one false alarm costs 1",
            "settings": {n: {"false_alarms": pct(home[k]["false_alarm_rate"]), "recall_avg": pct(home[k]["family_recall"]), "cost": [row[2] for row in home[k]["cost_per_million"]], "alerts_per_day": home[k]["alerts_per_day"],
                             "real_share": [pct(x) for x in home[k]["real_share"]]} for k, n in names.items()},
            "no_detector": [row[2] for row in home["never_alarm"]], "miss_cost": d["miss_mid"],
            "status": a7["status"], "source": P + "phase7/analysis.json; NIDS_Project/v2/configs/severity.json"}
    cost["cheapest"] = [min([*names.values(), "no_detector"], key=lambda n: cost["no_detector"][i] if n == "no_detector" else cost["settings"][n]["cost"][i]) for i in range(len(cost["attack_rates"]))]
    return {"v1": v1, "bot_labels": bot, "repair": repair, "transfer": transfer, "tools_unseen": unseen, "labels_curve": curve, "alarm_cost": cost, "verdicts": verdicts(a4, a5, a6, a7)}


def build():
    out = {"demo": scenes([CFG["split"]]), "all5": scenes(range(5)), "story": story()}
    for part, want in WAS.items():
        for k, v in want.items():
            assert round(out[part][k]["macro_f1"], 1) == v, (part, k, out[part][k]["macro_f1"])
    return out
