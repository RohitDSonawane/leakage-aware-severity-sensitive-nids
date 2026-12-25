"""Two counting rules beside the model, per source, target and clock minute (of the flow's end):
more than 20 different ports, or more than 20 flows to the login ports 21 and 22. Limits are fixed.

python rules.py     the one fair test, on the complete 2018 traffic -> results/phase8/rules.json
"""
import time

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

from base import CFG, FAMILIES, RES, V2, save

R = CFG["rules"]
LOGIN = np.array(R["login_ports"])


class Rules:
    """Live version: add() returns the names of the rules that this flow triggers for the first time in its minute."""

    def __init__(self):
        self.ports, self.logins, self.minute = {}, {}, None

    def add(self, src, dst, port, t):
        """Flows must come in time order; a new minute starts from zero."""
        if t // 60 != self.minute:
            self.ports, self.logins, self.minute = {}, {}, t // 60
        k, out = (src, dst), []
        p = self.ports.setdefault(k, set())
        if port not in p:
            p.add(port)
            if len(p) == R["ports_per_minute"] + 1:
                out.append("many ports")
        if port in R["login_ports"]:
            self.logins[k] = self.logins.get(k, 0) + 1
            if self.logins[k] == R["logins_per_minute"] + 1:
                out.append("many logins")
        return out


def minutes(src, dst, port, minute):
    """Batch version: one row per source, target and minute, with both counts. src, dst: whole numbers."""
    if not len(src):
        return np.zeros(0, int), {k: np.zeros(0, int) for k in ("ports", "logins", "login_minute")}
    a, b, m = (np.asarray(v, np.int64) - np.min(v) for v in (src, dst, minute))
    key = pd.factorize((a * (b.max() + 1) + b) * (m.max() + 1) + m)[0]
    n = key.max() + 1
    pair = np.unique(key.astype(np.int64) * 65536 + port)
    return key, {"ports": np.bincount(pair // 65536, minlength=n), "logins": np.bincount(key[np.isin(port, LOGIN)], minlength=n), "login_minute": np.bincount(key[np.isin(port, LOGIN)], minlength=n) > 0}


def codes(family):
    """A category column as family numbers 0 to 8."""
    return np.array([FAMILIES.index(f) for f in family.cat.categories], np.int8)[family.cat.codes]


def evaluate(src, dst, port, minute, family):
    """An attack minute holds at least one flow of the attack the rule is meant for; a normal minute holds no attack at all."""
    key, c = minutes(src, dst, port, minute)
    n, out = len(c["ports"]), {}
    has = {f: np.bincount(key[family == FAMILIES.index(f)], minlength=n) > 0 for f in ("Port Scan", "Brute Force")}
    normal = np.bincount(key[family != 0], minlength=n) == 0
    for name, f, hit, scope in (("many ports", "Port Scan", c["ports"] > R["ports_per_minute"], np.ones(n, bool)), ("many logins", "Brute Force", c["logins"] > R["logins_per_minute"], c["login_minute"])):
        other = ~normal & ~has[f] & scope
        out[name] = {"attack_minutes": int(has[f].sum()), "caught": int((hit & has[f]).sum()), "normal_minutes": int((normal & scope).sum()), "flagged": int((hit & normal & scope).sum()),
                     "other_attack_minutes": int(other.sum()), "other_attack_flagged": int((hit & other).sum())}
    return out


def main():
    t, days, total = time.time(), {}, {}
    for p in sorted((V2 / "data/splits/R18").glob("*.parquet")):
        d = pq.read_table(p, columns=["src", "dst", "dport", "start", "duration", "family"], read_dictionary=["src", "dst", "family"]).to_pandas()
        minute = (d["start"].to_numpy().astype("datetime64[us]").astype(np.int64) / 1e6 + np.maximum(d["duration"].to_numpy(), 0)) // 60
        r = evaluate(d["src"].cat.codes, d["dst"].cat.codes, d["dport"].to_numpy(np.int64), minute.astype(np.int64), codes(d["family"]))
        days[p.stem] = {"flows": len(d), **r}
        for k, v in r.items():
            total[k] = {q: total.get(k, {}).get(q, 0) + n for q, n in v.items()}
        print(p.stem, r, round(time.time() - t), "s", flush=True)
        del d
    save(RES / "rules.json", {"traffic": "complete 2018 traffic, 63,195,145 flows", "limits": R, "limits_changed_after_seeing_this": False, "unit": "one source, one target, one clock minute of the flow's end, as in the 2017 trial of the design",
                              "flows": sum(d["flows"] for d in days.values()), "total": total, "days": days}, 1)
    print("total", total)


if __name__ == "__main__":
    main()
