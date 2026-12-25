"""Phase 8 engine. Hand-made data, plus a few checks on validation rows if the models exist."""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import unquote

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "nids"))
import detector as det
import replay
import rules
import setup_site
from base import CFG, DATA, FAMILIES, NAMES, NET, RES, load
from check_input import check
from drift import Reference
from group import AlertBook
from store import Store

BUILT = det.RECORD.exists() and (DATA / "models/home.joblib").exists()


def probs(*rows):
    """Each row: {family: probability}; the rest goes to Benign."""
    p = np.zeros((len(rows), 9))
    for i, r in enumerate(rows):
        for k, v in r.items():
            p[i, k] = v
        p[i, 0] = 1 - p[i].sum()
    return p


class FakeDetector:
    """Flags a flow if its first feature is above 0.5."""

    def proba(self, x):
        return probs(*({1: .9} if v > .5 else {} for v in x[:, 0])) if len(x) else np.zeros((0, 9))

    def decide(self, p):
        return det.decide(p)


class FakeFeed:
    def __init__(self, n, bad=()):
        r = np.random.default_rng(0)
        x = r.random((n, len(NAMES)), dtype=np.float32)
        x[list(bad), 3] = np.nan
        self.d, self.i, self.hosts = type("D", (), {"X": x}), np.arange(n), np.array(["a", "b", "c"])
        self.end = self.start = np.arange(n) / 10
        self.src, self.dst, self.port = r.integers(0, 3, n), r.integers(0, 3, n), r.integers(0, 99, n)

    def __len__(self):
        return len(self.i)

    def raw(self, a, b):
        return self.d.X[a:b]


class TestInput(unittest.TestCase):
    def setUp(self):
        self.x = np.random.default_rng(1).random((6, len(NAMES)))
        self.t = pd.DataFrame(self.x, columns=NAMES)

    def test_good_rows_pass_in_any_column_order(self):
        x, ok, why = check(self.t[NAMES[::-1]].assign(extra="text"))
        self.assertTrue(ok.all() and not any(why.values()))
        np.testing.assert_array_equal(x, self.x.astype(np.float32))
        np.testing.assert_array_equal(check(self.x)[0], x)

    def test_bad_rows_are_counted_and_set_aside(self):
        t = self.t.astype(object)
        t.iloc[0, 5], t.iloc[1, 5], t.iloc[2, 0], t.iloc[3, 7], t.iloc[4, 7] = "abc", np.nan, np.inf, None, 1e300
        x, ok, why = check(t)
        self.assertEqual(ok.tolist(), [False] * 5 + [True])
        self.assertEqual(why, {"text": 1, "empty": 2, "infinite": 2})
        np.testing.assert_array_equal(x, self.x[5:].astype(np.float32))

    def test_numbers_written_as_text_are_read(self):
        self.assertTrue(check(self.t.astype(str))[1].all())

    def test_empty_file(self):
        for t in (self.t[:0], self.x[:0]):
            x, ok, _ = check(t)
            self.assertEqual((x.shape, len(ok)), ((0, len(NAMES)), 0))

    def test_unusable_tables_are_refused(self):
        for t in (self.t.drop(columns=NAMES[4]), pd.concat([self.t, self.t[NAMES[:1]]], axis=1), self.x[:, :70], pd.DataFrame()):
            with self.assertRaises(det.Refused):
                check(t)
        with self.assertRaises(det.Refused):
            check(self.t, "another tool")

    def test_missing_window_becomes_zero_and_input_stays(self):
        c = NAMES.index("FWD Init Win Bytes")
        self.x[2, c] = -1
        self.assertEqual(check(self.x)[0][2, c], 0)
        self.assertEqual(self.x[2, c], -1)


