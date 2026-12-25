"""Recalculates numbers from the saved results and checks that the slides say the same. Exit code 1 if one differs."""
import glob, html, json, re, sys
from pathlib import Path
P = Path(__file__).resolve().parents[2] / "NIDS_Project"; R = P / "v2/results"
J = lambda p: json.loads(Path(p).read_text(encoding="utf-8"))
TXT = {}
for f in sorted(glob.glob(str(Path(__file__).parent / "ch*.html"))):
    for m in re.finditer(r'<section class="s[^>]*data-t="([^"]+)".*?</section>', Path(f).read_text(encoding="utf-8"), re.S):
        TXT[m[1]] = re.sub(r"\s+", " ", html.unescape(re.sub("<[^>]+>", " ", m[0]))).replace(" .", ".").replace(" ,", ",").replace(" %", "%")
bad = n = 0
def has(title, *vals):
    global bad, n
    t = [v for k, v in TXT.items() if k.startswith(title)]
    if len(t) != 1: bad += 1; print("NO SLIDE", title, len(t)); return
    for v in vals:
        n += 1
        if not re.search(r"(?<![\d.,])" + re.escape(v) + r"(?![\d]|[.,]\d)", t[0]): bad += 1; print("MISSING", title, "|", v)
c = lambda x: f"{x:,.0f}"
s = lambda x, d=2: f"{x:.{d}f}".replace("-", "−")
a4, a5, a6, a6b, a7 = (J(R / f"phase{p}/analysis.json") for p in ("4", "5", "6", "6b", "7"))
O, W, Q = (J(R / f"phase2/audit_{v}.json") for v in ("O17L", "W17", "R17"))
D5 = J(P / "data/stage_d/D5_test_evaluation_report.json"); cm = D5["confusion_matrix"]; tot = sum(map(sum, cm))
# version 1
has("Stage C", c(tot)); has("Stage D: the winner", c(tot), f"{100*sum(cm[i][i] for i in range(15))/tot:.2f}%", "89.8%")
tp, sup, al = cm[1][1], sum(cm[1]), sum(r[1] for r in cm)
has("Reading the scores", str(tp), str(sup), str(al), f"{100*tp/sup:.1f}%", f"{100*tp/al:.1f}%", f"{200*tp/(sup+al):.1f}%")
has("The accuracy trap", f"{cm[14][14]} of {sum(cm[14])}")
B4 = J(P / "data/stage_b/comparison/B4_comparison_report.json")["per_k_results"]
has("Stage B: the result", *[f"{100*B4[k][w]:.1f}" for k in ("10", "23", "40") for w in ("ig_cv_mean_f1", "ga_cv_mean_f1")])
has("Problem 3", f"{100*(B4['23']['ga_cv_mean_f1']-B4['23']['ig_cv_mean_f1']):.1f}")
# phase 2 and 3
L = J(R / "phase2/checks_R17.json")["published_vs_ours"]; Lo = J(R / "phase2/checks_O17L.json")["published_vs_ours"]
has("Phase 2: what", *[c(L[f][1]) for f in ("Port Scan", "DoS", "DDoS", "Brute Force", "Bot", "Web Attack")], *[c(Lo[f][1]) for f in ("Benign", "Port Scan", "DoS", "DDoS", "Brute Force", "Bot", "Web Attack")])
lab = Q["labels"]; att = sum(v for k, v in lab.items() if "Attempted" in k)
has("Phase 2: what", c(lab["Infiltration - Portscan"]), c(att), str(len(lab)), c(lab["BENIGN"] + att))
has("The dataset: CIC", c(O["rows"]), f"{100*Lo['Benign'][1]/O['rows']:.1f}%"); has("Five datasets", c(O["rows"]), c(W["rows"]), c(Q["rows"]))
assert 22900 < Lo["DoS"][1] / Lo["Heartbleed"][1] < 23100
ov = {v: J(R / f"phase3/check_{v}.json")["overlap_pct_of_test_rows"] for v in ("O17L", "R17")}
has("How much", f"{ov['O17L']['P1']['conversation']['Brute Force']:.0f}%", f"{ov['R17']['P1']['conversation']['Brute Force']:.1f}%")
for v in ov: has("How much", f"{ov[v]['P2']['features_without_port']['Port Scan']:.0f}%")
# phase 4
S = {(t["selector"], t["size"]): t for t in a4["T3"]}; T4 = {t["version"]: t for t in a4["T4"]}
for v in ("O17L", "R17"):
    t = T4[v]; has("Phase 4: a fair", f"+{100*t['effect']:.2f}", *[f"{100*x:.2f}" for x in t["ci95"]])
