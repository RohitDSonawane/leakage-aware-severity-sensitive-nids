"""Amendment 1 of the data contract: smaller downloads, corrected 2018 weights, a few more saved numbers.
Written after the freeze. It scores nothing and draws no new sample; the frozen files stay as they are.

python package_site.py weights   once: the pool weight for every 2018 family, same rows. Reads test-part metadata only, logged
python package_site.py pack      gzipped models and parts, setup.json, results.json, manifest.json; can be repeated
python package_site.py check     unpacks everything and compares it with the files of the opening

After `export_site.py results`, run `pack` again: it adds the extra numbers and the checksums.
"""
import gzip
import sys
from datetime import datetime

import numpy as np

import results_json
from base import DATA, FAMILIES, FIXTURES, NAMES, NET, RES, SITE, V2, load, macro_f1, save
from hashlib import sha256
from setup_site import summary

OUT, ROWS, RECORD = SITE / "data", 1000, RES / "package.json"
LOG = RES / "test_openings.log"
digest = lambda b: sha256(b).hexdigest()


def record(**kw):
    save(RECORD, (load(RECORD) if RECORD.exists() else {}) | kw, 1)


def frozen_unchanged():
    """Every frozen file still has its checksum. New files, such as this one, are allowed."""
    from export_site import checksums
    was, now = load(RES / "freeze.json")["sha256"], checksums()
    return [k for k in was if was[k] != now.get(k)]


# Weights ------------------------------------------------------------------------------------------
def weights():
    assert "weights" not in (load(RECORD) if RECORD.exists() else {}), "the weights were already corrected"
    bad = frozen_unchanged()
    with open(LOG, "a", encoding="utf-8", newline="\n") as f:
        f.write(f"{datetime.now().isoformat(timespec='seconds')} {'REFUSED ' + str(bad) if bad else 'metadata read, no features and no scoring: weight column only (pool weight was missing for 2018 attack flows; contract, Amendment 1)'}\n")
    if bad:
        sys.exit(f"changed since the freeze: {bad}")
    from export_site import sample
    from replay import test_feed
    f, r = test_feed("net2018"), load(OUT / "reels/net2018.json")
    k, old = sample(f.day, f.y, f.w, "net2018")   # the same rule and seed give the same rows; proved here:
    same = {"t": np.array_equal(np.round(f.end[k] - f.end[k[0]], 3), r["t"]), "family": np.array_equal(f.y[k], r["family"]), "port": np.array_equal(f.port[k], r["port"]), "day": np.array_equal(f.day[k], np.array(r["days"])[r["day"]]),
            "duration": np.array_equal(np.round(np.maximum(f.end[k] - f.start[k], 0), 6), r["duration"]), "old weight": np.array_equal(old, r["weight"])}
    assert all(same.values()), same
    new = np.where(f.y[k] == 0, old, old * f.w[k])
    r["weight"] = new.tolist()
    save(OUT / "reels/net2018.json", r)
    total = lambda y, w: dict(zip(FAMILIES, np.round(np.bincount(y, weights=w, minlength=len(FAMILIES)), 1).tolist()))
    record(weights={"same_rows": {a: bool(b) for a, b in same.items()}, "rows": len(k), "total_before": total(f.y[k], old), "total_after": total(f.y[k], new), "full_test_part": total(f.y, f.w)})
    print(load(RECORD)["weights"])


def compare():
    """Weighted recall of the sample, from the answers stored for the browser tests, beside the saved results."""
    demo, out = load(OUT / "results.json")["demo"], []
    for name, net, key in (("home", "net2017", "home_2017"), ("home", "net2018", "home_2018"), ("labels200", "net2018", "labels200_2018"), ("labels2000", "net2018", "labels2000_2018")):
        r, p = load(OUT / f"reels/{net}.json"), np.fromfile(FIXTURES / f"{name}_{net}.p.bin", "<f8").reshape(-1, len(FAMILIES))
        s = summary(p, np.array(r["family"]), np.array(r["weight"]))
        out.append({"model": name, "network": net, **{k: {"sample": s[k], "saved": demo[key][k]} for k in ("macro_f1", "recall_avg", "false_alarms")}, "recall": {f: {"sample": v, "saved": demo[key]["recall"][f]} for f, v in s["recall"].items()}})
    return out


