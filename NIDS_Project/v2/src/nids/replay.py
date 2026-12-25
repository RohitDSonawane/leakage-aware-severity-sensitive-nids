"""Plays recorded flows through the whole engine in the order they ended.

One thread sends, one works. The queue between them is short: when the worker is behind, the sender waits.
Nothing is ever dropped, and the run stops with an error unless flows received = scored + set aside.

python replay.py net2017 home            validation part, as fast as possible
python replay.py net2018 home 2000       at 2,000 flows per second
python replay.py net2018 labels200 2000 test     the replay file made when the test part was opened
python replay.py soak                    acceptance test 5: 30 minutes, then the busiest 10 seconds
"""
import queue
import sys
import threading
import time

import numpy as np
import pandas as pd

from base import CFG, DATA, FAMILIES, NAMES, NET, RES, SPLIT, V2, save
from check_input import check
from core6 import Cell, Pool18
from detector import Detector
from group import AlertBook
from rules import Rules
from store import Store

PORT = NAMES.index("Dst Port")


class Feed:
    """Flows of one network in order of their end. Features stay on disk until they are needed."""

    def __init__(self, net, index=None):
        """index: rows of the network's matrix; default the validation part."""
        code = NET[net]
        self.d = Pool18(SPLIT) if code == "R18" else Cell(code, "P3", SPLIT)
        index = self.d.val if index is None else index
        f = "R18_pool" if code == "R18" else "R17_index"
        m = pd.read_parquet(V2 / f"data/splits/{f}.parquet", columns=["src", "dst", "start", "duration", "day", *(["dport"] if code == "R18" else [])]).iloc[index]
        start = m["start"].to_numpy().astype("datetime64[us]").astype(np.int64) / 1e6
        end = start + np.maximum(m["duration"].to_numpy(), 0)
        o = np.argsort(end, kind="stable")
        self.net, self.i, self.start, self.end = net, np.asarray(index)[o], start[o], end[o]
        day = m["day"].astype(str).to_numpy()[o]
        self.day = day if code == "R18" else np.array([WEEK[d] for d in day])
        hosts = pd.Index(np.unique(np.r_[m["src"].cat.categories.astype(str), m["dst"].cat.categories.astype(str)]))
        self.hosts = hosts.to_numpy(str)
        self.src, self.dst = (hosts.get_indexer(m[c].cat.categories.astype(str))[m[c].cat.codes.to_numpy()][o].astype(np.int32) for c in ("src", "dst"))
        self.y = self.d.y[self.i]
        self.w = self.d.w[self.i] if code == "R18" else np.ones(len(o))
        self.port = m["dport"].to_numpy()[o] if code == "R18" else np.concatenate([self.d.X[self.i[a:a + 200000], PORT] for a in range(0, len(o), 200000)] or [np.zeros(0)]).astype(np.int32)

    def __len__(self):
        return len(self.i)

    def raw(self, a, b):
        return np.asarray(self.d.X[self.i[a:b]])

    def rows(self, a, b):
        return self.d.rows(self.i[a:b])


WEEK = {"monday": "2017-07-03", "tuesday": "2017-07-04", "wednesday": "2017-07-05", "thursday": "2017-07-06", "friday": "2017-07-07"}


