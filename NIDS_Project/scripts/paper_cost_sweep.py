"""Expected-cost example and 729-point sensitivity sweep (IJSSE survey, Section 7.2, Figure 1).

Usage:  python paper_cost_sweep.py [output folder]

Two hypothetical classifiers on 10,000 flows (9,500 benign, 490 PortScan, 10 Infiltration):
  M_A: 95 false alarms, misses no probe, misses every infiltration.
  M_B: 143 false alarms, misses 20% of probes and 10% of infiltrations.
Expected cost per flow (false alarm costs 1, correct decision 0):
  E = (1 - pi_P - pi_I) * FPR + pi_P * miss_P * rho_P + pi_I * miss_I * rho_I
Break-even infiltration prior (Eq. 5):
  pi_I* = (dm_P * pi_P * rho_P + (1 - pi_P) * dFPR) / (dm_I * rho_I + dFPR)
"""
import csv, json, sys
from pathlib import Path
import numpy as np

A = dict(fpr=95 / 9500, miss_p=0.0, miss_i=1.0)
B = dict(fpr=143 / 9500, miss_p=0.2, miss_i=0.1)


def cost(m, pi_p, pi_i, rho_p, rho_i):
    return (1 - pi_p - pi_i) * m["fpr"] + pi_p * m["miss_p"] * rho_p + pi_i * m["miss_i"] * rho_i


def breakeven(pi_p, rho_p, rho_i):
    d_fpr = B["fpr"] - A["fpr"]; dm_p = B["miss_p"] - A["miss_p"]; dm_i = A["miss_i"] - B["miss_i"]
    return (dm_p * pi_p * rho_p + (1 - pi_p) * d_fpr) / (dm_i * rho_i + d_fpr)


def main(out):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    res = {}
    # sample-mix example (counts on 10,000 flows)
    res["accuracy_A"] = (9405 + 490 + 0) / 10000
    res["accuracy_B"] = (9357 + 392 + 9) / 10000
    res["sample_cost_A"] = 95 * 1 + 0 * 10 + 10 * 10000
    res["sample_cost_B"] = 143 * 1 + 98 * 10 + 1 * 10000
    res["per_flow_cost_A"] = cost(A, 1e-4, 1e-6, 10, 1e4)
    res["per_flow_cost_B"] = cost(B, 1e-4, 1e-6, 10, 1e4)
    # sweep
    pps, pis = np.logspace(-6, -2, 9), np.logspace(-8, -4, 9)
    rows, share = [], {}
    for rho_i in (1e4, 3e4, 1e5):
        cheaper = 0
        for rho_p in (10, 30, 100):
            for pp in pps:
                for pi in pis:
                    ca, cb = cost(A, pp, pi, rho_p, rho_i), cost(B, pp, pi, rho_p, rho_i)
                    rows.append(dict(pi_probe=pp, pi_infil=pi, rho_probe=rho_p, rho_infil=rho_i,
                                     cost_A=ca, cost_B=cb, B_cheaper=int(cb < ca)))
                    cheaper += cb < ca
        share[str(int(rho_i))] = round(100 * cheaper / 243, 1)
    res["grid_points"] = len(rows)
    res["share_B_cheaper_pct"] = round(100 * sum(r["B_cheaper"] for r in rows) / len(rows), 1)
    res["share_B_cheaper_by_rho_infil_pct"] = share
    res["breakeven_pi_infil"] = {str(int(ri)): breakeven(1e-4, 10, ri) for ri in (1e4, 3e4, 1e5)}
    res["example_prior_over_breakeven"] = 1e-6 / breakeven(1e-4, 10, 1e4)
    # Eq. 5 agrees with the direct cost comparison
    pi_star = breakeven(1e-4, 10, 1e4)
    res["eq5_check_costs_equal_at_breakeven"] = abs(cost(A, 1e-4, pi_star, 10, 1e4) - cost(B, 1e-4, pi_star, 10, 1e4)) < 1e-12
    with open(out / "paper_cost_sweep.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    (out / "paper_cost_sweep.json").write_text(json.dumps(res, indent=2))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
