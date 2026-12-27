"""Independent check of the finite degree-window result. Requires z3-solver for completeness."""
from __future__ import annotations

import argparse
from collections import Counter
from itertools import combinations, product
import json
from pathlib import Path

from r5_evidence import require
from validate_counterexamples import compare
from validate_r5_mechanisms import decompose


def check_tail(h, rows):
    require(type(rows) is list and len(rows) == 11 and
            all(type(x) is int and 0 <= x < 512 for x in rows), "invalid residual indices")
    require(rows[:2] == [7, {1: 25, 2: 11, 3: 7}[h]] and
            all(x.bit_count() == 2 for x in rows[2:]), "unexpected residual shape")
    require(all(2 <= sum(m >> i & 1 for m in rows) <= 4 for i in range(9)), "bad degrees")
    require(all((x | y | z).bit_count() <= 6 for x, y, z in combinations(rows, 3)),
            "excessive residual union")


def exhaustive(h, solutions):
    """Can a multiset of 9 more residual rows avoid the entire enumerated list?"""
    import z3

    a, b = 7, {1: 25, 2: 11, 3: 7}[h]
    # Enumerate row types using subsets of the 9 exterior vertices, including empty.
    def permitted(x, y):
        return (x.bit_count() < 3 or y.bit_count() < 3 or (x & y).bit_count() >= h)
    pool = [m for m in range(512) if m.bit_count() <= 3 and (a|b|m).bit_count() <= 6
            and permitted(a, m) and permitted(b, m)]
    s = z3.SolverFor("QF_FD")
    s.set(timeout=180_000, random_seed=0)
    # Nonempty types can occur at most four times by the column-degree constraint.
    # A unary counter z[m][i] means that the row occurs at least i+1 times.
    z = {m: [z3.Bool(f"r{m}_{i}") for i in range(4 if m else 9)] for m in pool}
    for row in z.values():
        s.add(*(z3.Implies(x, y) for x, y in zip(row[1:], row)))
    s.add(z3.PbEq([(v, 1) for row in z.values() for v in row], 9))
    s.add(z3.PbGe([(v, m.bit_count()) for m in pool if m for v in z[m]], 18))
    for i in range(9):
        count = (a >> i & 1) + (b >> i & 1)
        terms = [(v, 1) for m in pool if m >> i & 1 for v in z[m]]
        s.add(z3.PbLe(terms, 4-count), z3.PbGe(terms, 2-count))
    blocked = set()
    for x, y in combinations(pool, 2):
        if not permitted(x, y) or max((x|y|a).bit_count(), (x|y|b).bit_count()) > 6:
            s.add(z3.Or(z3.Not(z[x][0]), z3.Not(z[y][0])))
            blocked.add((x, y))
    for x, y, w in combinations(pool, 3):
        if ((x|y|w).bit_count() > 6 and (x, y) not in blocked and (x, w) not in blocked
                and (y, w) not in blocked):
            s.add(z3.Or(z3.Not(z[x][0]), z3.Not(z[y][0]), z3.Not(z[w][0])))
    # Repeated types cannot introduce a union of size >6 on their own.
    for rows in solutions:
        freq = Counter(rows[2:])
        # Since the total is exactly nine this excludes precisely this multiset.
        s.add(z3.Or(*(z3.Not(z[m][t-1]) for m, t in freq.items())))
    result = s.check()
    require(result == z3.unsat, f"missing residual solution or incomplete Z3 check: {h}, {result}")


def ordered_colorings():
    # Lexicographically least label for each partition under all six permutations.
    return [c for c in product(range(3), repeat=9) if c[0] == 0 and
            c.count(0) == c.count(1) == c.count(2) == 3 and c.index(1) < c.index(2)]


def unclassified(graph, colors):
    points = [set(i for i in range(9) if m >> i & 1) for m in graph]
    # No four-row set hitting at least eleven points can contain g (O1 <= 9).
    cost = []
    for indices in combinations(range(11), 4):
        got = len(set().union(*(points[i] for i in indices)))
        if got >= 8:
            cost.append((indices, got))
    for c in colors:
        bits = (0, 0, *(1 << (v+9) for v in c))
        if any(got + (bits[i] | bits[j] | bits[k] | bits[l]).bit_count() >= 11
               for (i, j, k, l), got in cost):
            continue
        yield (3584, *(a | b for a, b in zip(graph, bits, strict=True)))


def verify_critical(rows, reported):
    sets = [{j for j in range(12) if m >> j & 1} for m in rows]
    expected = sorted(map(list, decompose(sets, 12)))
    require(expected, "missing Gram reconstruction")
    compare(reported, expected)
    for cols in expected:
        alt = [{j for j, col in enumerate(cols) if col >> i & 1} for i in range(12)]
        best = forced = 0
        for i, j, k, l in combinations(range(12), 4):
            f = len(alt[i] | alt[j] | alt[k] | alt[l])
            best = max(best, f)
            if i == 0:
                forced = max(forced, f)
        require((best, forced) == (10, 9), f"unexpected (O,O1): {cols}")
    return len(expected)


def verify(path):
    data = json.loads((path / "residuals.json").read_text(encoding="utf-8"))
    require(set(data) == {"1", "2", "3"}, "missing residual class")
    critical = {}
    with (path / "critical.jsonl").open(encoding="utf-8") as file:
        for line in file:
            rows, alts = json.loads(line)
            require(len(rows) == 12 and all(type(r) is int and 0 <= r < 4096 for r in rows)
                    and tuple(rows) not in critical, "bad or duplicate critical input")
            critical[tuple(rows)] = alts
    colors = ordered_colorings()
    counts = {}
    for h in (1, 2, 3):
        graphs = data[str(h)]
        for graph in graphs:
            check_tail(h, graph)
        # Row order matters when colouring repeated residual pairs.
        require(all(sorted(r[2:], key=lambda x: tuple(i for i in range(9) if x >> i & 1))
                    == r[2:] for r in graphs), "noncanonical residual order")
        require(len(set(map(tuple, graphs))) == len(graphs), "duplicate residual multiset")
        exhaustive(h, graphs)
        counts_h = Counter()
        for graph in graphs:
            for rows in unclassified(graph, colors):
                require(rows in critical, "missing critical assignment")
                number = verify_critical(rows, critical.pop(rows))
                counts_h[str(number)] += 1
        counts[str(h)] = dict(residuals=len(graphs), colored=len(colors)*len(graphs),
                              critical=sum(counts_h.values()), realizations=dict(counts_h))
    require(not critical, "unaccounted assignment")
    compare(json.loads((path / "counts.json").read_text(encoding="utf-8")), counts)
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    print(json.dumps(verify(parser.parse_args().input), indent=2))