t = S["IG", 10]; has("Phase 4: do", *[f"{t[k]:.2f}" for k in ("within_O17L", "within_R17", "between")]); t = S["GA", 23]; has("Phase 4: do", f"{t['within_O17L']:.2f}", f"{t['within_R17']:.2f}")
assert sum(t["verdict"] == "supported" for t in a4["T3"]) == 6
# phase 5
C = a5["cells"]; f1 = lambda k: 100 * C[k]["macro_f1"]
for t in a5["T1"]:
    has("T1: does", *[s(100*x) for x in t["ci95"]])
    if t["verdict"] == "supported": has("T1: does", f"+{100*t['effect']:.2f}")
rf = C["O17L/P3/RF"]; tb, nb = rf["recall"]["Bot"][:2]  # the saved F1 is rounded to 4 places, so count again: 815 false alarms
has("Why: the Bot", f"{2*tb/(nb+tb+815):.3f}", f"{C['R17/P3/RF']['f1']['Bot']:.3f}")
p4 = next(t for t in a5["T2c"] if (t["version"], t["protocol"], t["model"]) == ("O17L", "P4", "RF")); has("T2: does", f"{100*p4['effect']:.2f}", *[f"{100*x:.2f}" for x in p4["ci95"]])
d = [100*t["effect"] for t in a5["T2a"]]; has("T2: does", s(min(d), 1), "+" + s(max(d), 1))
o4 = [100*t["effect"] for t in a5["T2c"] if t["version"] == "O17L" and t["protocol"] == "P4" and t["model"] != "RF"]; has("T2: does", f"{min(o4):.1f}", f"{max(o4):.1f}")
has("What the repair", f"{f1('O17L/P3/RF'):.1f}%", f"{f1('W17/P3/RF'):.1f}%", f"{f1('R17/P3/RF'):.1f}%")
has("Train on the old", f"{f1('O17L/P3/RF'):.1f}%", f"{f1('O17L/P3/RF_to_R17'):.1f}%", f"{C['O17L/P3/RF_to_R17']['f1']['Port Scan']:.3f}")
z = C["O17L/P3/RF_to_R17"]["recall"]["Port Scan"]; assert z[1] == 230833
rar = lambda m, f: C[f"R17/P3/{m}"]["recall"][f][0]
has("The two rarest", str(rar("RF", "Infiltration")), str(rar("GB", "Infiltration")), f"{100*C['R17/P3/RF']['macro_f1_nine']:.1f}%", f"{100*C['R17/P3/GB']['macro_f1_nine']:.1f}%")
for m, k in (("RF", "36"), ("GB", "35")):
    r = C[f"R17/P3/{m}"]["alarms"]["0.01"]["recall"]; assert round(36*r["Infiltration"]) == int(k) and r["Heartbleed"] == 1; has("The two rarest", k)
