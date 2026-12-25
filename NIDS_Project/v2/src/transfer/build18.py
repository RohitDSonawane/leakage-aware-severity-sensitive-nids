"""Convert the ten 2018 CSV files to Parquet, three at a time. Restartable.

Usage: python build18.py check   read every file to the end and compare its CRC-32
       python build18.py         convert
"""
import json
import sys
import zipfile
from multiprocessing import Pool
from pathlib import Path

SRC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SRC / "ingest"))
from build_parquet import convert
from common import CONFIG, INTERIM, V2

CFG, OUT = CONFIG["R18"], INTERIM / "R18"


def one(name):
    stem = name.split("/")[-1][:-4]
    done = OUT / f"{stem}.json"
    if not done.exists():
        z = zipfile.ZipFile(V2 / CFG["zip"])
        info = convert(lambda: z.open(name), stem, OUT)
        done.write_text(json.dumps(info), encoding="utf-8")
        print(stem, info["rows"], "rows", info["blank"], "blank", flush=True)
    return json.loads(done.read_text(encoding="utf-8"))


def check(name):
    with zipfile.ZipFile(V2 / CFG["zip"]).open(name) as f:
        while f.read(1 << 24):
            pass
    return name


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(V2 / CFG["zip"]) as z:
        names = [i.filename for i in sorted(z.infolist(), key=lambda i: -i.file_size) if i.filename.startswith(CFG["folder_in_zip"])]
        official = json.loads((V2 / "results/phase6/official_r18_files.json").read_text(encoding="utf-8"))
        assert {n.split("/")[-1]: {"bytes": z.getinfo(n).file_size, "crc32": f"{z.getinfo(n).CRC:08x}"} for n in names} == official
    with Pool(3) as p:
        if "check" in sys.argv:
            for n in p.imap_unordered(check, names):
                print("CRC ok", n, flush=True)
        else:
            info = p.map(one, names, chunksize=1)
            assert len({tuple(i["columns"]) for i in info}) == 1
            print(sum(i["rows"] for i in info), "rows")
