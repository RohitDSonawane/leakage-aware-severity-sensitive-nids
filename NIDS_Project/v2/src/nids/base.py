"""Shared paths, settings and small helpers of the Phase 8 engine. Importing this opens no data."""
import importlib.util
import json
import os
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(SRC / k) for k in ("transfer", "severity")]
from core6 import FAMILIES, NAMES, SCORED, V2, WINDOWS, macro_f1
from common import sha256

CFG = json.loads((V2 / "configs/nids.json").read_text(encoding="utf-8"))
ROOT = V2.parents[1]
RES, DATA, SITE = V2 / "results/phase8", V2 / "data/nids", ROOT / "Showcase/site"
FIXTURES = ROOT / "Showcase/tests/fixtures"
NET, SPLIT, SIX = CFG["networks"], CFG["split"], [i for i in SCORED if i]


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def save(p, v, indent=None):
    """Write beside the target and swap, so a reader never sees half a file."""
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    t = p.with_suffix(p.suffix + ".part")
    text = json.dumps(v, indent=indent, ensure_ascii=False, separators=None if indent else (",", ":"), allow_nan=False)
    t.write_text(text, encoding="utf-8", newline="\n")
    os.replace(t, p)


def presentation():
    """Presentation/src/data.py reads its numbers from the saved results; loaded by path, as `data` is a common name."""
    s = importlib.util.spec_from_file_location("presentation_data", ROOT / "Presentation/src/data.py")
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m.main()