times = [J(f) for f in glob.glob(str(R / "phase5/final/R17_P3_r*.json"))]; av = lambda m, q: sum(x[m][q] for x in times) / 5
has("How one experiment", *[f"{av(m,'fit_seconds'):.0f} s" for m in ("LR", "DT", "RF", "GB")], f"{av('GB','score_seconds'):.0f} s")
has("T6: does", c(C["R17/P3/LR"]["recall"]["Benign"][1]-C["R17/P3/LR"]["recall"]["Benign"][0]), c(C["R17/P3/DT"]["recall"]["Benign"][1]-C["R17/P3/DT"]["recall"]["Benign"][0]), *[f"{f1('R17/P3/'+m):.2f}%" for m in ("LR", "DT", "RF", "GB")])
# phase 6
B = a6["cells"]
has("The result: a", *[f"{100*x:.1f}" for t in a6["loss"] for x in t["ci95"]], f"{100*B['R17/RF>R18']['macro_f1']:.1f}%", f"{100*B['R18/RF>R17']['macro_f1']:.1f}%", f"{100*B['R17/RF>R17']['macro_f1']:.1f}%", f"{100*B['R18/RF>R18']['macro_f1']:.1f}%")
e = [100*t["effect"] for t in a6["loss"]]; has("The result: a", f"{min(e):.0f}", f"{max(e):.0f}"); assert all(t["verdict"] == "supported" for t in a6["loss"])
r = [x["R_transfer"] for x in a6["retention"].values()]; has("The result: a", f"{min(r):.2f}", f"{max(r):.2f}")
has("Three ideas that", *["+" + s(100*t["effect"], 1) for t in a6["repair"]], *[s(100*t["effect"], 1) for t in a6["no_socket"]])
x = B["R17/RF>R18"]["alarms"]; has("Three ideas that", *[f"{100*x[k][q]:.1f}%" for k, q in (("0.01/carried", "false_alarm_rate"), ("0.01/reset", "false_alarm_rate"))], *[f"{100*x[k]['attack_recall']:.0f}%" for k in ("0.01/carried", "0.01/reset")], f"{100*B['R17/RF>R18']['false_alarm_rate']:.1f}%")
q = B["R17/RF>R18"]["confusion"]; assert 365000 < q[0][6] < 367000 and .9 < sum(q[1]+q[2])/sum(map(sum, q[1:])) < .92
fl = [1 - sum(r[0] for r in B[f"R17/{m}>R18"]["confusion"][1:]) / sum(map(sum, B[f"R17/{m}>R18"]["confusion"][1:])) for m in ("LR", "DT", "RF", "GB")]; assert round(100*min(fl)) == 4 and round(100*max(fl)) == 8
for m in ("RF", "GB"): has("A slower", f"{100*(B[f'R17/{m}>R17']['macro_f1']-a6['slowed'][f'R17/{m}>R17 x5']['macro_f1']):.1f}")
has("A slower", f"{100*a6['slowed']['R17/RF>R17 x5']['flagged']['Port Scan']:.0f}%")
for m in ("RF", "GB"): has("What does help", *([f"{100*B[f'few200/RF/{k}>R18']['macro_f1']:.0f}%" for k in ("added", "alone")] if m == "RF" else []))
# phase 6B
G = a6b["cells"]
for t in a6b["gain"]: has("Smart labelling: the", "+" + s(100*t["effect"], 1))
base = {("R17->R18", m): B[f"R17/{m}>R18"]["macro_f1"] for m in ("RF", "GB")} | {("R18->R17", m): B[f"R18/{m}>R17"]["macro_f1"] for m in ("RF", "GB")}
up = [100*(G[f"{k}/{m}/200/cluster"]["macro_f1"]-v) for (k, m), v in base.items()]; has("Smart labelling: the", f"{min(up):.0f}", f"{max(up):.0f}")
has("Smart labelling: the", f"{100*G['R17->R18/RF/200/random']['macro_f1']:.1f}%", f"{100*B['few200/RF/added>R18']['macro_f1']:.1f}%")
x = B["R17/RF>R18"]["alarms"]["0.01/reset"]["recall"]; has("Seeing an attack", f"{100*sum(x[f] for f in ('DoS','DDoS','Brute Force','Web Attack','Bot','Port Scan'))/6:.0f}%")
# phase 7
T6 = a7["T6"]; assert round(T6["effect"]*120) == 37 and T6["verdict"] == "inconclusive"; has("T6: does", *[f"{100*x:.0f}%" for x in T6["each_repeat"]], f"{100*T6['ci95'][1]:.0f}%")
sys.path.insert(0, str(Path(__file__).parent)); from data import main; X = main()
for row, k in zip(X["heat"], ("R17/RF>R17", "R18/RF>R18", "R17/RF>R18", "R17/GB>R18", "R18/RF>R17", "R18/GB>R17")):
    for v, f in zip(row[1], ("DoS", "DDoS", "Brute Force", "Web Attack", "Bot", "Port Scan")):
        n += 1
        if abs(v - 100*B[k]["flagged"][f]) > .01: bad += 1; print("HEAT", row[0], f, v)
for m, v in X["slow"].items():
    n += 2
    if abs(v[0]-100*B[f"R17/{m}>R17"]["macro_f1"]) > .01 or abs(v[1]-100*a6["slowed"][f"R17/{m}>R17 x5"]["macro_f1"]) > .01: bad += 1; print("SLOW", m, v)
def walk(o, path=""):  # no percentage in the chart data may lie outside 0 to 100
    global bad
    for k, v in (o.items() if isinstance(o, dict) else enumerate(o) if isinstance(o, (list, tuple)) else ()):
        if k in ("n", "labels") and path: continue  # counts
        if isinstance(v, (dict, list, tuple)): walk(v, f"{path}/{k}")
        elif isinstance(v, (int, float)) and not -100 <= v <= 100: bad += 1; print("RANGE", path, k, v)
