"""Writes the website's data files, and makes the one logged opening of the test part.

python export_site.py results      site/data/results.json, from saved results only; opens nothing
python export_site.py rehearse     everything below on VALIDATION rows, into data/nids/rehearsal; opens nothing
python export_site.py freeze       checksums of code, settings, models and data; once, before the opening
python export_site.py open "why"   refuses unless the checksums match; then, on the test part of both networks:
                                   proof against Phases 6 and 6B, live against batch, models, reels, set-up file, fixtures, manifest
"""
import ipaddress
import os
import sys
import time
from datetime import datetime

import numpy as np

from base import CFG, DATA, FAMILIES, FIXTURES, NAMES, NET, RES, SITE, SIX, SPLIT, V2, load, save, sha256
from detector import Detector, load_model
from group import AlertBook
from setup_site import summary

SAMPLE, LEAF = CFG["sample"], 255
OFFERED = [("home", "net2017"), ("home", "net2018"), ("labels200", "net2018"), ("labels2000", "net2018")]
PRIVATE = [ipaddress.ip_network(n) for n in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")]


# Freeze and opening -------------------------------------------------------------------------------
def checksums():
    files = [*sorted((V2 / "src/nids").glob("*.py")), V2 / "configs/nids.json", V2 / "tests/test_nids.py", RES / "models.json", *sorted((DATA / "models").glob("*.joblib")), DATA / "picks.npz",
             *sorted(DATA.glob("drift_*.npz")), *(V2 / f for f in ("data/splits/R17_index.parquet", "data/splits/R17_splits.parquet", "data/splits/R18_pool.parquet", "data/matrix/R17.npy", "data/matrix/R18.npy"))]
    return {f.relative_to(V2).as_posix(): sha256(f) for f in files}


def freeze():
    assert not (RES / "freeze.json").exists(), "already frozen"
    c = checksums()
    save(RES / "freeze.json", {"frozen_at": datetime.now().isoformat(timespec="seconds"), "sha256": c}, 1)
    print("frozen", len(c), "items")


def open_test(why):
    fz, now = load(RES / "freeze.json")["sha256"], checksums()
    changed = sorted(k for k in fz.keys() | now.keys() if fz.get(k) != now.get(k))
    with open(RES / "test_openings.log", "a", encoding="utf-8", newline="\n") as f:
        f.write(f"{datetime.now().isoformat(timespec='seconds')} {'REFUSED ' + str(changed) if changed else 'opened: ' + why}\n")
    if changed:
        sys.exit(f"changed since the freeze: {changed}")
    os.environ["PHASE6_TEST_OPEN"] = "yes"


# Models -------------------------------------------------------------------------------------------
def flat(m):
    """All trees in one table. Leaves have feature 255 and their score in `value`."""
    trees = [t.nodes for step in m._predictors for t in step]
    at = np.r_[0, np.cumsum([len(t) for t in trees])]
    n = np.concatenate(trees)
    assert not n["is_categorical"].any() and np.isfinite(n["num_threshold"][n["is_leaf"] == 0]).all()
    shift, leaf = np.repeat(at[:-1], np.diff(at)), n["is_leaf"].astype(bool)
    return {"value": np.where(leaf, n["value"], n["num_threshold"]).astype("<f8"), "left": np.where(leaf, 0, n["left"] + shift).astype("<u4"), "right": np.where(leaf, 0, n["right"] + shift).astype("<u4"),
            "feature": np.where(leaf, LEAF, n["feature_idx"]).astype("u1"), "roots": at[:-1], "base": np.asarray(m._baseline_prediction, np.float64).ravel()}


def walk(f, x):
    """The website's rule in Python: go left if the value is at most the threshold. Used to check the export."""
    raw = np.tile(f["base"], (len(x), 1))
    for r, root in enumerate(f["roots"]):
        node = np.full(len(x), root)
        while (inner := f["feature"][node] != LEAF).any():
            i, k = np.flatnonzero(inner), node[inner]
            node[i] = np.where(x[i, f["feature"][k]] <= f["value"][k], f["left"][k], f["right"][k])
        raw[:, r % len(FAMILIES)] += f["value"][node]
    e = np.exp(raw - raw.max(1, keepdims=True))
    return e / e.sum(1, keepdims=True)


def write_model(out, name, m, about):
    f = flat(m)
    (out / "models").mkdir(parents=True, exist_ok=True)
    (out / f"models/{name}.bin").write_bytes(b"".join(f[k].tobytes() for k in ("value", "left", "right", "feature")))
    save(out / f"models/{name}.json", {"nodes": len(f["value"]), "k": len(FAMILIES), "base": f["base"].tolist(), "roots": f["roots"].tolist(), "levels": about["levels"]})
    return f


# Traffic sample -----------------------------------------------------------------------------------
def outside(host):
    try:
        a = ipaddress.ip_address(host)
    except ValueError:
        return True
    return not any(a in n for n in PRIVATE if a.version == 4)


def sample(day, y, w, net):
    """Positions kept and their weights. Rule fixed in the data contract before the opening."""
    rng, keep, weight = np.random.default_rng(SAMPLE["seed"]), [], []
    for d in np.unique(day):
        for k in range(len(FAMILIES)):
            i = np.flatnonzero((day == d) & (y == k))
            n = min(len(i), SAMPLE["benign_per_day"][net] if k == 0 else SAMPLE["attack_per_family_per_day"])
            if n:
                j = rng.choice(i, n, replace=False)
                keep.append(j)
                weight.append(len(i) / n * (w[j] if k == 0 else 1))
    keep, weight = np.concatenate(keep), np.concatenate([np.broadcast_to(a, len(b)) for a, b in zip(weight, keep)])
    o = np.argsort(keep, kind="stable")
    return keep[o], weight[o]


def write_reel(out, net, feed):
    """feed is in order of the flows' ends, so positions in rising order keep that order."""
    k, weight = sample(feed.day, feed.y, feed.w, net)
    x = feed.d.rows(feed.i[k])
    assert np.isfinite(x).all() and x.dtype == np.float32
    days, day = np.unique(feed.day[k], return_inverse=True)
    pair = np.stack([feed.src[k], feed.dst[k]], 1).ravel()
    used, first, at = np.unique(pair, return_index=True, return_inverse=True)
    order = np.argsort(first)   # hosts in order of appearance
    place, names, n = np.empty(len(used), int), [], 0
    for j, u in enumerate(order):
        h = str(feed.hosts[used[u]])
        if outside(h):
            n += 1
            h = f"outside host {n}"
        place[u] = j
        names.append(h)
    host = place[at].reshape(-1, 2)
    (out / "reels").mkdir(parents=True, exist_ok=True)
    (out / f"reels/{net}.bin").write_bytes(np.ascontiguousarray(x.T, "<f4").tobytes())
    info = {"n": len(k), "days": days.tolist(), "hosts": names, "day": day.tolist(), "t": np.round(feed.end[k] - feed.end[k[0]], 3).tolist(), "duration": np.round(np.maximum(feed.end[k] - feed.start[k], 0), 6).tolist(),
            "src": host[:, 0].tolist(), "dst": host[:, 1].tolist(), "port": feed.port[k].tolist(), "family": feed.y[k].tolist(), "weight": weight.tolist()}
    save(out / f"reels/{net}.json", info)
    return x, info, feed.w[k]


def fixtures(folder, name, net, p, info, level):
    """What the browser must reproduce: every probability and every alert entry."""
    from detector import decide
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{name}_{net}.p.bin").write_bytes(p.astype("<f8").tobytes())
    out = {}
    for key, lv in (("normal", None), ("0.01", level["0.01"])):
        d, book = decide(p, lv), AlertBook()
        for i in np.flatnonzero(d["alarm"]):
            book.add(info["src"][i], info["dst"][i], int(d["family"][i]), info["t"][i], float(d["score"][i]), bool(d["sure"][i]))
        rows = [{k: e[k] for k in ("src", "dst", "family", "first", "last", "flows", "score", "sure")} for e in book.entries]
        out[key] = sorted(rows, key=lambda e: (e["first"], e["src"], e["dst"], e["family"]))
    save(folder / f"{name}_{net}.alerts.json", out)
    return {k: len(v) for k, v in out.items()}


# Set-up scene -------------------------------------------------------------------------------------
def write_setup(out):
    with np.load(DATA / "picks.npz") as z:
        got = {n: np.bincount(z[f"{n}_y"], minlength=len(FAMILIES)).tolist() for n in ("labels200", "labels2000")}
        x, y, size = z["labels200_x"], z["labels200_y"], z["labels200_size"]
    rng, half = np.random.default_rng(CFG["quiz"]["seed"]), CFG["quiz"]["flows"] // 2
    kinds = rng.permutation([k for k in range(1, len(FAMILIES)) if (y == k).any()])[:half]
    q = rng.permutation([*rng.choice(np.flatnonzero(y == 0), half, replace=False), *(rng.choice(np.flatnonzero(y == k)) for k in kinds)])
    v = lambda i, c: float(x[i, NAMES.index(c)])
    near = lambda a: float(f"{a:.4g}")
    facts = lambda i: {"Port": int(v(i, "Dst Port")), "Duration (s)": near(v(i, "Flow Duration") / 1e6), "Packets sent": int(v(i, "Total Fwd Packet")), "Packets received": int(v(i, "Total Bwd packets")),
                       "Bytes sent": int(v(i, "Total Length of Fwd Packet")), "Bytes received": int(v(i, "Total Length of Bwd Packet")), "Packets per second": near(v(i, "Flow Packets/s"))}
    save(out / "setup.json", {"candidates": CFG["candidates"], "picked": got, "missing": {n: [FAMILIES[k] for k in SIX if not c[k]] for n, c in got.items()},
                              "quiz": [{"facts": facts(i), "group_size": int(size[i]), "family": int(y[i])} for i in q]}, 1)


def write_manifest(out, record):
    files = [p for p in sorted(out.rglob("*")) if p.is_file() and p.name != "manifest.json" and p.suffix in (".json", ".bin")]
    models = {n: {"trained_on": m["trained_on"], "labels": m["labels"]} for n, m in record["models"].items()}
    save(out / "manifest.json", {"built": datetime.now().date().isoformat(), "split": SPLIT, "families": FAMILIES, "features": NAMES, "sure": CFG["sure"], "gap_seconds": CFG["gap_seconds"], "seriousness": CFG["seriousness"], "models": models,
                                 "files": {p.relative_to(out).as_posix(): {"sha256": sha256(p), "bytes": p.stat().st_size} for p in files}}, 1)


# Everything ---------------------------------------------------------------------------------------
def everything(part, out, fix, where):
    """part: 'test' (only after open_test) or 'validation' (rehearsal). One network in memory at a time."""
    import core6
    from build_model import proof
    from replay import Feed, play
    from run6 import alarm
    t, record = time.time(), load(RES / "models.json")
    rep = {"part": part, "proof": [], "live_equals_batch": [], "sample_against_full": [], "reels": {}, "fixtures": {}}
    models = {}
    for name in CFG["models"]:
        models[name], about = load_model(name)
        write_model(out, name, models[name], about)
    write_setup(out)
    for net, code in NET.items():
        d = core6.Pool18(SPLIT) if code == "R18" else core6.Cell(code, "P3", SPLIT)
        if part == "test":
            index = d.test() if code == "R18" else np.flatnonzero(core6.roles(code, "P3", SPLIT) == 2)
            np.savez_compressed(DATA / f"replay_{net}.npz", index=index)
        else:
            index = d.val
        y, w = d.y[index], d.w[index] if code == "R18" else np.ones(len(index))
        feed = Feed(net, index)
        at = np.searchsorted(index, feed.i)   # position in `index` of each flow of the feed
        x_reel, info, pool_w = write_reel(out, net, feed)
        rep["reels"][net] = {"flows": info["n"], "of": len(index), "by_family": np.bincount(info["family"], minlength=len(FAMILIES)).tolist()}
        for name, n in OFFERED:
            if n != net:
                continue
            m, a = models[name], record["models"][name]
            x = d.rows(index)
            if part == "test":
                rep["proof"].append(proof(name, m, code, (x, y, w), a["phase6_thresholds"][code]))
                print(rep["proof"][-1], flush=True)
            batch = m.predict_proba(x)
            del x
            det = Detector(name)
            r, book, ans = play(feed, det, keep=True)
            live = np.concatenate([p for _, p in ans])
            same = r["set_aside"] == 0 and np.array_equal(live, batch[at])
            one, two = det.decide(live), det.decide(batch[at])
            rep["live_equals_batch"].append({"model": name, "network": net, "flows": len(live), "identical": bool(same), "different_decisions": int(sum((one[k] != two[k]).sum() for k in ("alarm", "family", "sure"))), **r})
            print(rep["live_equals_batch"][-1], flush=True)
            del live, ans
            p = m.predict_proba(x_reel)
            fam, ww = np.array(info["family"]), np.array(info["weight"])
            full, est = summary(batch, y, w), summary(p, fam, ww)
            lv = a["levels"][net]
            rep["sample_against_full"].append({"model": name, "network": net, "full": full, "sample": est,
                                               "engine_alarm_counts": {k: alarm(batch, y, w, v) for k, v in lv.items()}, "sample_at_0.01": summary(p, fam, ww, lv["0.01"]), "full_at_0.01": summary(batch, y, w, lv["0.01"])})
            rep["fixtures"][f"{name}_{net}"] = fixtures(fix, name, net, p, info, lv)
            print(name, net, "macro-F1 full", round(full["macro_f1"], 2), "sample", round(est["macro_f1"], 2), "recall", round(full["recall_avg"], 2), round(est["recall_avg"], 2), round(time.time() - t), "s", flush=True)
            del batch
        del feed, d
    write_manifest(out, record)
    rep["bytes"] = {p.relative_to(out).as_posix(): p.stat().st_size for p in sorted(out.rglob("*")) if p.is_file()}
    rep["seconds"] = round(time.time() - t)
    save(where, rep, 1)
    if part == "test" and not all(q["confusion_identical"] and q["alarms_identical"] for q in rep["proof"]):
        sys.exit("THE PROOF FAILED: see " + str(where))
    print("done", rep["seconds"], "s", rep["bytes"])


def results():
    from results_json import build
    r = build()
    save(SITE / "data/results.json", r, 1)
    if (SITE / "data/manifest.json").exists():   # its checksum of this file must follow
        write_manifest(SITE / "data", load(RES / "models.json"))
    print("results.json", (SITE / "data/results.json").stat().st_size, "bytes", {p: {k: round(v["macro_f1"], 1) for k, v in r[p].items()} for p in ("demo", "all5")})


if __name__ == "__main__":
    what = sys.argv[1]
    if what == "results":
        results()
    elif what == "rehearse":
        everything("validation", DATA / "rehearsal", DATA / "rehearsal_fixtures", RES / "rehearsal.json")
    elif what == "freeze":
        freeze()
    elif what == "open":
        open_test(sys.argv[2])
        everything("test", SITE / "data", FIXTURES, RES / "opening.json")