class TestLoader(unittest.TestCase):
    """The file is a pickle bomb: if it were ever opened, `touched` would exist."""

    def setUp(self):
        import pickle
        self.dir = tempfile.TemporaryDirectory()
        self.touched = Path(self.dir.name) / "touched"

        class Bomb:
            def __reduce__(s):
                return (open, (str(self.touched), "w"))
        self.raw = pickle.dumps(Bomb())
        (Path(self.dir.name) / "m.joblib").write_bytes(self.raw)
        self.about = {"file": "m.joblib", "sha256": "0" * 64, "flow_tool": CFG["flow_tool"], "features": NAMES, "families": FAMILIES}

    def tearDown(self):
        self.dir.cleanup()

    def refuse(self, **kw):
        with self.assertRaises(det.Refused):
            det.load_model("m", folder=Path(self.dir.name), record={"models": {"m": {**self.about, **kw.pop("about", {})}}}, **kw)
        self.assertFalse(self.touched.exists())

    def test_wrong_checksum_tool_or_features(self):
        import hashlib
        good = {"sha256": hashlib.sha256(self.raw).hexdigest()}
        self.refuse()
        self.refuse(about=good, flow_tool="another tool")
        self.refuse(about={**good, "features": NAMES[1:]})
        with self.assertRaises(det.Refused):
            det.load_model("unknown", record={"models": {}})


class TestDecision(unittest.TestCase):
    def test_two_answers(self):
        p = probs({}, {1: .35, 2: .2}, {1: .3, 2: .3}, {5: .9}, {4: .02})
        d = det.decide(p)
        self.assertEqual(d["alarm"].tolist(), [False, False, False, True, False])   # normal: the most probable family decides
        self.assertEqual(det.decide(p, .01)["alarm"].tolist(), [False, True, True, True, True])
        self.assertEqual(d["family"][[1, 3, 4]].tolist(), [1, 5, 4])
        self.assertEqual(d["sure"].tolist(), [False, False, False, True, True])

    def test_level_is_strict(self):
        p = probs({1: .25})
        self.assertFalse(det.decide(p, .25)["alarm"][0])

    def test_levels_ignore_rounding(self):
        r = np.random.default_rng(3)
        p = np.zeros((20000, 9))
        p[:, 0] = r.choice(r.random(300), 20000)   # many flows share a score, as with trees
        p[:, 1] = 1 - p[:, 0]
        t = setup_site.levels(p, np.zeros(20000, int), np.ones(20000))["0.01"]
        a = det.decide(p, t)["alarm"]
        for e in (1e-15, -1e-15):
            q = p.copy()
            q[:, 0] += e
            np.testing.assert_array_equal(det.decide(q, t)["alarm"], a)
        self.assertLessEqual(a.mean(), .01)


class TestGrouping(unittest.TestCase):
    def test_entries(self):
        b = AlertBook()
        for src, dst, f, t, s, sure in ((1, 2, 1, 0, .6, False), (1, 2, 1, 60, .9, True), (1, 2, 1, 120.001, .7, False), (2, 1, 1, 121, .7, True), (1, 2, 2, 122, .7, True), (1, 2, 5, 123, .5, True), (1, 2, 6, 124, 1., True)):
            b.add(src, dst, f, t, s, sure)
        e = b.entries
        self.assertEqual(len(e), 6)
        self.assertEqual((e[0]["first"], e[0]["last"], e[0]["flows"], e[0]["score"], e[0]["sure"]), (0, 60, 2, .9, True))
        self.assertFalse(e[1]["sure"])
        self.assertEqual([x["family"] for x in b.ranked()], [5, 1, 1, 1, 2, 6])   # Bot is most serious, port scan least
        self.assertEqual(b.ranked(1)[0]["score"], .5)

    def test_store_survives_restart(self):
        with tempfile.TemporaryDirectory() as d:
            b, p = AlertBook(), Path(d) / "a.sqlite"
            for t in range(5):
                b.add("x", "y", 1 + t % 2, t, .5 + t / 10, True)
            s = Store(p)
            s.write("r", b.entries, [("many ports", "x", "y", 1)] * 2, (5, 5, 0))
            s.close()
            s = Store(p)
            self.assertEqual(s.alerts("r"), b.ranked())
            self.assertEqual((s.counts("r"), len(s.rule_hits("r")), s.alerts("other")), ((5, 5, 0), 1, []))
            s.close()


