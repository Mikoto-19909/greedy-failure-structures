"""Exact reconstruction from pairwise intersections, quotienting column labels only."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from itertools import combinations, combinations_with_replacement
import json
from pathlib import Path

from r3_counterexamples import switches
from r5_evidence import r2_inputs, r3_inputs, require
from r5_structure import curves, greedy, masks

EXAMPLE = ("r3-confirm-r0234", "1", "1")
MOVES = [[5, 6, 1, 10], [5, 6, 6, 3], [6, 8, 8, 2],
         [6, 8, 1, 11], [6, 9, 6, 5], [8, 9, 8, 9]]


def completions(a, n=12):
    """All column multisets with the given indexed row Gram; dimensions 3-uniform."""
    if n < 3 or any(s.bit_count() != 3 or s >> n for s in a):
        raise ValueError("expected triples within the declared universe")
    # With two bits per digit, summing the three chosen column patterns cannot carry.
    targets = [sum((row & a[j]).bit_count() << (2*j) for j in range(i))
               for i, row in enumerate(a)]

    def visit(i, cols):
        if i == len(a):
            yield tuple(sum((1 << j) for j, col in enumerate(cols) if (col >> (2*h)) & 1)
                        for h in range(len(a)))
            return
        count = Counter(cols)
        for x, y in combinations_with_replacement(sorted(count), 2):
            z = targets[i] - x - y
            if z < y or count[z] == 0:
                continue
            if (x == y and count[x] < 2) or count[z] < 1 + (y == z) + (x == z):
                continue
            remaining = list(cols)
            for v in (x, y, z):
                remaining.remove(v)
            bit = 1 << (2*i)
            yield from visit(i+1, remaining + [bit+x, bit+y, bit+z])

    yield from visit(0, [0] * n)


def patterns(a):
    """One number per column, with bit i indicating membership in row i."""
    return sorted(sum(1 << i for i, s in enumerate(a) if s & (1 << j)) for j in range(len(a)))


def summarize_case(key, a):
    n = len(a)
    reference = patterns(a)
    degrees = sorted(x.bit_count() for x in reference)
    pinned = sorted((x.bit_count(), x & 1) for x in reference)
    states = []
    for b in completions(a, n):
        columns = patterns(b)
        level = 0
        if sorted(x.bit_count() for x in columns) == degrees:
            level = 1
            if sorted((x.bit_count(), x & 1) for x in columns) == pinned:
                level = 2
        o, u = curves(b)
        g, _, _ = greedy(b)
        states.append(dict(columns=columns, level=level, O=o[4], O1=u[4], G=g[4]))
    require(sum(s["columns"] == reference for s in states) == 1, f"source missing {key}")
    question = None
    if len({s["O"] > s["O1"] for s in states}) > 1:
        for i, j, k in combinations(range(n), 3):
            bits = (1 << i) + (1 << j) + (1 << k)
            answers = {(sum(x & bits == bits for x in s["columns"]), s["O"] > s["O1"])
                       for s in states}
            if len(answers) == len({x for x, _ in answers}):
                question = [i, j, k]
                break
    return dict(key=list(key), states=states, distinguishing_triple=question)


def summarize(records):
    counters = defaultdict(Counter)
    for rec in records:
        tag = "r3_" + rec["key"][1] if len(rec["key"]) == 3 else "r2"
        for level, what in enumerate(("gram", "degrees", "pinned")):
            matches = [s for s in rec["states"] if s["level"] >= level]
            require(matches, "empty reconstruction")
            c = counters[tag + "_" + what]
            c["n"] += 1
            c["count_" + str(len(matches))] += 1
            for name in ("O", "O1", "G"):
                c[f"amb_{name}"] += int(len({s[name] for s in matches}) > 1)
            for name, key in (("first", "O1"), ("final", "G")):
                values = [s["O"] > s[key] for s in matches]
                c[name + "_min"] += int(all(values))
                c[name + "_max"] += int(any(values))
    return dict(counters)


def example(rows):
    a = masks(rows, 12, 3)
    after = a
    for move in MOVES:
        after = next(b for op, b in switches(after, 12) if op == move)
    other = [[i for i in range(12) if s & (1 << i)] for s in after]
    require(rows[0] == other[0] and all((x & y).bit_count() == (z & w).bit_count()
            for (x, z), (y, w) in combinations(zip(a, after), 2)), "example changed its Gram")
    return dict(key=list(EXAMPLE), source=rows, switches=MOVES, alternative=other)


def run(path):
    path.mkdir(parents=True, exist_ok=False)
    records = []
    with (path / "projections.jsonl").open("x", encoding="utf-8") as stream:
        for key, rows, _ in r3_inputs():
            if key == EXAMPLE:
                (path / "witness.json").write_text(json.dumps(example(rows), indent=2) + "\n",
                                                  encoding="utf-8")
            rec = summarize_case(key, masks(rows, 12, 3))
            records.append(rec)
            print(json.dumps(rec, separators=(",", ":")), file=stream)
        for name, n, d, rows, _ in r2_inputs():
            if d == 3:
                rec = summarize_case((name,), masks(rows, n, d))
                records.append(rec)
                print(json.dumps(rec, separators=(",", ":")), file=stream)
    summary = summarize(records)
    (path / "summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n",
                                       encoding="utf-8")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    print(json.dumps(run(parser.parse_args().output), indent=2))
