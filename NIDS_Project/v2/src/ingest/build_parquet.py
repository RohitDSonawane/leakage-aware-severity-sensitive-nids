"""Convert one dataset to Parquet, one file per CSV, without changing any value.

Completely blank CSV rows (O17L has 288,602) are dropped and counted.

Usage: python build_parquet.py R17|W17|O17|O17L
Reads CSVs straight from the zip in blocks, so memory use stays small.
"""
import json
import sys
import zipfile

import pyarrow as pa
import pyarrow.compute as pcm
import pyarrow.csv as pc
import pyarrow.parquet as pq

from common import CONFIG, INTERIM, RENAME, TEXT, V2


def header_of(fh):
    names, seen = [], {}
    for c in fh.readline().decode("latin-1").strip("\r\n").split(","):
        c = c.strip().lstrip("ï»¿").strip('"')
        c = RENAME.get(c, c)
        seen[c] = seen.get(c, 0) + 1
        names.append(c if seen[c] == 1 else f"{c}.{seen[c] - 1}")
    return names


def convert(opener, stem, out):
    with opener() as fh:
        names = header_of(fh)
    types = {n: pa.string() if n in TEXT else pa.float64() for n in names}
    with opener() as fh:
        reader = pc.open_csv(
            fh,
            read_options=pc.ReadOptions(column_names=names, skip_rows=1, block_size=16 << 20, encoding="latin-1"),
            convert_options=pc.ConvertOptions(column_types=types, null_values=[""], strings_can_be_null=False))
        rows = blank = 0
        with pq.ParquetWriter(out / f"{stem}.parquet", reader.schema, compression="zstd") as w:
            for batch in reader:
                empty = pcm.equal(batch["Label"], "")
                if pcm.any(empty).as_py():
                    gone = batch.filter(empty)
                    for c in gone.columns:  # refuse to drop a row that holds anything
                        assert c.null_count == len(c) or pa.types.is_string(c.type) and pcm.all(pcm.equal(c, "")).as_py()
                    blank += len(gone)
                    batch = batch.filter(pcm.invert(empty))
                w.write_batch(batch)
                rows += batch.num_rows
    return {"file": stem, "rows": rows, "blank": blank, "columns": names}


def main(code):
    cfg, out = CONFIG[code], INTERIM / code
    out.mkdir(parents=True, exist_ok=True)
    if "zip" in cfg:
        z = zipfile.ZipFile(V2 / cfg["zip"])
        items = [(lambda n=n: z.open(n), n.split("/")[-1][:-4]) for n in sorted(z.namelist())
                 if n.lower().endswith(".csv") and "__MACOSX" not in n]
    else:
        items = [(lambda p=p: open(p, "rb"), p.name[:-4]) for p in sorted((V2 / cfg["folder"]).glob("*.csv"))]
    info = []
    for opener, stem in items:
        info.append(convert(opener, stem, out))
        print(code, stem, info[-1]["rows"], "rows", info[-1]["blank"], "blank dropped", len(info[-1]["columns"]), "columns", flush=True)
    assert len({tuple(i["columns"]) for i in info}) == 1, "files do not share the same columns"
    (out / "ingest.json").write_text(json.dumps(
        {"rows": sum(i["rows"] for i in info), "blank_rows_dropped": sum(i["blank"] for i in info), "columns": info[0]["columns"],
         "files": {i["file"]: i["rows"] for i in info}}, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1])
