"""Loads a trained model safely and turns flows into decisions: attack or not, then the probable family.

A saved model can run code when it is opened. load_model() therefore compares the flow tool and the
SHA-256 with our record (results/phase8/models.json) BEFORE the file is unpickled.
"""
import io
from hashlib import sha256 as digest

import joblib
import numpy as np

from base import CFG, DATA, FAMILIES, NAMES, RES, load

RECORD = RES / "models.json"


class Refused(ValueError):
    """The model or the input must not be used."""


def load_model(name, flow_tool=CFG["flow_tool"], folder=DATA / "models", record=None):
    m = (record or load(RECORD))["models"].get(name)
    if m is None:
        raise Refused(f"no recorded model called {name!r}")
    if m["flow_tool"] != flow_tool:
        raise Refused(f"the model needs flows from {m['flow_tool']!r}, not {flow_tool!r}")
    if m["features"] != NAMES or m["families"] != FAMILIES:
        raise Refused("the model was trained on other features or families")
    raw = (folder / m["file"]).read_bytes()   # check and open the same bytes, so the file cannot change in between
    if digest(raw).hexdigest() != m["sha256"]:
        raise Refused(f"checksum of {m['file']} is not the recorded one")
    return joblib.load(io.BytesIO(raw)), m


def decide(p, level=None, sure=CFG["sure"]):
    """p: probabilities, one row per flow. level None = normal setting (the most probable family decides)."""
    p = np.asarray(p, np.float64)
    score, family = 1 - p[:, 0], p[:, 1:].argmax(1) + 1
    alarm = p.argmax(1) != 0 if level is None else score > level
    share = np.divide(p[np.arange(len(p)), family], score, out=np.zeros(len(p)), where=score > 0)
    return {"alarm": alarm, "score": score, "family": family, "sure": share >= sure}


class Detector:
    def __init__(self, name="home", network=None, level=None, **kw):
        """level: None, or a key such as "0.01" that was set on `network`."""
        self.model, self.about = load_model(name, **kw)
        if level is not None and (network not in self.about["levels"] or level not in self.about["levels"][network]):
            raise Refused(f"no alarm level {level!r} was set on {network!r} for {name!r}")
        self.name, self.level = name, None if level is None else self.about["levels"][network][level]

    def proba(self, x):
        return self.model.predict_proba(x) if len(x) else np.zeros((0, len(FAMILIES)))

    def decide(self, p):
        return decide(p, self.level)

    def __call__(self, x):
        return self.decide(self.proba(x))
