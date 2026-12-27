"""Finite witnesses and parametric families for the R5 proofs (no random inputs)."""
from __future__ import annotations

from itertools import product

Rows = tuple[tuple[int, ...], ...]


def _integer(x: int, lower: int) -> None:
    if type(x) is not int or x < lower:
        raise ValueError(f"expected an integer >= {lower}")


def _canon(rows) -> Rows:
    return tuple(tuple(sorted(row)) for row in rows)


def r3_pair(n: int = 12) -> tuple[Rows, Rows]:
    """One indexed first row. Rows 4 and 5 change by two degree-preserving switches."""
    _integer(n, 10)
    common = [(0, 1, 4), (2, 3, 4), (0, 2, 5), (1, 3, 4)]
    tail = [(7, 8, 9), (4, 5, 7), (4, 5, 8), (4, 5, 9)]
    tail += [(4, 7, j) for j in range(10, n)]
    return (tuple(common + [(0, 3, 6), (1, 2, 4)] + tail),
            tuple(common + [(1, 2, 6), (0, 3, 4)] + tail))


def optimum_pair() -> tuple[Rows, Rows]:
    """The same pairwise information need not determine even the unconstrained O."""
    tail = [(0, 1, j) for j in (4, 5, 7, 8, 9, 10, 11)]
    return (tuple([(0, 1, 2), (0, 3, 4), (0, 5, 6), (7, 8, 9), (1, 3, 7)] + tail),
            tuple([(0, 1, 2), (0, 3, 4), (1, 3, 5), (7, 8, 9), (0, 6, 7)] + tail))


def dual_pair() -> tuple[Rows, Rows]:
    """Even both Gram matrices can agree. Here row 0 changes."""
    a = [(0, 1, 4), (2, 3, 4), (7, 8, 9)]
    a.extend((0, i, j) for i in (2, 3) for j in (5, 6, 10, 11))
    a.append((0, 2, 7))
    return tuple(a), (a[1], a[0], *a[2:])


def parity_pair(p: int, square: bool = False) -> tuple[Rows, Rows]:
    """Minimal budget k=p+1. Optional simple connected square extension for p>=2."""
    _integer(p, 2 if square else 1)
    r = p + 1
    sides = []
    for parity in (1, 0):
        words = [w for w in product((0, 1), repeat=r) if sum(w) % 2 == parity]
        size = len(words)
        cores = [tuple(j for j, w in enumerate(words) if w[i]) for i in range(r)]
        complement = tuple(j for j, w in enumerate(words) if not w[-1])
        rows = [(*core, size + i) for i, core in enumerate(cores)]
        rows.append((*complement, size))
        if square:
            # New markers first, then reuse existing markers. Never add another
            # last-coordinate row: the all-zero pattern must still require T.
            for i in range(r - 1):
                for t in [*range(r, size), *range(r)]:
                    if t != i and len(rows) < 2 * size:
                        rows.append((*cores[i], size + t))
        sides.append(tuple(rows))
    return sides[0], sides[1]


def oscillating_first(q: int, connected: bool = True) -> Rows:
    """Rank three. A link only touches the source anchor and a target row."""
    _integer(q, 0)
    rows = [(0, 3, 6), (0, 1, 2), (3, 4, 5)]
    links = []
    for i in range(q):
        b = 7 + 9 * i
        x, z = b, b + 3
        rows += [(x, x + 1, x + 2), (z, z + 1, z + 2)]
        rows.extend((x + j, z, b + 6 + j) for j in range(3))
        # z+2 remains private. Target z(previous)+1 or the first point of g.
        links.append((z, z + 1, z - 8 if i else 0))
    return _canon(rows + (links if connected else []))


def oscillating_final(q: int) -> Rows:
    """Connected rank-four family. Labels put paired leaves before odd path edges."""
    _integer(q, 1)
    length = 4 * q + 2
    rows = [(0, 1, 2, 3)]
    arms = []
    for j in range(q):
        b = 4 + 12 * j
        rows.extend(tuple(range(x, x + 4)) for x in (b, b + 4))
        arms.extend((0, b + i, b + i + 4, b + i + 8) for i in range(4))
    v = 4 + 12 * q
    leaf = v + 2 * length
    # Edges 1,...,2L-1, with leaf index leaf+e-1.
    edges = [(0, v + e - 1, v + e, leaf + e - 1) for e in range(1, 2 * length)]
    rows += edges[1::2]
    rows.extend((0, 1, leaf + 4 * j, leaf + 4 * j + 2) for j in range(length // 2))
    return _canon(rows + edges[::2] + arms)


def boundary_pair(p: int) -> tuple[Rows, Rows]:
    """Deleting the markers from all coordinate literals at the critical rank."""
    _integer(p, 2)
    sides = []
    for parity in (p % 2, 1 - p % 2):
        words = [w for w in product((0, 1), repeat=p+1) if sum(w) % 2 == parity]
        sides.append(tuple(tuple(j for j, w in enumerate(words) if w[i] == bit)
                           for bit in (0, 1) for i in range(p+1)))
    return sides[0], sides[1]


def smallest_split() -> Rows:
    """All five rows are already in Greedy order."""
    return ((0, 1, 2), (1, 4, 5), (0, 7, 8), (0, 3, 4), (0, 5, 6))


def oscillating_relative(t: int, strict: bool = False) -> Rows:
    """Connected rank-three family with t+1 separated relative-gap peaks at 20%."""
    _integer(t, 1)
    anchors, centers, traps, bridges, arms, original, links = [], [], [], [], [], [], []

    def block(a, v, count):
        x, y = v, v + count
        traps.append((x, x + 1, x + 2))
        if count == 4:
            traps.append((x + 3, y + 2, y + 3))
        bridges.append((a, y, y + 1))
        original.extend((x + j, y + j, y + count + j) for j in range(count))

    for i in range(t):
        a = 65 * i
        anchors.append((a, a+1, a+2))
        centers.extend((a+j, a+j+1, a+j+2) for j in (3, 6, 9))
        arms.extend([(a, a+3, a+6), (a, a+7, a+9)])
        arms.extend((a, a+v, a+12+j) for j, v in enumerate((4, 5, 8, 10, 11)))
        for j in range(4):
            block(a, a+17+12*j, 4)
        if i + 1 < t:
            links.append((a, a+65, a+17))
    if strict:
        block(0, 65*t, 3)
    return _canon(anchors + centers + traps + bridges + arms + original + links)
