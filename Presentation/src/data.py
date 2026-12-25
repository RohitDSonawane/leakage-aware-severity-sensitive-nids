"""Collect every charted number from the saved result files (no numbers typed by hand)."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
P, V2 = ROOT / "NIDS_Project", ROOT / "NIDS_Project/v2"
J = lambda p: json.loads(Path(p).read_text(encoding="utf-8"))
M = ("LR", "DT", "RF", "GB")
F = ["Benign", "DoS", "DDoS", "Brute Force", "Web Attack", "Bot", "Port Scan", "Infiltration", "Heartbleed"]


def main():
    sys.path.insert(0, str(V2 / "src/severity"))
    import cost as c
    a4, a5, a6, a6b, a7 = [J(V2 / f"results/phase{k}/analysis.json") for k in ("4", "5", "6", "6b", "7")]
    ch, d5 = J(V2 / "results/phase6b/choice.json"), J(P / "data/stage_d/D5_test_evaluation_report.json")
    r = lambda x, n=5: round(100 * x, n)
    f5 = lambda k: r(a5["cells"][k]["macro_f1"])
    out = {"d5_keys": list(d5)}
    per = next(v for k, v in d5.items() if "per_class" in k.lower() or "class" in k.lower() and isinstance(v, (dict, list)))
    out["v1_classes"] = per
    b4 = J(P / "data/stage_b/comparison/B4_comparison_report.json")["per_k_results"]
    out["v1_sel"] = {k: [r(x["ig_cv_mean_f1"]), r(x["ga_cv_mean_f1"])] for k, x in b4.items()}
    out["families"] = {v: {f: a5["cells"][f"{v}/P3/RF"]["recall"][f][1] for f in F} for v in ("O17L", "R17")}
    out["families"]["R18"] = {f: round(sum(row)) for f, row in zip(F, a6["cells"]["R18/RF>R18"]["confusion"])}
    out["T1"] = [{"m": t["model"], "o": f5(f"O17L/P3/{t['model']}"), "r": f5(f"R17/P3/{t['model']}"), "e": r(t["effect"], 2), "ci": [r(x, 2) for x in t["ci95"]], "v": t["verdict"]} for t in a5["T1"]]
    out["splits"] = {v: {p: {m: f5(f"{v}/{p}/{m}") for m in M} for p in ("P1", "P2", "P3", "P6", "P4")} for v in ("O17L", "R17")}
    out["T2c_P4"] = [{"v": t["version"], "m": t["model"], "e": r(t["effect"], 2), "ci": [r(x, 2) for x in t["ci95"]], "verdict": t["verdict"]} for t in a5["T2c"] if t["protocol"] == "P4"]
    out["fam_f1"] = {v: {m: a5["cells"][f"{v}/P3/{m}"]["f1"] for m in M} for v in ("O17L", "R17")}
    out["cross_tool"] = {m: f5(f"O17L/P3/{m}_to_R17") for m in M}
    out["imb"] = {v: {f"{m}_{t}": round(f5(f"{v}/P3/{m}_{t}") - f5(f"{v}/P3/{m}"), 2) for m in ("LR", "RF", "GB") for t in ("weights", "smote")} for v in ("O17L", "R17")}
    out["no_socket"] = {v: {m: round(f5(f"{v}/P3/{m}_no_socket") - f5(f"{v}/P3/{m}"), 2) for m in ("RF", "GB")} for v in ("O17L", "R17")}
    out["P7"] = {m: [dict(tool=x["tool"], n=x["tool_flows"], normal=r(x["flagged_as_attack"] / x["tool_flows"], 1), at1=r(x["flagged_at_alarm_rate"]["0.01"] / x["tool_flows"], 1)) for x in (a5["extras"]["R17_P7"][f"{m}_{i}"] for i in range(6))] for m in ("RF", "GB")}
    k23 = ["all", "GA_k23", "IG_k23", "RF_k23", "random_k23"]
    out["sel23"] = {v: {k: r(a4["scores"][v][k]["mean"]) for k in k23} for v in ("O17L", "R17")}
    out["T3"] = [{k: (round(x[k], 3) if isinstance(x[k], float) else x[k]) for k in ("selector", "size", "within_O17L", "within_R17", "between", "effect", "verdict")} for x in a4["T3"]]
    out["T4"] = [{"v": x["version"], "c": x["comparison"], "e": r(x["effect"], 2), "ci": [r(q, 2) for q in x["ci95"]], "verdict": x.get("verdict")} for x in a4["T4"]]
    out["stability"] = {k: {v: round(q, 2) for v, q in s.items()} for k, s in a4["stability"].items()}
    out["cross"] = {f"{a}>{b}": {m: r(a6["cells"][f"{a}/{m}>{b}"]["macro_f1"]) for m in M} for a in ("R17", "R18", "O17L") for b in ("R17", "R18")}
    out["loss"] = [{"t": x["test"], "m": x["model"], "e": r(x["effect"], 1), "ci": [r(q, 1) for q in x["ci95"]], "v": x["verdict"]} for x in a6["loss"]]
    out["labels"] = {m: [out["cross"]["R17>R18"][m]] + [r(a6["cells"][f"few{n}/{m}/added>R18"]["macro_f1"]) for n in (200, 2000, 10000)] for m in ("RF", "GB")}
    out["alone"] = {m: [r(a6["cells"][f"few{n}/{m}/alone>R18"]["macro_f1"]) for n in (200, 2000, 10000)] for m in ("RF", "GB")}
    out["smart"] = {k: ({q: r(z, 1) for q, z in v.items()} if "no_labels" in v else {"f1": r(v["macro_f1"], 1), "recall": r(v["alarm_1pct"]["family_recall"], 1), "fa": r(v["alarm_1pct"]["false_alarm_rate"], 2), "labels": v["labels"]}) for k, v in a6b["cells"].items()}
    out["smart_gain"] = [{**g, "effect": r(g["effect"], 1), "ci95": [r(x, 1) for x in g["ci95"]]} for g in a6b["gain"]]
    out["dev"] = {k: v["mean"] for k, v in ch.items()}
    lv = a7["alarm_levels"]
    out["away_recall"] = {f"{a}>{b}": {m: r(lv[f"{a}->{b}/{m}"]["0.01"]["family_recall"], 1) for m in ("RF", "GB")} for a, b in (("R17", "R18"), ("R18", "R17"))}
    s7 = a7["settings"]
    out["swap"] = {k: r(v["swap_share"]["severity/macro_f1"], 1) for k, v in s7.items()}
    out["cost_home"] = {m: [round(row[2]) for row in s7["R17 P3"]["cost_per_million_flows"][m]] for m in M}
    out["adapt_cost"] = a7["adaptation"]
    # one straight line per alarm policy: cost(rate) = (1 - rate) x false alarms + rate x mean cost of a missed attack
    out["policy"] = {}
    for m in ("RF", "GB"):
        row, miss = lv[f"R17 P3/{m}"], c.miss_costs(.5)
        out["policy"][m] = {k: {"fa": row[k]["false_alarm_rate"], "rec": row[k]["family_recall"],
                                "miss": (row[k]["cost_per_million"][3][2] / 1e6 - .99 * row[k]["false_alarm_rate"]) / .01, "saved": row[k]["cost_per_million"]} for k in ("default", "0.001", "0.01")}
    out["never"] = float(miss[c.ATT].mean())
    out["T6"] = {k: (v if not isinstance(v, list) else v) for k, v in a7["T6"].items()}
    out["over"] = [J(V2 / f"results/phase2/audit_{v}.json")["max_packet_payload_over_1514_pct"] for v in ("O17L", "R17")]
    out["overlap"] = {v: J(V2 / f"results/phase3/check_{v}.json")["overlap_pct_of_test_rows"]["P1"]["conversation"] for v in ("O17L", "R17")}
    B = J(V2 / "results/phase6/analysis.json")
    out["heat"] = [[n, [r(B["cells"][k]["flagged"][f]) for f in ("DoS", "DDoS", "Brute Force", "Web Attack", "Bot", "Port Scan")]] for n, k in (("2017 at home, RF", "R17/RF>R17"), ("2018 at home, RF", "R18/RF>R18"), ("2017 to 2018, RF", "R17/RF>R18"), ("2017 to 2018, GB", "R17/GB>R18"), ("2018 to 2017, RF", "R18/RF>R17"), ("2018 to 2017, GB", "R18/GB>R17"))]
    out["slow"] = {m: [r(B["cells"][f"R17/{m}>R17"]["macro_f1"]), r(B["slowed"][f"R17/{m}>R17 x5"]["macro_f1"])] for m in ("RF", "GB")}
    side = {k: J(Path(__file__).parent / f"side_{k}.json") for k in ("data", "swap", "swap2", "hist") if (Path(__file__).parent / f"side_{k}.json").exists()}
    out["side"] = side
    X5 = lambda k: a5["cells"][k]
    seven = F[:7]
    out["no_bot"] = {m: r(sum(X5(f"R17/P3/{m}")["f1"][f] - X5(f"O17L/P3/{m}")["f1"][f] for f in seven if f != "Bot") / 6, 2) for m in M}
    out["part"] = {m: {f: r((X5(f"R17/P3/{m}")["f1"][f] - X5(f"O17L/P3/{m}")["f1"][f]) / 7, 2) for f in seven} for m in M}
    out["tool_loss"] = {f: r((X5("O17L/P3/RF_to_R17")["f1"][f] - X5("O17L/P3/RF")["f1"][f]) / 7, 2) for f in seven}
    cr = out["cross"]
    out["keep_same"] = {f"{a}>{b}/{m}": round(cr[f"{a}>{b}"][m] / cr[f"{b}>{b}"][m], 3) for a, b in (("R17", "R18"), ("R18", "R17")) for m in M}
    out["keep_own"] = {f"{a}>{b}/{m}": round(cr[f"{a}>{b}"][m] / cr[f"{a}>{a}"][m], 3) for a, b in (("R17", "R18"), ("R18", "R17")) for m in M}
    six, w = F[1:7], a6["cells"]["R17/RF>R18"]
    n18 = {f: sum(row) for f, row in zip(F, w["confusion"])}
    out["catch"] = {"normal": [r(sum(w["flagged"][f] * n18[f] for f in F[1:]) / sum(n18[f] for f in F[1:]), 2), r(sum(w["flagged"][f] for f in six) / 6, 1), r(w["false_alarm_rate"], 2)]}
    for k, v in w["alarms"].items():
        q = v["recall"]
        q = q if isinstance(q, dict) else dict(zip(F, q))
        out["catch"][k] = [r(v["attack_recall"], 2), r(sum(q[f] for f in six) / 6, 1), r(v["false_alarm_rate"], 2)]
    out["p5"] = {v: {m: [sum(sum(a5["extras"][f"{v}_P5"][f"{m}_{i}"]["confusion"][5][1:]) for i in range(5)), sum(sum(a5["extras"][f"{v}_P5"][f"{m}_{i}"]["confusion"][5]) for i in range(5))] for m in ("RF", "GB")} for v in ("O17L", "R17")}
    out["miss_mid"] = {f: float(x) for f, x in zip(F, miss)}
    out["verdicts"] = {t: {v: sum(x["verdict"] == v for x in a5[t]) for v in ("supported", "negligible", "inconclusive")} for t in ("T1", "T2a", "T2b", "T2c", "T5")}
    return out


if __name__ == "__main__":
    print(json.dumps(main(), indent=None)[:14000])