class TestRules(unittest.TestCase):
    def test_limits(self):
        r = rules.Rules()
        out = [r.add(1, 2, p, 30) for p in range(1000, 1025)]
        self.assertEqual([i for i, h in enumerate(out) if h], [20])   # the 21st port, once
        self.assertEqual([i for i in range(25) if r.add(1, 2, 22, 61)], [20])
        self.assertFalse(any(r.add(1, 2, 80, 121) for _ in range(99)))

    def test_live_equals_batch(self):
        g = np.random.default_rng(5)
        n = 20000
        src, dst, t = g.integers(0, 3, n), g.integers(0, 2, n), np.sort(g.random(n) * 1200)
        port = np.where(g.random(n) < .5, 22, g.integers(1, 25, n))
        r = rules.Rules()
        live = {(h, src[i], dst[i], int(t[i] // 60)) for i in range(n) for h in r.add(src[i], dst[i], port[i], t[i])}
        key, c = rules.minutes(src, dst, port, (t // 60).astype(int))
        at = {k: (src[i], dst[i], int(t[i] // 60)) for i, k in enumerate(key)}
        batch = {(h, *at[k]) for h, v in (("many ports", c["ports"] > 20), ("many logins", c["logins"] > 20)) for k in np.flatnonzero(v)}
        self.assertTrue(live == batch and len(live) > 5)

    def test_evaluate(self):
        src, port, fam = np.array([0] * 25 + [1] * 25 + [2] * 3), np.r_[np.arange(25), [22] * 25, [22] * 3], np.array([6] * 25 + [0] * 25 + [3] * 3)
        out = rules.evaluate(src, src, port, np.zeros(53, int), fam)
        self.assertEqual([out["many ports"][k] for k in ("attack_minutes", "caught", "normal_minutes", "flagged")], [1, 1, 1, 0])
        self.assertEqual([out["many logins"][k] for k in ("attack_minutes", "caught", "normal_minutes", "flagged")], [1, 0, 1, 1])


class TestDrift(unittest.TestCase):
    def test_same_and_moved(self):
        g = np.random.default_rng(0)
        a, b = g.random((20000, 5)), g.random((5000, 5))
        a[:, 0] = b[:, 0] = 0   # a constant feature must not disturb
        r = Reference.fit(a)
        self.assertLess(r.psi(b).max(), .02)
        b[:, 2] += .5
        v = r.psi(b)
        self.assertGreater(v[2], .25)
        self.assertLess(np.delete(v, 2).max(), .02)
        with tempfile.TemporaryDirectory() as d:
            r.write(Path(d) / "r.npz")
            np.testing.assert_allclose(Reference.read(Path(d) / "r.npz").psi(b), v)


class TestReplay(unittest.TestCase):
    def test_nothing_is_lost(self):
        f = FakeFeed(12345, bad=(0, 5000, 12344))
        r, book, ans = replay.play(f, FakeDetector(), keep=True)
        self.assertEqual((r["received"], r["scored"], r["set_aside"], r["reasons"]["empty"]), (12345, 12342, 3, 3))
        self.assertEqual(sum(e["flows"] for e in book.entries), r["alarms"])
        self.assertEqual(sum(len(p) for _, p in ans), 12342)

    def test_slow_worker_makes_the_sender_wait(self):
        import time
        old, CFG["batch"] = CFG["batch"], 50
        try:
            r, _, _ = replay.play(FakeFeed(2000), FakeDetector(), due=np.zeros(2000), on_batch=lambda *a: time.sleep(.01))
        finally:
            CFG["batch"] = old
        self.assertEqual(r["scored"], 2000)
        self.assertGreater(r["largest_delay_s"], .2)

    def test_errors_are_not_swallowed(self):
        class Broken(FakeDetector):
            def proba(self, x):
                raise OSError("disk")
        with self.assertRaises(OSError):
            replay.play(FakeFeed(3000), Broken())


class Client:
    """Talks to the app directly, without a network or extra packages."""

    def __init__(self, app):
        self.app = app

    def ask(self, method, path, body=None, headers=None):
        import asyncio
        import json
        h, out = {"host": "127.0.0.1:8017", "content-type": "application/json", **(headers or {})}, []
        sent = iter([{"type": "http.request", "body": b"" if body is None else json.dumps(body).encode()}])

        async def receive():
            return next(sent, {"type": "http.disconnect"})

        async def send(m):
            out.append(m)
        scope = {"type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1", "method": method, "path": unquote(path), "raw_path": path.encode(), "query_string": b"", "root_path": "", "scheme": "http",
                 "headers": [(k.encode(), v.encode()) for k, v in h.items()], "server": ("127.0.0.1", 8017), "client": ("127.0.0.1", 1)}
        asyncio.run(self.app(scope, receive, send))
        text = b"".join(m.get("body", b"") for m in out)
        return SimpleNamespace(status_code=out[0]["status"], headers=dict(out[0]["headers"]), json=lambda: json.loads(text), text=text)

    def get(self, path, headers=None):
        return self.ask("GET", path, None, headers)

    def post(self, path, json, headers=None):
        return self.ask("POST", path, json, headers)


class TestServer(unittest.TestCase):
    def setUp(self):
        import server
        self.s, self.c = server, Client(server.app)

    def test_health_and_file_types(self):
        r = self.c.get("/api/health")
        self.assertEqual((r.status_code, r.json()["mode"]), (200, "lab"))
        self.assertEqual(self.s.mimetypes.guess_type("a.js")[0], "text/javascript")
        self.assertEqual(self.s.mimetypes.guess_type("a.json")[0], "application/json")

    def test_other_sites_are_rejected(self):
        for h in ({"origin": "http://evil.example"}, {"origin": "null"}, {"origin": "http://localhost:8017"}, {"origin": "http://127.0.0.1:9999"}, {"host": "evil.example"}, {}):
            self.assertEqual(self.c.post("/api/setup", json={"labels": 200}, headers=h).status_code, 403, h)
        self.assertEqual(self.c.get("/api/health", headers={"host": "evil.example"}).status_code, 403)
        ok = {"origin": "http://127.0.0.1:8017"}
        for body in ({"labels": 201}, {"labels": "200; x"}, {}, [1]):
            self.assertEqual(self.c.post("/api/setup", json=body, headers=ok).status_code, 422, body)

    def test_one_setup_at_a_time(self):
        ok, was = {"origin": "http://127.0.0.1:8017"}, self.s.work
        import threading
        go = threading.Event()
        self.s.work = lambda n: go.wait(5)
        try:
            self.assertEqual(self.c.post("/api/setup", json={"labels": 200}, headers=ok).status_code, 202)
            self.assertEqual(self.c.post("/api/setup", json={"labels": 200}, headers=ok).status_code, 409)
            self.assertEqual(self.c.get("/api/setup").json()["state"], "running")
        finally:
            go.set()
            self.s.thread.join()
            self.s.work = was
            self.s.job.clear()
            self.s.job.update(state="idle")

    def test_no_path_escapes(self):
        for p in ("/../docs/2_ARCHITECTURE.md", "/%2e%2e/docs/2_ARCHITECTURE.md", "/..%5cdocs%5c2_ARCHITECTURE.md", "/api/models"):
            self.assertIn(self.c.get(p).status_code, (400, 404, 422), p)


@unittest.skipUnless(BUILT, "models not built")
class TestReal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.pop("PHASE6_TEST_OPEN", None)
        cls.f = replay.Feed("net2017")

    def test_order_and_closed_test_part(self):
        import core6
        f = self.f
        self.assertTrue((np.diff(f.end) >= 0).all() and (f.end >= f.start).all())
        self.assertEqual(set(f.i), set(f.d.val))
        for code in NET.values():
            with self.assertRaises(AssertionError):
                core6.test(code, 0)

    def test_live_equals_batch(self):
        """Pieces of 37 flows, and the replay with batches of 1,000, against one large batch."""
        d, n = det.Detector("home"), 20000
        o = np.linspace(0, len(self.f) - 1, n).astype(int)
        x = self.f.d.rows(self.f.i[o])
        whole = d.proba(x)
        np.testing.assert_array_equal(np.concatenate([d.proba(x[i:i + 37]) for i in range(0, 3700, 37)]), whole[:3700])
        r, book, ans = replay.play(self.f, d, order=o, keep=True)
        np.testing.assert_array_equal(np.concatenate([p for _, p in ans]), whole)
        self.assertEqual(sum(e["flows"] for e in book.entries), int(det.decide(whole)["alarm"].sum()))

    def test_changed_model_file_is_refused(self):
        with tempfile.TemporaryDirectory() as t:
            raw = bytearray((DATA / "models/home.joblib").read_bytes())
            raw[len(raw) // 2] ^= 1
            (Path(t) / "home.joblib").write_bytes(raw)
            with self.assertRaises(det.Refused):
                det.load_model("home", folder=Path(t))

    def test_website_trees_equal_python(self):
        import export_site as e
        for name in CFG["models"]:
            m = det.load_model(name)[0]
            x = self.f.d.rows(self.f.i[::4000])
            np.testing.assert_allclose(e.walk(e.flat(m), x), m.predict_proba(x), rtol=0, atol=1e-14)


if __name__ == "__main__":
    unittest.main()
