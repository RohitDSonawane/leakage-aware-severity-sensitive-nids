"""Collects acceptance tests 1, 3, 5, 6 and 7 of Showcase/docs/2_ARCHITECTURE.md into results/phase8/acceptance.json.

python acceptance.py     after the opening and the soak run; runs all unit tests and checks earlier checksums
"""
import subprocess
import sys
from datetime import datetime

from base import RES, V2, load, save, sha256

KNOWN = {"phase6b: src/transfer/analyse6b.py": "import lines swapped after the final run; disclosed in Phase6B_Adaptation_Report.md"}


def path_of(phase, key):
    if (V2 / key).suffix:
        return V2 / key
    return V2 / f"results/{phase}/{key}.json" if key.startswith("tune/") else V2 / f"data/splits/{key.split('/')[1]}.parquet"


def frozen():
    n, changed = 0, []
    for phase in ("phase5", "phase6", "phase6b"):
        for k, v in load(V2 / f"results/{phase}/freeze.json")["sha256"].items():
            n, p = n + 1, path_of(phase, k)
            if not p.exists() or sha256(p) != v:
                changed.append(f"{phase}: {k}")
    return {"checked": n, "changed": changed, "known": KNOWN, "passed": set(changed) <= set(KNOWN)}


def unit(pattern, *names):
    """Runs tests in their own process and reads the summary that unittest prints."""
    args = ["-m", "unittest", "-v", *names] if names else ["-m", "unittest", "discover", "-v", "-s", "tests", "-p", pattern]
    r = subprocess.run([sys.executable, *args], cwd=V2 if not names else V2 / "tests", capture_output=True, text=True, encoding="utf-8", errors="replace")
    lines = r.stderr.splitlines()
    ran = next((int(q.split()[1]) for q in lines if q.startswith("Ran ")), 0)
    return {"ran": ran, "outcome": lines[-1] if lines else "no output", "failed": [q for q in lines if q.startswith(("FAIL:", "ERROR:"))], "skipped": sum("skipped" in q for q in lines if " ... " in q), "passed": r.returncode == 0 and ran > 0}


def main():
    op, soak = load(RES / "opening.json"), load(RES / "soak.json")
    old = [unit(p.name) | {"file": p.name} for p in sorted((V2 / "tests").glob("test_*.py")) if p.name != "test_nids.py"]
    new, bad, fz = unit("test_nids.py"), unit("", "test_nids.TestInput", "test_nids.TestLoader", "test_nids.TestReal.test_changed_model_file_is_refused"), frozen()
    out = {
        "1": {"test": "The three models reproduce the saved Phase 6 and 6B confusion matrices exactly", "passed": len(op["proof"]) == 4 and all(p["confusion_identical"] and p["alarms_identical"] for p in op["proof"]), "details": op["proof"]},
        "3": {"test": "Live and batch scoring in Python are identical", "passed": len(op["live_equals_batch"]) == 4 and all(p["identical"] and not p["different_decisions"] for p in op["live_equals_batch"]),
              "details": [{k: p[k] for k in ("model", "network", "flows", "identical", "different_decisions")} for p in op["live_equals_batch"]]},
        "5": {"test": "A 30-minute replay loses no flow; the busiest 10 seconds (8,522 flows) keep up",
              "passed": soak["minutes"] >= 30 and soak["lost"] == 0 and soak["burst"]["scored"] == soak["burst"]["flows"] >= 8522 and soak["burst"]["largest_delay_s"] < 1, "keeping up means": "no flow waited more than a second",
              "details": {k: soak[k] for k in ("minutes", "flows", "lost", "flows_per_second_asked", "largest_delay_s", "burst")}},
        "6": {"test": "Damaged input, a wrong checksum and a wrong flow tool are handled or refused", "passed": bad["passed"], "details": bad},
        "7": {"test": "All 45 earlier tests pass and earlier frozen files are unchanged", "passed": all(q["passed"] for q in old) and sum(q["ran"] for q in old) == 45 and fz["passed"] and not fz["changed"],
              "passed_except_known_mismatch": all(q["passed"] for q in old) and sum(q["ran"] for q in old) == 45 and fz["passed"], "details": {"earlier_tests": old, "phase8_tests": new, "frozen": fz}}}
    save(RES / "acceptance.json", {"run_at": datetime.now().isoformat(timespec="seconds"), "tests": out, "not_here": "2, 4, 8, 9 and 10 concern the website"}, 1)
    for k, v in out.items():
        print(k, "PASSED" if v["passed"] else "FAILED", v["test"], v.get("passed_except_known_mismatch", ""))
    print(sum(q["ran"] for q in old), "earlier tests,", new["ran"], "new tests:", new["outcome"], "| frozen files changed:", fz["changed"])


if __name__ == "__main__":
    main()
