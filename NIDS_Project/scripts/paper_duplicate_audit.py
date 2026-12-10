"""Repeated-row audit of the eight CICIDS2017 MachineLearningCSV files.

Reproduces the duplicate-row numbers and Table 4 of the IJSSE survey
(submission 47405). Read-only: it never modifies the input files.

Usage:  python paper_duplicate_audit.py <folder with the 8 CSV files> [output.json]

Method
- Each file is read as text (latin-1) with the csv module; column names are stripped.
- A row is fingerprinted by the MD5 digest (128-bit) of its exact cell text.
- A row is "repeated" if an identical fingerprint occurred earlier (files are
  processed in alphabetical order; the first occurrence is not counted).
- "Within one file" counts repeats of a row earlier in the same file.
- Non-finite cells: "NaN" or empty (missing) and "Infinity"/"-Infinity" (infinite).
- Variants: label included / ignored, all rows / finite rows only,
  Destination Port included / excluded.
"""
import csv, hashlib, json, sys
from collections import defaultdict, Counter
from pathlib import Path

NAN = {"", "nan", "NaN"}
INF = {"Infinity", "-Infinity", "inf", "-inf"}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main(folder, out_path):
    files = sorted(Path(folder).glob("*.pcap_ISCX.csv"))
    assert len(files) == 8, f"expected 8 CSV files, found {len(files)}"
    variants = {  # name: (keep label, finite rows only, drop Destination Port)
        "label_included": (True, False, False),
        "label_included_finite": (True, True, False),
        "label_ignored": (False, False, False),
        "label_ignored_finite": (False, True, False),
        "dst_port_excluded": (True, False, True),
        "dst_port_excluded_label_ignored": (False, False, True),
    }
    seen = {v: set() for v in variants}
    rep = {v: 0 for v in variants}
    rep_within = {v: 0 for v in variants}
    rows_used = {v: 0 for v in variants}
    labels_of_vector = defaultdict(set)   # feature-vector digest -> labels
    rows_of_vector = Counter()
    class_rows, class_rep = Counter(), Counter()
    nan_cells = inf_cells = nonfinite_rows = 0
    dupcol_identical = {}
    inventory = []
    total = 0
    for f in files:
        within = {v: set() for v in variants}
        n = 0
        with open(f, encoding="latin-1", newline="") as fh:
            r = csv.reader(fh)
            header = [c.strip() for c in next(r)]
            ip = header.index("Destination Port"); il = header.index("Label")
            fh1 = header.index("Fwd Header Length"); fh2 = len(header) - 1 - header[::-1].index("Fwd Header Length")
            same = True
            for row in r:
                if not row:
                    continue
                n += 1
                cells = row[:il] + row[il + 1:]
                lab = row[il].strip()
                nn = sum(c.strip() in NAN for c in cells); ni = sum(c.strip() in INF for c in cells)
                nan_cells += nn; inf_cells += ni
                finite = (nn + ni) == 0
                nonfinite_rows += not finite
                same &= row[fh1] == row[fh2]
                feat = "\x1f".join(cells).encode("latin-1")
                fd = hashlib.md5(feat).digest()
                labels_of_vector[fd].add(lab); rows_of_vector[fd] += 1
                noport = "\x1f".join(cells[:ip] + cells[ip + 1:]).encode("latin-1")
                for v, (keep_label, finite_only, drop_port) in variants.items():
                    if finite_only and not finite:
                        continue
                    base = noport if drop_port else feat
                    d = hashlib.md5(base + (b"\x1e" + lab.encode("latin-1") if keep_label else b"")).digest()
                    rows_used[v] += 1
                    if d in seen[v]:
                        rep[v] += 1
                        if v == "label_included":
                            class_rep[lab] += 1
                    else:
                        seen[v].add(d)
                    if d in within[v]:
                        rep_within[v] += 1
                    else:
                        within[v].add(d)
                class_rows[lab] += 1
        total += n
        dupcol_identical[f.name] = same
        inventory.append({"file": f.name, "bytes": f.stat().st_size, "rows": n, "sha256": sha256(f)})
    conflicting = [d for d, ls in labels_of_vector.items() if len(ls) > 1]
    res = {
        "total_rows": total,
        "variants": {v: {"rows_used": rows_used[v], "repeated": rep[v],
                          "repeated_pct": round(100 * rep[v] / rows_used[v], 2),
                          "within_file": rep_within[v],
                          "within_file_pct": round(100 * rep_within[v] / rows_used[v], 2),
                          "cross_file_only": rep[v] - rep_within[v]} for v in variants},
        "conflicting_feature_vectors": len(conflicting),
        "rows_in_conflicting_vectors": sum(rows_of_vector[d] for d in conflicting),
        "nan_cells": nan_cells, "inf_cells": inf_cells, "rows_with_nonfinite_values": nonfinite_rows,
        "fwd_header_length_copy_identical": dupcol_identical,
        "repeat_rate_by_class_pct": {k: round(100 * class_rep[k] / class_rows[k], 2) for k in sorted(class_rows)},
        "class_rows": dict(class_rows),
        "files": inventory,
    }
    Path(out_path).write_text(json.dumps(res, indent=2))
    print(json.dumps({k: res[k] for k in ("total_rows", "variants", "conflicting_feature_vectors",
                                         "rows_in_conflicting_vectors", "nan_cells", "inf_cells",
                                         "rows_with_nonfinite_values")}, indent=1))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "paper_duplicate_audit.json")
