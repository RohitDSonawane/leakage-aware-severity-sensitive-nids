"""Refit saved cells and compare with the stored test scores. Changes no result.

Usage: python reproduce.py O17L P1 0 RF     Logs its opening of the test part like final.py.
"""
import json
import sys

import numpy as np

from core import RES, X, Cell, confusion, fit, proba, scores
from final import open_test, setting

if __name__ == "__main__":
    code, protocol, repeat, model = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
    open_test()
    c = Cell(code, protocol, repeat)
    _, x, y = c.training(X["train_rows"])
    te = c.test_rows()
    m = fit(model, setting(code, protocol, repeat, model), x, y, 10 * repeat, "none")
    new = scores(confusion(c.y[te], proba(m, c.rows(te)).argmax(1)))
    old = json.loads((RES / "final" / f"{code}_{protocol}_r{repeat}.json").read_text(encoding="utf-8"))[model]
    same = np.array_equal(new["confusion"], old["confusion"])
    print(code, protocol, repeat, model, "identical" if same else "DIFFERENT", old["macro_f1"], new["macro_f1"])
    sys.exit(not same)
