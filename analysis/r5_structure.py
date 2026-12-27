"""Small, exact Maximum Coverage diagnostics. No experiment generation or solver dependency."""
from __future__ import annotations

from functools import cache, reduce
from itertools import combinations
from operator import or_


def masks(rows, n=None, d=None):
    if not rows:
        raise ValueError("expected indexed rows")
    values = []
    for row in rows:
        if (any(type(i) is not int or i < 0 or (n is not None and i >= n) for i in row)
                or len(row) != len(set(row)) or (d is not None and len(row) != d)):
            raise ValueError("invalid element, repeated element or wrong row size")
        values.append(sum(1 << i for i in row))
    return tuple(values)


def greedy(a):
    """Prefix values with a leading zero, chosen indices and every candidate gain."""
    values, chosen, trace = [0], [], []
    used = 0
    for _ in a:
        gains = tuple(-1 if i in chosen else (s & ~used).bit_count() for i, s in enumerate(a))
        best = gains.index(max(gains))
        used |= a[best]
        chosen.append(best)
        trace.append(gains)
        values.append(used.bit_count())
    return values, chosen, trace


def exact(a):
    """Other ranks and tiny cross-checks. Forward search omits zero-gain additions."""
    best = [0] * (len(a) + 1)

    def visit(i, used, k):
        value = used.bit_count()
        if value > best[k]:
            best[k] = value
        for j in range(i, len(a)):
            if a[j] & ~used:
                visit(j + 1, used | a[j], k + 1)

    visit(0, 0, 0)
    for i in range(1, len(a) + 1):
        best[i] = max(best[i], best[i - 1])
    return best


def packing(a):
    """All rank <= 3 optima via disjoint triples and a matching of remaining pairs."""
    if any(s.bit_count() > 3 for s in a):
        raise ValueError("the matching envelope requires rank at most three")
    active = reduce(or_, a, 0)
    neighbors = [0] * active.bit_length()
    for row in a:
        bits = row
        while bits:
            v = bits & -bits
            neighbors[v.bit_length() - 1] |= row ^ v
            bits ^= v

    @cache
    def pairs(left):
        if not left:
            return 0
        pivot = left & -left
        rest = left ^ pivot
        allowed = neighbors[pivot.bit_length() - 1] & rest
        best = pairs(rest)
        while allowed and best < left.bit_count() // 2:
            v = allowed & -allowed
            best = max(best, 1 + pairs(rest ^ v))
            allowed ^= v
        return best

    triples = sorted({s for s in a if s.bit_count() == 3})
    profile = {}

    def visit(i, left, t):
        profile[t] = max(profile.get(t, 0), 2 * t + pairs(left))
        for j in range(i, len(triples)):
            tri = triples[j]
            if tri & left == tri:
                visit(j + 1, left ^ tri, t + 1)

    visit(0, active, 0)
    pairs.cache_clear()
    b = active.bit_count()
    return [max(min(b, 3*k, 2*k+t, k+h) for t, h in profile.items())
            for k in range(len(a) + 1)]


def curves(a):
    """Both envelopes; index 0 for the forced curve is only a sentinel."""
    solve = packing if all(s.bit_count() <= 3 for s in a) else exact
    residual = tuple(s & ~a[0] for s in a[1:])
    return solve(a), [0] + [a[0].bit_count() + x for x in solve(residual)]


def pair_bounds(a):
    """Purely pairwise k=4. Return min tree and min sum for all and for sets with 0."""
    if len(a) < 4 or len({s.bit_count() for s in a}) != 1:
        raise ValueError("k=4 needs at least four uniform rows")
    matrix = [[(s & t).bit_count() for t in a] for s in a]
    w = q = w0 = q0 = 1 + 6 * a[0].bit_count()
    for i, j, k, l in combinations(range(len(a)), 4):
        x, y, z = matrix[i][j], matrix[i][k], matrix[i][l]
        b, c, d = matrix[j][k], matrix[j][l], matrix[k][l]
        cost = x + y + z + b + c + d
        # Three heaviest edges form a spanning tree unless they form a triangle.
        # In that case a lightest triangle edge can be replaced by the fourth.
        edges = sorted((x, y, z, b, c, d))
        tree = edges[5] + edges[4] + edges[3]
        if edges[3] > edges[2] and max(x+y+b, x+z+c, y+z+d, b+c+d) == tree:
            tree -= edges[3] - edges[2]
        if i == 0:
            q0 = min(q0, cost)
            w0 = min(w0, tree)
            if q0 == 0:  # A disjoint 4-packing already contains 0.
                return 0, 0, 0, 0
        q = min(q, cost)
        w = min(w, tree)
    return w, q, w0, q0


def certificate(bounds):
    w, q, w0, q0 = bounds
    if w0 > q:
        return "loss"
    if q0 <= w:
        return "safe"
    return "open"


def capacity_proofs(a):
    """Cheap clique partitions plus exact independence numbers for overlap thresholds."""
    d = a[0].bit_count()
    if any(s.bit_count() != d for s in a):
        raise ValueError("uniform rows required")
    weights = [[(s & t).bit_count() for t in a] for s in a]
    partitions, independence = [], []
    for j in range(1, d + 1):
        # Include the vertex itself in its forbidden mask.
        adj = [sum(1 << i for i, w in enumerate(row) if w >= j) for row in weights]
        groups = []
        for i in sorted(range(len(a)), key=lambda v: -adj[v].bit_count()):
            for q, group in enumerate(groups):
                if group & adj[i] == group:
                    groups[q] |= 1 << i
                    break
            else:
                groups.append(1 << i)
        partitions.append(groups)

        @cache
        def alpha(remaining):
            if not remaining:
                return 0
            first = remaining & -remaining
            skip = remaining ^ first
            take = remaining & ~adj[first.bit_length() - 1]
            x = 1 + alpha(take)
            return x if skip == take else max(x, alpha(skip))

        independence.append(alpha((1 << len(a)) - 1))
        alpha.cache_clear()
    return partitions, independence


def capacity(b, sizes, k):
    return min(b, sum(min(k, t) for t in sizes))


def last_two(a, order, k=4):
    """Minimum cost of a residual pair vs one incident with the next Greedy row."""
    if not 2 <= k <= len(a):
        raise ValueError("two remaining rows required")
    prefix = reduce(or_, (a[i] for i in order[:k-2]), 0)
    residual = [a[i] & ~prefix for i in order[k-2:]]
    top = residual[0].bit_count()
    costs = [(top-x.bit_count()) + (top-y.bit_count()) + (x & y).bit_count()
             for x, y in combinations(residual, 2)]
    base = prefix.bit_count() + 2*top
    return base - min(costs), base - min(costs[:len(residual)-1])
