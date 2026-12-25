"""Joins alarms into alert entries: same source, target and family, the next flow at most 60 seconds after the last.

Time is the moment a flow ended, because only then can it be judged. An entry keeps its highest score. It counts
as sure if at least one of its flows was. Ranking: seriousness, then score, then size.
"""
from base import CFG


class AlertBook:
    def __init__(self, gap=CFG["gap_seconds"], seriousness=CFG["seriousness"]):
        self.gap, self.serious, self.entries, self.open = gap, seriousness, [], {}

    def add(self, src, dst, family, t, score, sure):
        """Flows must come in time order. Returns the entry and whether it is new."""
        k = (src, dst, family)
        e = self.open.get(k)
        new = e is None or t - e["last"] > self.gap
        if new:
            e = self.open[k] = {"id": len(self.entries), "src": src, "dst": dst, "family": family, "first": t, "last": t, "flows": 0, "score": score, "sure": False, "seriousness": self.serious[family]}
            self.entries.append(e)
        e["last"], e["flows"], e["score"], e["sure"] = t, e["flows"] + 1, max(e["score"], score), e["sure"] or bool(sure)
        return e, new

    def ranked(self, limit=None):
        return sorted(self.entries, key=lambda e: (-e["seriousness"], -e["score"], -e["flows"]))[:limit]