# Extra numbers ------------------------------------------------------------------------------------
def more(r):
    """Values that exist in saved results and that the page asks for."""
    P, s = "NIDS_Project/v2/results/", r["story"]
    a5 = load(V2 / "results/phase5/analysis.json")
    s["repair"]["supported"] = {"models": sum(x["verdict"] == "supported" for x in a5["T1"]), "tested": len(a5["T1"]), "source": P + "phase5/analysis.json, T1"}
    lab = load(V2 / "results/phase2/audit_R17.json")["labels"]
    a, b = lab["Botnet - Attempted"], lab["Botnet"]
    s["bot_labels"]["attempted"] = {"counted_as_normal": a, "counted_as_bot": b, "all": a + b, "source": P + "phase2/audit_R17.json, labels"}
    assert (a, b) == (s["bot_labels"]["server_flows_repaired"]["called_bot_attempted"], s["bot_labels"]["server_flows_repaired"]["called_bot"])
    runs = [x for x in load(results_json.ROOT / "Presentation/src/side_swap.json")["runs"] if x["model"] == "GB"]
    pick = lambda x: {"hulk_2018": x["hulk18"], "hulk_2018_with_2017_reply_sizes": x["hulk18_with_2017_sizes"], "hulk_2018_with_2017_times": x["hulk18_with_2017_times"],
                      "model_without_reply_sizes": {"hulk_2017": x["without_sizes_hulk17"], "hulk_2018": x["without_sizes_hulk18"], "normal_2018_flagged": x["without_sizes_benign18"]}}
    s["transfer"]["size_swap"] = {"model": "GB", "demo": pick(runs[0]), "each_split_run": [pick(x) for x in runs], "splits_run": [x["repeat"] for x in runs], "all5": None,
                                  "note": "% of 5,000 DoS Hulk flows flagged, validation rows; only splits 0, 1 and 2 were run", "source": "Presentation/src/side_swap.json"}
    assert [x["repeat"] for x in runs] == [0, 1, 2]
    one = load(V2 / "results/phase5/final/R17_P3_r0.json")
    f1 = lambda k: 100 * macro_f1(np.array(one[k]["confusion"]))
    s["transfer"]["without_size_features"] = {"model": "GB", "tested_on": 2017, "demo": {"all_features": f1("GB"), "without_sizes": f1("GB_no_size")},
                                              "all5": {"all_features": 100 * a5["cells"]["R17/P3/GB"]["macro_f1"], "without_sizes": 100 * a5["cells"]["R17/P3/GB_no_size"]["macro_f1"]}, "on_2018": None,
                                              "note": "macro-F1 at home. The 2018 score without any size feature was never measured", "source": P + "phase5/final/R17_P3_r0.json; " + P + "phase5/analysis.json"}
    return r


# Packing ------------------------------------------------------------------------------------------
def pack_bytes(p, raw):
    b = gzip.compress(raw, 9, mtime=0)
    p.write_bytes(b)
    return len(b)


def raw_model(name):
    p = OUT / f"models/{name}.bin"
    return p.read_bytes() if p.exists() else gzip.decompress(p.with_suffix(".bin.gz").read_bytes())


def raw_reel(net):
    """The whole reel, row by row, from the old single file or from the parts."""
    p, info = OUT / f"reels/{net}.bin", load(OUT / f"reels/{net}.json")
    if p.exists():
        return np.fromfile(p, "<f4").reshape(len(NAMES), -1).T, info
    return np.concatenate([np.frombuffer(gzip.decompress((OUT / "reels" / q["file"]).read_bytes()), "<f4").reshape(len(NAMES), -1).T for q in info["parts"]]), info