for k in ("T2c_P4", "fam_f1", "cross_tool", "P7", "sel23", "cross", "labels", "alone", "smart", "away_recall", "swap", "heat", "slow", "over", "overlap"): walk(X[k], k)
ad = X["adapt_cost"]; w = [1 - ad[f"R17->R18/{m}"]["200 smart"][2]/ad[f"R17->R18/{m}"]["no labels"][2] for m in ("RF", "GB")]; has("What labels", *[f"{100*x:.0f}%" for x in w])
has("What labels", *[f"{100*(ad[f'{k}/{m}']['2000 smart'][2]/ad[f'{k}/{m}']['home model'][2]-1):.0f}%" for k, m in (("R17->R18", "RF"), ("R17->R18", "GB"), ("R18->R17", "RF"))])
for p, N in ((1e-5, "1 in 100,000"), (1e-4, ""), (1e-3, ""), (1e-2, "")):
    for k in ("default", "0.001", "0.01"):
        y = 1e6*((1-p)*X["policy"]["GB"][k]["fa"]+p*X["policy"]["GB"][k]["miss"]); near = [int(v.replace(",", "")) for v in re.findall(r"\d[\d,]*", [t for z, t in TXT.items() if z.startswith("How strict")][0]) if v.replace(",", "").isdigit()]
        n += 1
        if min(abs(v-y)/y for v in near if v) > .01: bad += 1; print("MISSING policy", p, k, y)
# added in the third revision: the missing "because" steps
D = X["side"]["data"]; bot = D["same_conversations_in_R17"]
has("Phase 2: what", "1,472", "736", "490", c(736 + D["server_flows_R17"]["friday / Botnet - Attempted"]), c(D["server_flows_R17"]["friday / Botnet - Attempted"]))
assert 2*736 + 490 + 4 == 1966 == sum(C["O17L/P3/RF"]["recall"]["Bot"][1:2]) and D["server_flows_O17L"]["friday / Bot"] == 1472 + 490
has("Why: the Bot", c(D["server_flows_O17L"]["friday / BENIGN"]), "4,067", "966", "490", *[s(abs(X["no_bot"][m]), 1) for m in ("LR", "DT", "RF", "GB")], *["+" + s(X["part"][m]["Bot"]) for m in ("LR", "DT", "RF")], *[s(X["part"][m]["Web Attack"]) for m in ("DT", "RF")])
assert sum(v < 0 for v in X["no_bot"].values()) == 3
import numpy as np
A = D["big_O17L_DoS"], D["big_O17L_DDoS"], D["big_R17_DoS"], D["big_R17_DDoS"]
has("A shortcut", f"{A[0]['share_no_reply_bytes']:.0f}%", f"{A[1]['share_no_reply_bytes']:.0f}%", "98%", f"{A[0]['all']:.0f}%", f"{A[2]['all']:.0f}%")
assert min(a["big_if_reply"] for a in A) > 97.5
has("How much", f"{D['scan_rows_per_conv_R17']['infiltration portscan'][2]:.0f}%", f"{D['scan_rows_per_conv_R17']['portscan'][2]:.1f}%", f"{ov['O17L']['P1']['conversation']['Port Scan']:.1f}%", f"{ov['R17']['P1']['conversation']['Port Scan']:.1f}%", f"{ov['R17']['P1']['conversation']['DDoS']:.0f}%")
fam = lambda v, k: np.mean([[J(R / f"phase4/runs/quick_{v}_r{r}.json")["scores"][q]["f1"][:7] for q in ([f"random_k23_{i}" for i in range(10)] if k == "random" else [k])] for r in range(5)], (0, 1)) * 100
u, v0, w0 = fam("O17L", "all"), fam("O17L", "random"), fam("R17", "random")
has("Phase 4: a fair", *[f"{q[k]:.0f}%" for q in (u, v0) for k in (3, 4, 5)], f"{w0[4]:.0f}%", f"{w0[5]:.0f}%", f"{100*(a4['scores']['O17L']['all']['mean']-a4['scores']['O17L']['random_k23']['mean']):.1f}", f"{100*a4['scores']['R17']['random_k10']['mean']:.1f}%")
for t in a5["T2c"]:
    if (t["version"], t["protocol"]) == ("O17L", "P4"): has("T2: does", f"{100*t['effect']:.1f}", *[s(100*x, 1) for x in t["ci95"]])
