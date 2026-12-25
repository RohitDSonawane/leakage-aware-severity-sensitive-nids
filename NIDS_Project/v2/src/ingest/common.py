"""Shared definitions for Phase 2: column roles, label names and families."""
import hashlib
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

V2 = Path(__file__).resolve().parents[2]
CONFIG = json.loads((V2 / "configs" / "datasets.json").read_text(encoding="utf-8"))
INTERIM = V2 / "data" / "interim"

# Older releases use longer names; build_parquet.py applies this to every dataset.
RENAME = {"Source IP": "Src IP", "Destination IP": "Dst IP", "Source Port": "Src Port", "Destination Port": "Dst Port"}
TEXT = {"Flow ID", "Src IP", "Dst IP", "Timestamp", "Label"}
# Never model features (plan, Section 5).
NOT_FEATURES = TEXT | {"id", "Src Port", "Attempted Category", "source_file"}
PORT = "Dst Port"

FAMILY = [  # first match wins; applied to the lower-case label
    ("benign", "Benign"), ("ddos", "DDoS"), ("heartbleed", "Heartbleed"), ("dos", "DoS"),
    ("patator", "Brute Force"), ("web attack", "Web Attack"), ("bot", "Bot"),
    ("portscan", "Port Scan"), ("port scan", "Port Scan"), ("infiltration", "Infiltration"),
    ("bruteforce", "Brute Force"),  # 2018 names: FTP-BruteForce, SSH-BruteForce
]


def clean_label(s):
    """Normalise dashes, damaged characters and spaces. Keeps '- Attempted'."""
    s = re.sub(r"[\u2013\u2014\ufffd\x96]|ï¿½|â€“", "-", str(s))
    s = re.sub(r"\s*-\s*Attempted$", " - Attempted", s.strip(), flags=re.I)
    return re.sub(r"\s+", " ", s)


def is_attempted(label):
    return label.endswith(" - Attempted")


def family(label):
    low = label.lower()
    for key, fam in FAMILY:
        if key in low:
            return fam
    raise ValueError(f"no family for label {label!r}")


def day_of(stem):
    """Capture day from a file name. O17L splits Thursday and Friday into parts."""
    return re.split(r"[-.]", stem)[0].lower()


def parse_times(s, code):
    """Timestamps as datetimes, in each release's own clock (no zone shift)."""
    if code == "R17":
        return pd.to_datetime(s, format="%Y-%m-%d %H:%M:%S.%f")
    if code == "W17":
        return pd.to_datetime(s, format="%d/%m/%Y %I:%M:%S %p")
    # O17L: 12-hour clock without AM/PM, mostly without seconds. Capture ran in
    # working hours, so hours 1 to 7 are afternoon and 8 to 12 stay as written.
    s = pd.Series(s)
    t = pd.to_datetime(s.where(s.str.count(":") == 2, s + ":00"), format="%d/%m/%Y %H:%M:%S")
    assert t.dt.hour.between(1, 12).all(), "unexpected hour in 12-hour timestamps"
    return t + pd.to_timedelta(np.where(t.dt.hour < 8, 12, 0), unit="h")


def feature_columns(columns):
    return [c for c in columns if c not in NOT_FEATURES]


def row_digests(x):
    """128-bit digest of each row's exact float64 values (-0.0 = 0.0, one NaN)."""
    x = np.ascontiguousarray(x, dtype=np.float64) + 0.0
    x[np.isnan(x)] = np.nan
    w = x.shape[1] * 8
    buf = memoryview(x).cast("B")
    out = b"".join(hashlib.blake2b(buf[i:i + w], digest_size=16).digest()
                   for i in range(0, len(buf), w))
    return np.frombuffer(out, dtype="V16")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()
