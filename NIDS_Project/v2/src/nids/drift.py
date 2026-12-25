"""Does the traffic still look like the traffic the model was trained on?

Population Stability Index (PSI) per feature: 10 quantile bins from the reference rows, empty bins count
as 0.0001, "shifted" above 0.25 (a common rule of thumb). No labels are needed for the traffic that is checked.

python drift.py     the check on validation rows of both networks -> results/phase8/drift.json
"""
import numpy as np

from base import CFG, DATA, NAMES, NET, RES, SPLIT, save

D = CFG["drift"]


class Reference:
    def __init__(self, edges, share):
        self.edges, self.share = edges, share

    @classmethod
    def fit(cls, x):
        edges = [np.unique(np.quantile(x[:, j], np.linspace(0, 1, D["bins"] + 1)[1:-1], method="lower")) for j in range(x.shape[1])]
        return cls(edges, cls._shares(edges, x, np.ones(len(x))))

    @staticmethod
    def _shares(edges, x, w):
        """One list per feature: share of the rows in each bin. A value equal to an edge falls below it, so a frequent value keeps its own bin."""
        return [np.bincount(np.searchsorted(e, x[:, j], "left"), weights=w, minlength=len(e) + 1) / w.sum() for j, e in enumerate(edges)]

    def psi(self, x, w=None):
        now = self._shares(self.edges, x, np.ones(len(x)) if w is None else w)
        out = []
        for a, b in zip(self.share, now):
            a, b = np.maximum(a, D["epsilon"]), np.maximum(b, D["epsilon"])
            out.append(((b - a) * np.log(b / a)).sum())
        return np.array(out)

    def check(self, x, w=None):
        v = self.psi(x, w)
        o = np.argsort(-v, kind="stable")[:5]
        n = int((v > D["shifted_above"]).sum())
        return {"flows": len(x), "shifted": n, "of": len(v), "warning": n >= D["warn_at_features"], "largest": [[NAMES[i], round(float(v[i]), 2)] for i in o]}

    def write(self, p):
        np.savez(p, n=[len(e) for e in self.edges], edges=np.concatenate(self.edges), share=np.concatenate(self.share))

    @classmethod
    def read(cls, p):
        with np.load(p) as d:
            at = np.r_[0, np.cumsum(d["n"])]
            e = [d["edges"][a:b] for a, b in zip(at, at[1:])]
            at = np.r_[0, np.cumsum(d["n"] + 1)]
            return cls(e, [d["share"][a:b] for a, b in zip(at, at[1:])])


def main():
    from core6 import validation
    refs = {"2017 training part, normal flows (home model)": "drift_home.npz", "50,000 local 2018 flows, unlabelled (after set-up)": "drift_2018.npz"}
    out = {"rule": f"PSI above {D['shifted_above']} means a feature has shifted; a warning needs {D['warn_at_features']} shifted features (our own choice, not tuned)", "scored_on": "validation parts", "checks": []}
    for net, code in NET.items():
        x, y, w = validation(code, SPLIT)
        for ref, f in refs.items():
            r = Reference.read(DATA / f)
            for what, k in (("normal flows only", y == 0), ("all flows, unlabelled", np.ones(len(y), bool))):
                out["checks"].append({"reference": ref, "network": net, "traffic": what, **r.check(x[k], w[k])})
            rng, n = np.random.default_rng(CFG["sample"]["seed"]), 5000   # what a live check sees: a few thousand flows at a time
            s = [r.check(x[rng.choice(len(y), n, p=w / w.sum())])["shifted"] for _ in range(20)]
            out["checks"].append({"reference": ref, "network": net, "traffic": "20 random windows of 5,000 unlabelled flows", "shifted_each": s, "of": len(NAMES), "warnings": int(sum(v >= D["warn_at_features"] for v in s))})
        del x
        from replay import Feed
        f = Feed(net)
        for ref, name in refs.items():   # the order in which a live check would really see them: attacks come in blocks
            r = Reference.read(DATA / name)
            s = [r.check(f.rows(a, a + n), f.w[a:a + n])["shifted"] for a in range(0, len(f) - n + 1, n)]
            calm = [bool((f.y[a:a + n] == 0).mean() > .99) for a in range(0, len(f) - n + 1, n)]
            c = np.array(s) >= D["warn_at_features"]
            out["checks"].append({"reference": ref, "network": net, "traffic": "all flows in time order, windows of 5,000", "windows": len(s), "warnings": int(c.sum()), "windows_almost_without_attacks": sum(calm),
                                  "warnings_in_those": int(c[calm].sum()), "shifted_median": float(np.median(s)), "shifted_max": int(max(s)), "of": len(NAMES)})
        del f
    save(RES / "drift.json", out, 1)
    for c in out["checks"]:
        print({k: v for k, v in c.items() if k != "largest"}, c.get("largest", "")[:3])


if __name__ == "__main__":
    main()
