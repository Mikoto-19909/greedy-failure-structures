"""Exact finite classification at N=M=12, rank 3, k=4, all column degrees 2..4."""
from __future__ import annotations

import argparse
from collections import Counter
from itertools import combinations
import json
from pathlib import Path

from r5_evidence import require
from r5_projection import completions, patterns
from r5_structure import curves


def residuals(h):
    """Distinguish two triples of minimum intersection h. Tail rows form a multiset."""
    if type(h) is not int or h not in (1, 2, 3):
        raise ValueError("expected intersection 1, 2 or 3")
    a, b = 7, {1: 25, 2: 11, 3: 7}[h]  # 012 vs 034, 013, 012
    pool = [sum(1 << i for i in row) for d in (3, 2, 1, 0)
            for row in combinations(range(9), d)]
    num = [x.bit_count() for x in range(512)]
    choices = [x for x in pool if num[a | b | x] <= 6 and
               (num[x] < 3 or min(num[a & x], num[b & x]) >= h)]
    # Bitsets of legal next rows under the pair and three-row restrictions.
    compatible = {}
    for x in choices:
        for y in [a, b, *choices]:
            compatible[x, y] = sum(1 << j for j, z in enumerate(choices)
                                   if num[x | y | z] <= 6 and
                                   (num[x] != 3 or num[z] != 3 or num[x & z] >= h))
    avoids = [sum(1 << j for j, z in enumerate(choices) if not z & y) for y in range(512)]

    def visit(prefix, allowed, degrees, total):
        # Four bitsets represent points used at least 1, 2, 3, 4 times.
        d1, d2, d3, d4 = degrees
        left = 11 - len(prefix)
        if not left:
            if d2 == 511 and total >= 24:
                yield prefix
            return
        while allowed:
            bit = allowed & -allowed
            x = choices[bit.bit_length()-1]
            if left*num[x] < max(24-total, 18-num[d1]-num[d2]):
                break  # Subsequent rows cannot be longer.
            e1, e2, e3, e4 = d1 | x, d2 | (x & d1), d3 | (x & d2), d4 | (x & d3)
            need = max(24-total-num[x], 18-num[e1]-num[e2])
            if (left-1)*num[x] >= need:
                future = allowed & avoids[e4]  # Leave x available, allowing duplicates.
                for y in prefix:
                    future &= compatible[x, y]
                if left == 1 or (future and num[choices[(future & -future).bit_length()-1]]*(left-1) >= need):
                    yield from visit((*prefix, x), future, (e1, e2, e3, e4), total+num[x])
            allowed ^= bit

    yield from visit((a, b), (1 << len(choices))-1, (a | b, a & b, 0, 0), 6)


def colorings():
    """Partitions of nine pair positions into three unlabelled groups of three."""
    for i, j in combinations(range(1, 9), 2):
        rest = sorted(set(range(1, 9)) - {i, j})
        for k, l in combinations(rest[1:], 2):
            yield tuple(512 if v in (0, i, j) else 1024 if v in (rest[0], k, l)
                        else 2048 for v in range(9))


def potential_ambiguities(graph, colors):
    """Keep assignments without a four-row union of size at least 11."""
    require(len(graph) == 11 and all(x.bit_count() == 2 for x in graph[2:]),
            "residual classification refuted: re-examine the tail")
    targets = []
    for idx in combinations(range(11), 4):
        i, j, k, l = idx
        outside = (graph[i] | graph[j] | graph[k] | graph[l]).bit_count()
        if outside >= 8:
            targets.append(([x-2 for x in idx if x >= 2], 11-outside))
    for c in colors:
        if not any(len({c[i] for i in positions}) >= need for positions, need in targets):
            yield (3584, *graph[:2], *(x | y for x, y in zip(graph[2:], c, strict=True)))


def first_loss(rows):
    """Exact k=4 decision for triples on 0..11 with each point used 2..4 times."""
    from r5_structure import masks

    a = masks(rows, 12, 3)
    require(len(a) == 12 and all(2 <= sum(s >> j & 1 for s in a) <= 4 for j in range(12)),
            "requires 12 triples on 12 points of frequency 2..4")
    return _gram_decision([[(x & y).bit_count() for x in a] for y in a])


def _gram_decision(w):
    # Only pairwise information is visible after validation of the input class.
    q = q0 = 19
    for i, j, k, l in combinations(range(12), 4):
        cost = w[i][j] + w[i][k] + w[i][l] + w[j][k] + w[j][l] + w[k][l]
        q = min(q, cost)
        if i == 0:
            q0 = min(q0, cost)
    if q < 2:
        return q0 > q
    free = [i for i in range(1, 12) if not w[0][i]]
    if q != 2 or len(free) != 2 or w[free[0]][free[1]] != 3:
        return False
    h = free[0]
    rest = [i for i in range(1, 12) if i not in free]
    outer = [i for i in rest if not w[h][i]]
    middle = [i for i in rest if w[h][i] == 1]
    if len(outer) != 3 or len(middle) != 6 or any(w[0][i] != 1 for i in rest):
        return False
    if all(w[i][j] == 2 for i, j in combinations(outer, 2)):
        return True
    for x, y in combinations(outer, 2):
        z = next(i for i in outer if i not in (x, y))
        if w[x][y] == 2 and w[x][z] == w[y][z] == 1:
            nx, ny, nz = ({i for i in middle if w[i][u]} for u in (x, y, z))
            return bool(nx & ny) and not (nx | ny) & nz
    return False


def degree_pair():
    shared = [[0, 1, 2], [0, 3, 4], [0, 5, 6], [7, 8, 9], [0, 1, 3], [1, 4, 7],
              [1, 5, 7], [2, 3, 8], [2, 8, 10], [2, 8, 11], [4, 5, 7], [4, 5, 9]]
    altered = [row.copy() for row in shared]
    altered[2], altered[5] = [1, 4, 6], [0, 5, 7]
    return shared, altered


def run(path):
    path.mkdir(parents=True, exist_ok=False)
    colors = list(colorings())
    totals, tails = {}, {}
    with (path / "critical.jsonl").open("x", encoding="utf-8") as file:
        for h in (1, 2, 3):
            graphs = list(residuals(h))
            tails[h] = graphs
            distribution = Counter()
            for graph in graphs:
                for a in potential_ambiguities(graph, colors):
                    require(first_loss([[j for j in range(12) if s >> j & 1] for s in a]),
                            "counterexample to the direct decision rule")
                    alternatives = []
                    for b in completions(a, 12):
                        o, u = curves(b)
                        require((o[4], u[4]) == (10, 9), f"counterexample: {a}, {b}")
                        alternatives.append(patterns(b))
                    require(patterns(a) in alternatives, "source not reconstructed")
                    distribution[len(alternatives)] += 1
                    print(json.dumps([a, sorted(alternatives)], separators=(",", ":")), file=file)
            totals[h] = dict(residuals=len(graphs), colored=len(graphs)*len(colors),
                             critical=sum(distribution.values()), realizations=dict(distribution))
    (path / "residuals.json").write_text(json.dumps(tails)+"\n", encoding="utf-8")
    (path / "counts.json").write_text(json.dumps(totals, indent=2)+"\n", encoding="utf-8")
    return totals


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    print(json.dumps(run(parser.parse_args().output), indent=2))