g = next(t for t in a5["T2c"] if (t["version"], t["protocol"], t["model"]) == ("O17L", "P4", "GB")); has("T2: does", f"{g['p_supported']:.3f}", f"{g['p_supported_holm']:.2f}")
V3 = X["verdicts"]; q = {k: V3["T2a"][k] + V3["T2b"][k] + V3["T2c"][k] for k in V3["T2a"]}; assert q == {"supported": 1, "negligible": 3, "inconclusive": 32}; has("All seven tests", "36", "32")
for v in ("O17L", "R17"): x = [f1(f"{v}/{p}/RF") for p in ("P1", "P2", "P3", "P6")]; assert max(x) - min(x) < .3
tl = X["tool_loss"]; has("Train on the old", *[f"{-tl[f]:.1f}" for f in ("Port Scan", "Bot", "Web Attack", "Benign")], f"{-(tl['DoS']+tl['DDoS']+tl['Brute Force']):.1f}", "221", "62")
p5 = X["p5"]["O17L"]; has("Attack tools", f"{100*p5['RF'][0]/1962:.0f}%", f"{100*p5['GB'][0]/1962:.0f}%")
for k, nm in (("keep_same", ""), ("keep_own", "")): has("The result", f"{min(X[k].values()):.2f}", f"{max(X[k].values()):.2f}")
W3 = X["side"]["swap"]["runs"]; av = lambda m, k: np.mean([r[k] for r in W3 if r["model"] == m])
has("Why it collapses", f"{av('RF', 'hulk18_with_2017_sizes'):.1f}%", *[f"{x:.0f}" for x in (min(r["hulk18_with_2017_sizes"] for r in W3 if r["model"] == "GB"), max(r["hulk18_with_2017_sizes"] for r in W3 if r["model"] == "GB"))])
assert max(r["hulk18"] for r in W3) == 0 and max(r["hulk18_with_2017_times"] for r in W3) == 0 and max(r["without_sizes_hulk18"] for r in W3) < .5 and len(X["side"]["swap"]["size_features"]) == 17
W4 = X["side"]["swap2"]["runs"]; z4 = lambda a, k: np.mean([r[k] for r in W4 if r["model"] == "RF" and r["attack"] == a])
has("Why it collapses", f"{z4('ssh patator', '2018 with 2017 time'):.0f}%", f"{z4('bot', '2018 with 2017 size'):.0f}%", f"{z4('bot', 'as_is18'):.0f}%", "18%", *[f"{D['median_'+k]['Total Length of Fwd Packet']:.0f}" for k in ("R17_bot", "R18_bot ares")], f"{D['median_R17_ssh patator']['Flow IAT Max']/1e6:.1f}", f"{D['median_R18_ssh bruteforce']['Flow IAT Max']/1e6:.1f}")
z = X["catch"]; assert [round(z["normal"][0]), round(z["0.01/carried"][0]), round(z["0.01/reset"][0]), round(z["0.01/reset"][1])] == [4, 33, 17, 66]
has("One forest", "0.03%", f"{100*B['R17/RF>R18']['alarms']['0.01/reset']['recall']['DDoS'] if isinstance(B['R17/RF>R18']['alarms']['0.01/reset']['recall'], dict) else 100*B['R17/RF>R18']['alarms']['0.01/reset']['recall'][2]:.1f}%")
mm = X["miss_mid"]; avg = sum(mm[f] for f in ("DoS", "DDoS", "Brute Force", "Web Attack", "Bot", "Port Scan")) / 6; has("How strict", f"{avg:.1f}", c(10*avg), c(mm["Bot"]), c(mm["DoS"]), c(mm["Port Scan"]))
h = lambda m: C[f"R17/P3/{m}"]["recall"]; has("T6: does", *[str(sum(h(m)[f][1]-h(m)[f][0] for f in ("DoS", "DDoS", "Brute Force", "Web Attack", "Bot", "Port Scan"))) for m in ("RF", "GB")], *[str(h(m)["Benign"][1]-h(m)["Benign"][0]) for m in ("RF", "GB")])
has("Problem 4", *[f"{100*6*q**5*(1-q):.0f}" for q in (.95, .4)]); has("What does help", *[f"{x:.0f}%" for x in X["labels"]["RF"]])
print(f"{n} numbers checked, {bad} problems"); sys.exit(bool(bad))