def pack():
    assert "weights" in load(RECORD), "run `weights` first"
    old = load(OUT / "manifest.json")
    if "raw_sha256" not in load(RECORD):   # what the opening wrote, kept as the reference for `check`
        record(raw_sha256={k: v["sha256"] for k, v in old["files"].items() if k.endswith(".bin")})
    for name in old["models"]:
        pack_bytes(OUT / f"models/{name}.bin.gz", raw_model(name))
    for net in NET:
        x, info = raw_reel(net)
        assert len(x) == info["n"]
        info["parts"] = []
        for k, a in enumerate(range(0, len(x), ROWS)):
            part, f = np.ascontiguousarray(x[a:a + ROWS].T, "<f4").tobytes(), f"{net}.{k}.bin.gz"
            info["parts"].append({"file": f, "from": a, "to": min(a + ROWS, len(x)), "bytes": pack_bytes(OUT / "reels" / f, part), "raw_bytes": len(part)})
        save(OUT / f"reels/{net}.json", info)
    s = load(OUT / "setup.json")
    s["missing"] = {n: [f for f, c in zip(FAMILIES[1:], got[1:]) if not c] for n, got in s["picked"].items()}
    save(OUT / "setup.json", s, 1)
    save(OUT / "results.json", more(results_json.build()), 1)
    check(quiet=True)   # nothing is deleted before the packed files are proved equal
    for p in [*OUT.glob("models/*.bin"), *OUT.glob("reels/*.bin")]:
        p.unlink()
    files = [p for p in sorted(OUT.rglob("*")) if p.is_file() and p.name != "manifest.json" and p.suffix in (".json", ".gz")]
    old["files"] = {p.relative_to(OUT).as_posix(): {"sha256": digest(p.read_bytes()), "bytes": p.stat().st_size} for p in files}
    save(OUT / "manifest.json", old, 1)
    c = compare()
    record(sample_against_saved=c, files=len(files), bytes=sum(v["bytes"] for v in old["files"].values()))
    for q in c:
        print(q["model"], q["network"], {k: (round(q[k]["sample"], 2), round(q[k]["saved"], 2)) for k in ("macro_f1", "recall_avg", "false_alarms")}, {f: tuple(None if z is None else round(z, 1) for z in v.values()) for f, v in q["recall"].items()})
    print(len(files), "files,", load(RECORD)["bytes"], "bytes")
    check()


def check(quiet=False):
    """Packed models and parts give back the bytes of the opening; the manifest fits the files."""
    ref = load(RECORD)["raw_sha256"]
    for k, want in ref.items():
        kind, f = k.split("/")
        got = gzip.decompress((OUT / f"{k}.gz").read_bytes()) if kind == "models" else np.ascontiguousarray(np.concatenate(
            [np.frombuffer(gzip.decompress((OUT / "reels" / q["file"]).read_bytes()), "<f4").reshape(len(NAMES), -1).T for q in load(OUT / k.replace(".bin", ".json"))["parts"]]).T, "<f4").tobytes()
        assert digest(got) == want, f"{k} differs from the opening"
    if quiet:
        return
    m = load(OUT / "manifest.json")["files"]
    on_disk = {p.relative_to(OUT).as_posix() for p in OUT.rglob("*") if p.is_file()} - {"manifest.json"}
    assert on_disk == set(m), on_disk ^ set(m)
    assert all(digest((OUT / k).read_bytes()) == v["sha256"] for k, v in m.items())
    assert not any(b"\r" in p.read_bytes() for p in OUT.rglob("*.json"))
    print("check passed:", len(ref), "raw files identical to the opening,", len(m), "checksums; frozen files changed:", frozen_unchanged())


if __name__ == "__main__":
    {"weights": weights, "pack": pack, "check": check}[sys.argv[1]]()