def play(feed, detector, due=None, store=None, run="run", keep=False, on_batch=None, order=None, shift=None):
    """due: second at which each flow is sent (None: no waiting). order, shift: positions to send and seconds to add to their times."""
    order = np.arange(len(feed)) if order is None else order
    n, size, q, stop, fail = len(order), CFG["batch"], queue.Queue(CFG["queue_batches"]), threading.Event(), []
    begun = time.perf_counter()

    def put(item):
        while not stop.is_set():
            try:
                return q.put(item, timeout=.5)
            except queue.Full:
                pass   # back-pressure: wait, never drop

    def send():
        try:
            a = 0
            while a < n and not stop.is_set():
                b = min(a + size, n)
                if due is not None:
                    b = min(b, int(np.searchsorted(due, time.perf_counter() - begun, "right")))
                    if b <= a:
                        time.sleep(min(.05, max(.001, due[a] - (time.perf_counter() - begun))))
                        continue
                put((a, b))
                a = b
        except Exception as e:
            fail.append(e)
        put(None)

    book, rules, got = AlertBook(), Rules(), {"received": 0, "scored": 0, "set_aside": 0, "alarms": 0}
    reasons, lag, answers, hits = {}, [], [], []
    t = threading.Thread(target=send, daemon=True)
    t.start()
    try:
        while (item := q.get()) is not None:
            a, b = item
            k = order[a:b]
            raw = feed.raw(k[0], k[-1] + 1) if len(k) and k[-1] - k[0] == len(k) - 1 else feed.d.X[feed.i[k]]
            x, ok, why = check(raw)
            p = detector.proba(x)
            d = detector.decide(p)
            good, add = k[ok], 0 if shift is None else shift[a:b][ok]
            end = feed.end[good] + add
            touched, fresh = {}, []
            for j in np.flatnonzero(d["alarm"]):
                i = good[j]
                e, _ = book.add(int(feed.src[i]), int(feed.dst[i]), int(d["family"][j]), float(end[j]), float(d["score"][j]), bool(d["sure"][j]))
                touched[e["id"]] = e
            for s, g, port, at in zip(feed.src[good].tolist(), feed.dst[good].tolist(), feed.port[good].tolist(), end.tolist()):
                fresh += [(rule, s, g, int(at // 60)) for rule in rules.add(s, g, port, at)]
            got["received"] += len(k)
            got["scored"] += len(p)
            got["set_aside"] += int((~ok).sum())
            got["alarms"] += int(d["alarm"].sum())
            for r, c in why.items():
                reasons[r] = reasons.get(r, 0) + c
            if store:
                store.write(run, [name(e, feed.hosts) for e in touched.values()], [(r, feed.hosts[s], feed.hosts[g], m) for r, s, g, m in fresh], (got["received"], got["scored"], got["set_aside"]))
            hits += fresh
            if keep:
                answers.append((ok, p))
            now = time.perf_counter() - begun
            lag.append(now - (due[a] if due is not None else now))
            if on_batch:
                on_batch(now, got, lag[-1])
    finally:
        stop.set()
        t.join()
    if fail:
        raise fail[0]
    if not n == got["received"] == got["scored"] + got["set_aside"]:
        raise RuntimeError(f"flows were lost: {n} sent, {got}")
    s = time.perf_counter() - begun
    return {**got, "reasons": reasons, "seconds": round(s, 2), "flows_per_second": round(n / s) if s else 0, "largest_delay_s": round(max(lag, default=0), 3), "entries": len(book.entries), "rule_hits": len(hits)}, book, answers


def name(e, hosts):
    return e | {"src": str(hosts[e["src"]]), "dst": str(hosts[e["dst"]])}


def test_feed(net):
    """The complete test part, from the replay file written in the one logged opening."""
    with np.load(DATA / f"replay_{net}.npz") as z:
        return Feed(net, z["index"])


def soak(minutes=30, speed=1500):
    """30 minutes at a steady speed over the validation parts of both networks, over and over; then a burst."""
    out, left, t0 = {"asked_minutes": minutes, "flows_per_second_asked": speed, "parts": []}, minutes * 60, time.time()
    db = DATA / "soak.sqlite"
    for p in DATA.glob("soak.sqlite*"):
        p.unlink()
    st, k = Store(db), 0
    while left > 0:
        net = list(NET)[k % 2]
        f = Feed(net)
        n = min(len(f), int(left * speed))
        r, book, _ = play(f, Detector("home"), np.arange(n) / speed, st, f"{k}", order=np.arange(n), on_batch=beat(k))
        assert st.counts(f"{k}") == (r["received"], r["scored"], r["set_aside"]) and len(st.alerts(f"{k}")) == r["entries"]
        out["parts"].append({"network": net, "sent": n, **r})
        left -= n / speed
        k += 1
        del f, book
        print("\n", out["parts"][-1], flush=True)
    st.close()
    out |= {"minutes": round(sum(p["seconds"] for p in out["parts"]) / 60, 2), "flows": sum(p["sent"] for p in out["parts"]), "lost": sum(p["sent"] - p["scored"] - p["set_aside"] for p in out["parts"]),
            "largest_delay_s": max(p["largest_delay_s"] for p in out["parts"]), "wall_minutes": round((time.time() - t0) / 60, 1)}
    out["burst"] = burst()
    save(RES / "soak.json", out, 1)
    print(out)


def beat(k):
    last = [0]

    def f(now, got, lag):
        if now - last[0] > 60:
            last[0] = now
            print(f"part {k} {now / 60:.0f} min, {got['received']:,} flows, delay {lag:.2f} s", flush=True)
    return f


def burst():
    """The timing of the busiest 10 seconds of all 2017 traffic, filled with validation flows, sent in real time."""
    m = pd.read_parquet(V2 / "data/splits/R17_index.parquet", columns=["start", "duration"])
    end = np.sort(m["start"].to_numpy().astype("datetime64[us]").astype(np.int64) / 1e6 + np.maximum(m["duration"].to_numpy(), 0))
    n = np.searchsorted(end, end + 10, "left") - np.arange(len(end))
    a = int(n.argmax())
    due = end[a:a + n[a]] - end[a]
    f = Feed("net2017")
    r, _, _ = play(f, Detector("home"), due, order=np.arange(len(due)))
    return {"flows": len(due), "busiest_second": int(max(np.histogram(due, np.arange(0, 11))[0])), "note": "timing from all 2017 flows, content from the validation part. The window may start at any moment; between full clock marks the busiest 10 seconds hold 8,522", **r}


if __name__ == "__main__":
    if sys.argv[1] == "soak":
        soak(*map(float, sys.argv[2:]))
    else:
        net, model, speed, part = (sys.argv[1:] + ["0", "validation"][len(sys.argv) - 3:])[:4]
        f = test_feed(net) if part == "test" else Feed(net)
        st = Store(DATA / "alerts.sqlite")
        r, book, _ = play(f, Detector(model), np.arange(len(f)) / float(speed) if float(speed) else None, st, f"{net}/{model}/{part}")
        st.close()
        print(r)
        for e in book.ranked(10):
            q = name(e, f.hosts)
            print(f"{q['src']:>15} -> {q['dst']:<15} {FAMILIES[e['family']] if e['sure'] else 'attack, type unsure':<20} {e['flows']:>7,} flows, seriousness {e['seriousness']}, score {e['score']:.4f}")
