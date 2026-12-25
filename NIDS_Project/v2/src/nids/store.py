"""Saves alert entries, rule hits and counters in SQLite, so that a restart loses nothing."""
import sqlite3

COLS = ("id", "src", "dst", "family", "first", "last", "flows", "score", "sure", "seriousness")


class Store:
    def __init__(self, path):
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.executescript(f"""PRAGMA journal_mode=WAL;
            CREATE TABLE IF NOT EXISTS alerts (run TEXT, {', '.join(COLS)}, PRIMARY KEY (run, id));
            CREATE TABLE IF NOT EXISTS rules (run TEXT, rule, src, dst, minute, PRIMARY KEY (run, rule, src, dst, minute));
            CREATE TABLE IF NOT EXISTS counts (run TEXT PRIMARY KEY, received, scored, set_aside);""")

    def write(self, run, entries=(), hits=(), counts=None):
        """All or nothing: one transaction per batch."""
        with self.db:
            self.db.executemany(f"INSERT OR REPLACE INTO alerts VALUES (?{', ?' * len(COLS)})", [(run, *(e[c] for c in COLS)) for e in entries])
            self.db.executemany("INSERT OR IGNORE INTO rules VALUES (?, ?, ?, ?, ?)", [(run, *h) for h in hits])
            if counts:
                self.db.execute("INSERT OR REPLACE INTO counts VALUES (?, ?, ?, ?)", (run, *counts))

    def alerts(self, run, limit=-1):
        q = f"SELECT {', '.join(COLS)} FROM alerts WHERE run = ? ORDER BY seriousness DESC, score DESC, flows DESC, id LIMIT ?"
        return [dict(zip(COLS, r)) | {"sure": bool(r[COLS.index("sure")])} for r in self.db.execute(q, (run, limit))]

    def counts(self, run):
        return self.db.execute("SELECT received, scored, set_aside FROM counts WHERE run = ?", (run,)).fetchone()

    def rule_hits(self, run):
        return self.db.execute("SELECT rule, src, dst, minute FROM rules WHERE run = ? ORDER BY minute", (run,)).fetchall()

    def close(self):
        self.db.close()
