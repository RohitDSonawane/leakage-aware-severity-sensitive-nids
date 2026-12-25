"""Expected cost per flow from a confusion matrix, Eq. (2) of the paper."""
import json
import sys
from itertools import combinations
from pathlib import Path

import numpy as np

SRC = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(SRC / "experiments"), str(SRC / "selection")]
from core import FAMILIES, SCORED, V2, macro_f1

S = json.loads((V2 / "configs/severity.json").read_text(encoding="utf-8"))
ATT = [i for i in SCORED if i]
INF = FAMILIES.index("Infiltration")
PAIRS = list(combinations(range(4), 2))


def miss_costs(position, bands=None):
    b = {**S["family_band"], **(bands or {})}
    lo_hi = {k: S["bands"][v] for k, v in b.items()}
    return np.array([0.] + [lo_hi[f][0] * (lo_hi[f][1] / lo_hi[f][0]) ** position for f in FAMILIES[1:]])


def matrix(miss, wrong=None):
    wrong = S["wrong_family_cost"] if wrong is None else wrong
    n = len(FAMILIES)
    c = np.full((n, n), float(wrong))
    c[:, 0], c[0] = miss, 1
    np.fill_diagonal(c, 0)
    return c


def every_mistake():
    return 1. - np.eye(len(FAMILIES))


def inverse_frequency(cm):
    n = np.maximum(cm.sum(1), 1)
    return every_mistake() * (n[0] / n)[:, None]


def priors(rate, mix=None, infiltration=0.0):
    """mix: relative shares of the nine families (benign ignored); default equal over the six scored attacks."""
    m = np.zeros(len(FAMILIES))
    m[ATT] = 1 if mix is None else np.asarray(mix, float)[ATT]
    m = m / m.sum() * (1 - infiltration)
    m[INF] = infiltration
    p = rate * m
    p[0] = 1 - rate
    return p


def expected(cm, prior, cost):
    cm = np.asarray(cm, float)
    n = cm.sum(1)
    assert (n[prior > 0] > 0).all(), "a family with a share has no flows"
    return float((prior[:, None] * cm / np.maximum(n, 1)[:, None] * cost).sum())


def alarm_matrix(caught, flows):
    """Alarm yes/no as a confusion matrix: caught attacks sit on the diagonal, false alarms in one attack column."""
    caught, flows = np.asarray(caught, float), np.asarray(flows, float)
    c = np.diag(caught)
    c[:, 0] = flows - caught
    c[0] = 0
    c[0, 0], c[0, 1] = flows[0] - caught[0], caught[0]
    return c


def reversed_pair(score, cost, a, b):
    """True if the model with the higher score is the more expensive one."""
    return (score[a] - score[b]) * (cost[a] - cost[b]) > 0


def accuracy(cm):
    return np.trace(cm) / cm.sum()
