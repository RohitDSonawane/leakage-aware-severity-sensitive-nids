"""Genetic search for one repeat and one data version.

Usage: python ga.py O17L|R17 repeat [size] [--generations N]
Saves after every generation and continues from there if started again.
"""
import argparse
import json
import os
import pickle
import time

import numpy as np
from joblib import Parallel, delayed
from sklearn.ensemble import RandomForestClassifier

from lib import CFG, OUT, SCORED, Data, confusion, macro_f1, shared_features

G = CFG["ga"]


def repair(genes, k, rng):
    on = np.flatnonzero(genes)
    if len(on) > k:
        genes[rng.choice(on, len(on) - k, replace=False)] = False
    elif len(on) < k:
        genes[rng.choice(np.flatnonzero(~genes), k - len(on), replace=False)] = True
    return genes


def cross(a, b, k, rng):
    take = rng.random(len(a)) < .5
    return repair(np.where(take, a, b), k, rng), repair(np.where(take, b, a), k, rng)


def mutate(genes, rng):
    genes = genes.copy()
    genes[rng.choice(np.flatnonzero(genes))], genes[rng.choice(np.flatnonzero(~genes))] = False, True
    return genes


def inner_folds(conv, y, rng):
    """Whole conversations to inner folds, balanced by each conversation's rarest family."""
    size = np.bincount(y)
    u, inv = np.unique(conv, return_inverse=True)
    rare = np.full(len(u), len(y) + 1)
    np.minimum.at(rare, inv, size[y])
    order = np.lexsort((rng.random(len(u)), rare))
    fold = np.empty(len(u), np.int8)
    fold[order] = np.arange(len(u)) % G["inner_folds"]
    return fold[inv]


class Fitness:
    def __init__(self, x, y, w, fold, seed, jobs):
        self.parts = [(np.asfortranarray(x[fold != f]), y[fold != f], np.asfortranarray(x[fold == f]), y[fold == f], w[fold == f]) for f in range(G["inner_folds"])]
        self.seed, self.jobs, self.seen = seed, jobs, {}

    def one(self, cols, f):
        xa, ya, xb, yb, wb = self.parts[f]
        m = RandomForestClassifier(**G["fitness_model"], random_state=self.seed + f, n_jobs=1).fit(xa[:, cols], ya)
        return macro_f1(confusion(yb, m.predict(xb[:, cols]), wb))

    def __call__(self, pop):
        new = {p.tobytes(): np.flatnonzero(p) for p in pop if p.tobytes() not in self.seen}
        if new:
            out = Parallel(self.jobs, prefer="threads")(delayed(self.one)(c, f) for c in new.values() for f in range(G["inner_folds"]))
            for i, key in enumerate(new):
                self.seen[key] = float(np.mean(out[i * G["inner_folds"]:(i + 1) * G["inner_folds"]]))
        return np.array([self.seen[p.tobytes()] for p in pop])


def next_generation(pop, fit, k, rng):
    new = [pop[i] for i in np.argsort(-fit, kind="stable")[:G["elites"]]]
    pick = lambda: pop[max(rng.choice(len(pop), G["tournament"], replace=False), key=lambda i: fit[i])]
    while len(new) < len(pop):
        a, b = pick(), pick()
        if rng.random() < G["crossover"]:
            a, b = cross(a, b, k, rng)
        for c in (a, b):
            new.append(mutate(c, rng) if rng.random() < G["mutation"] else c)
    return new[:len(pop)]


def main(code, repeat, k, generations, jobs):
    name = f"ga_{code}_r{repeat}_k{k}"
    done, state_file = OUT / "runs" / f"{name}.json", OUT / "runs" / f"{name}.pkl"
    if done.exists():
        return print(name, "already done")
    d = Data(code, repeat)
    pick, w = d.sample(G["sample_rows"], repeat, 100)
    x, y = np.asarray(d.X[pick]), d.y[pick]
    seed = CFG["seed"] % 100000 + 1000 * repeat
    fold = inner_folds(d.conv[pick], y, np.random.default_rng(seed))
    fitness, p = Fitness(x, y, w, fold, seed, jobs), x.shape[1]
    state = None
    if state_file.exists():
        try:
            state = pickle.loads(state_file.read_bytes())
        except (pickle.UnpicklingError, EOFError):  # damaged by a power loss: same seed, so start again
            state_file.replace(state_file.with_suffix(".damaged"))
            print(name, "saved state damaged, starting again", flush=True)
    if state:
        rng, pop, history, stale, fitness.seen = state
    else:
        rng = np.random.default_rng(seed)
        pop, history, stale = [repair(np.zeros(p, bool), k, rng) for _ in range(G["population"])], [], 0
    fit = fitness(pop)
    while True:
        t = time.time()
        if history:
            if len(history) >= generations or stale >= G["patience"]:
                break
            pop = next_generation(pop, fit, k, rng)
            fit = fitness(pop)
        best = float(fit.max())
        stale = stale + 1 if history and best <= history[-1]["best"] + 1e-12 else 0
        history.append({"best": best, "mean": float(fit.mean()), "seconds": round(time.time() - t, 1), "evaluated": len(fitness.seen)})
        tmp = state_file.with_suffix(".tmp")
        with open(tmp, "wb") as fh:
            fh.write(pickle.dumps((rng, pop, history, stale, fitness.seen)))
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, state_file)
        print(name, len(history), history[-1], flush=True)
    names, cols = shared_features(), np.flatnonzero(pop[int(np.argmax(fit))])
    done.write_text(json.dumps({"code": code, "repeat": repeat, "k": k, "columns": cols.tolist(), "features": [names[c] for c in cols],
                                "fitness": float(fit.max()), "history": history}, indent=1), encoding="utf-8")


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("code"); a.add_argument("repeat", type=int); a.add_argument("size", type=int, nargs="?", default=CFG["main_size"])
    a.add_argument("--generations", type=int, default=G["generations"]); a.add_argument("--jobs", type=int, default=10)
    a = a.parse_args()
    main(a.code, a.repeat, a.size, a.generations, a.jobs)
