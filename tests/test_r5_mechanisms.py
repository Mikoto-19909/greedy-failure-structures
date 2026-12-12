"""Numerical and counterexample checks for the R5 theorems. No evidence checkout needed."""
from collections import Counter, defaultdict
from copy import deepcopy
from itertools import combinations, product
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "analysis"))

from r4_dual_core import certificates
from r5_degree_window import colorings, degree_pair, first_loss, potential_ambiguities, residuals
from r5_frontier import frontier, witness
from r5_instances import (boundary_pair, dual_pair, optimum_pair, oscillating_final,
                          oscillating_first, oscillating_relative, parity_pair, r3_pair, smallest_split)
from r5_projection import EXAMPLE, example, summarize_case
from r5_smt import search
from r5_structure import (capacity, capacity_proofs, certificate, curves, greedy, masks,
                          packing, pair_bounds)
from r5_study import four, run
from validate_r5_degree_window import check_tail, ordered_colorings, unclassified, verify_critical
from validate_r5_mechanisms import (check_constructed, check_example, check_partitions, check_projection,
                                    independence_numbers, reference_curves, reference_four)


def labelled_overlaps(rows, p):
    return [len(set.intersection(*group)) for k in range(1, p+1)
            for group in combinations(list(map(set, rows)), k)]


def columns(rows):
    return list(zip(*[[int(j in row) for j in range(1+max(map(max, rows)))] for row in rows]))


def frontier_optimum(rows):
    """Index by budget and the already covered points that a future row can revisit."""
    a = list(masks(sorted(rows, key=max)))
    future = [0] * (len(a) + 1)
    for i in reversed(range(len(a))):
        future[i] = future[i + 1] | a[i]
    states = {(0, 0): 0}
    for row, keep in zip(a, future[1:], strict=True):
        fresh = {}
        for (k, active), value in states.items():
            skip = k, active & keep
            take = k + 1, (active | row) & keep
            fresh[skip] = max(fresh.get(skip, 0), value)
            fresh[take] = max(fresh.get(take, 0), value + (row & ~active).bit_count())
        states = fresh
    return [states[k, 0] for k in range(len(a)+1)]


def triple_profiles():
    """Generate all five triples up to column permutation, including B>9 and duplicate rows."""
    # The previous columns already have sorted incidence patterns.
    level = {()}
    for i in range(5):
        next_level = set()
        for state in level:
            for old in range(min(3, len(state))+1):
                for chosen in set(combinations(state, old)):
                    kept = list(state)
                    for x in chosen:
                        kept.remove(x)
                    new = [x + 2**i for x in chosen] + [2**i] * (3-old)
                    next_level.add(tuple(kept + sorted(new)))
        level = next_level
    return level


class StructureTests(unittest.TestCase):
    def test_degree_window_coloring_and_missing_realization(self):
        graph = [7, 7, 9, 17, 10, 34, 20, 36, 192, 320, 384]
        check_tail(3, graph)
        colors = list(colorings())
        self.assertEqual(len(colors), 280)
        critical = list(potential_ambiguities(graph, colors))
        self.assertEqual(len(critical), 19)
        self.assertEqual(set(critical), set(unclassified(graph, ordered_colorings())))
        for case in critical:
            self.assertTrue(first_loss([[i for i in range(12) if x >> i & 1] for x in case]))
        key = ("fixture",)
        a = critical[0]
        states = summarize_case(key, a)["states"]
        alts = sorted(x["columns"] for x in states)
        self.assertIn(verify_critical(a, alts), (2, 8))
        with self.assertRaises(ValueError):
            verify_critical(a, alts[:-1])
        with self.assertRaises(ValueError):
            check_tail(3, graph[:-1] + [0])
        with self.assertRaises(ValueError):
            list(residuals(0))

    def test_regular_and_degree_four_boundary(self):
        initial = [set((i+j) % 12 for j in range(3)) for i in range(12)]
        switched = deepcopy(initial)
        switched[1], switched[3] = {2, 3, 5}, {1, 3, 4}
        for system, u in ((initial, 12), (switched, 11)):
            ref = reference_four(system)
            self.assertEqual(first_loss(system), ref["O1"] < ref["O"])
            self.assertEqual((ref["O"], ref["O1"], ref["e0"]), (12, u, 6))
        clusters = [set(range(i, i+4)) - {i+j} for i in (0, 4, 8) for j in range(4)]
        self.assertEqual(reference_four(clusters)["O"], 10)
        self.assertFalse(first_loss(clusters))
        # Equal global and forced optima despite a strictly higher forced pair sum.
        # Even the repeated disjoint triple alone does not decide this case.
        deep = [3584, 7, 7, 521, 1281, 1034, 546, 532, 2084, 1216, 2128, 2432]
        safe = [{j for j in range(12) if x >> j & 1} for x in deep]
        ref = reference_four(safe)
        self.assertEqual([ref[k] for k in ("pairs", "forced_pairs", "O", "O1")], [2, 3, 10, 10])
        self.assertFalse(first_loss(safe))
        left, right = degree_pair()
        self.assertEqual(left[0], right[0])
        self.assertEqual(labelled_overlaps(left, 2), labelled_overlaps(right, 2))
        self.assertEqual(list(map(sum, columns(left))), list(map(sum, columns(right))))
        for rows, forced, hits in ((left, 10, 1), (right, 9, 0)):
            with self.assertRaises(ValueError):
                first_loss(rows)
            self.assertEqual(max(map(sum, columns(rows))), 4)
            ref = reference_four(list(map(set, rows)))
            self.assertEqual((ref["O"], ref["O1"], ref["G"], ref["e0"]), (10, forced, forced, 9))
            self.assertEqual(greedy(masks(rows))[1][:4], [0, 3, 1, 2])
            good = [s for s in combinations(range(12), 4) if set_size([rows[i] for i in s]) == 10]
            self.assertEqual((len(good), sum(0 in s for s in good)), (46, hits))

    def test_joint_frontier_realizes_each_integer_and_rejects_impossible_inputs(self):
        for k in range(2, 6):
            for d in range(1, 6):
                for o in range(d, k*d+1):
                    for loss in range((o-d)//k+1):
                        for b in (o, o+2):
                            if b > o and o < d+k-1:
                                with self.assertRaises(ValueError):
                                    frontier(k, d, o, loss, b)
                                continue
                            top = frontier(k, d, o, loss, b)[-1]
                            self.assertGreaterEqual(top, loss)
                            for gap in range(loss, top+1):
                                rows = witness(k, d, o, loss, o-gap, b)
                                check_constructed(rows, k, d, o, loss, b, o-gap)
                            for gap in (loss-1, top+1):
                                with self.assertRaises(ValueError):
                                    witness(k, d, o, loss, o-gap, b)
        for args in [(1, 1, 1, 0), (4, 3, 12, 3), (4, 3, 13, 1), (True, 2, 4, 0)]:
            with self.assertRaises(ValueError):
                frontier(*args)
        broken = list(witness(4, 3, 11, 1, 9, 12))
        broken[1] = broken[0]
        with self.assertRaises(ValueError):
            check_constructed(broken, 4, 3, 11, 1, 12, 9)

    def test_minimal_split_exhaustive_and_smt_domain(self):
        # Different search from the optional SMT integer feasibility problem.
        states = triple_profiles()
        self.assertEqual(len(states), 35775)
        candidates = 0
        matches = []
        for cols in states:
            sets = [{j for j, c in enumerate(cols) if c & (1 << i)} for i in range(5)]
            seen = set()
            g = [0]
            for i, row in enumerate(sets):
                if any(len(other - seen) > len(row - seen) for other in sets[i+1:]):
                    break
                seen.update(row)
                g.append(len(seen))
            else:
                candidates += 1
                o, u = reference_curves(sets)
                if o[2] > g[2] and o[3] == g[3] and o[4] > g[4]:
                    self.assertEqual((o, u, g), ([0, 3, 6, 7, 9, 9], [0, 3, 5, 7, 9, 9],
                                                [0, 3, 5, 7, 8, 9]))
                    matches.append(cols)
        self.assertEqual(candidates, 7662)
        rows = smallest_split()
        accepted = (rows, (rows[0], rows[2], rows[1], *rows[3:]))
        expected = [tuple(sorted(sum(b << i for i, b in enumerate(col)) for col in columns(order)))
                    for order in accepted]
        self.assertEqual(sorted(matches), sorted(expected))
        with self.assertRaises(ValueError):
            search(0)

    def test_registered_pair_bound_and_all_small_uniform_systems(self):
        for n, d in ((4, 2), (5, 3)):
            pool = list(combinations(range(n), d))
            for rows in product(pool, repeat=4):
                a = masks(rows)
                sets = list(map(set, rows))
                o, u = curves(a)
                self.assertEqual((o, u), reference_curves(sets))
                g, order, _ = greedy(a)
                self.assertEqual(four(a, o, u, g, order), reference_four(sets))
                parts, alpha = capacity_proofs(a)
                self.assertEqual(alpha, independence_numbers(sets))
                check_partitions(sets, parts)
                b = o[-1]
                for k in range(1, 5):
                    cap = capacity(b, alpha, k)
                    self.assertLessEqual(o[k], cap)
                    self.assertLessEqual(cap, capacity(b, list(map(len, parts)), k))
                    if d == 2:
                        self.assertEqual(o[k], min(b, 2*k, k+alpha[0]))
        for a in product(range(8), repeat=3):
            sets = [{v for v in range(3) if s & (1 << v)} for s in a]
            self.assertEqual(curves(a), reference_curves(sets))

    def test_critical_intersection_order_and_sharp_parity_pairs(self):
        for p in range(1, 7):
            x, y = parity_pair(p)
            r = p + 1
            self.assertEqual(x[0], y[0])
            self.assertEqual(labelled_overlaps(x, p), labelled_overlaps(y, p))
            self.assertEqual(list(map(sum, columns(x))), list(map(sum, columns(y))))
            target = 2**p + r
            for side, rows in enumerate((x, y)):
                g = greedy(masks(rows))[0]
                o, u = reference_curves(list(map(set, rows)))
                self.assertEqual((o[r], u[r], g[r]), (target, target-side, target-side))
            if p == 1:
                continue
            a, b = boundary_pair(p)
            self.assertEqual(labelled_overlaps(a, p), labelled_overlaps(b, p))
            self.assertEqual(curves(masks(a)), curves(masks(b)))
            self.assertEqual(greedy(masks(a))[0], greedy(masks(b))[0])
            self.assertNotEqual(set_size(a[:r]), set_size(b[:r]))
            for side, rows in enumerate(parity_pair(p, square=True)):
                self.assertEqual((len(set(rows)), set_size(rows)), (2**r, 2**r))
                self.assertEqual(greedy(masks(rows))[0][r], target-side)
                if p <= 3:
                    o, u = reference_curves(list(map(set, rows)))
                    self.assertEqual((o[r], u[r]), (target, target-side))

    def test_r3_shape_and_no_universal_pair_oracle(self):
        for pair in (r3_pair(10), r3_pair(), r3_pair(15), dual_pair(), optimum_pair()):
            a, b = pair
            self.assertEqual(labelled_overlaps(a, 2), labelled_overlaps(b, 2))
            self.assertEqual(list(map(sum, columns(a))), list(map(sum, columns(b))))
            answers = [reference_curves(list(map(set, x))) for x in (a, b)]
            if pair == optimum_pair():
                self.assertEqual([o[4] for o, _ in answers], [10, 9])
                continue
            self.assertEqual([(o[4], u[4]) for o, u in answers], [(10, 10), (10, 9)])
            self.assertEqual(greedy(masks(a)), greedy(masks(b)))
            self.assertEqual(certificate(pair_bounds(masks(a))), "open")
            if pair == dual_pair():
                for i, j in combinations(range(12), 2):
                    self.assertEqual(sum(i in row and j in row for row in a),
                                     sum(i in row and j in row for row in b))
            else:
                self.assertEqual(a[0], b[0])
                self.assertEqual(answers[0][0], answers[1][0])

    def test_oscillations_are_distinct(self):
        for t in range(1, 5):
            for strict in (False, True):
                rows = oscillating_relative(t, strict)
                best = frontier_optimum(rows)
                g = greedy(masks(rows))[0]
                peaks = [k for k in range(1, len(best)) if 4*best[k] - 5*g[k] >= int(strict)]
                self.assertEqual(peaks, [20*t + 3*int(strict) + 4*j for j in range(t+1)])
                self.assertEqual(g[-1], 65*t + 9*int(strict))
        for q in range(1, 5):
            rows = oscillating_final(q)
            best, g = frontier_optimum(rows), greedy(masks(rows))[0]
            self.assertEqual([best[k]-g[k] for k in range(6*q+2, 8*q+4)], [0, 1]*(q+1))
            rows = oscillating_first(q)
            best = frontier_optimum(rows)
            tail = [tuple(sorted(set(s) - set(rows[0]))) for s in rows[1:]]
            forced = frontier_optimum(tail)
            self.assertEqual([i for i in range(1, len(best)) if best[i] > 3+forced[i-1]],
                             list(range(2*q+2, 4*q+3, 2)))
        for q in range(4):
            for connected in (False, True):
                rows = oscillating_first(q, connected)
                a = masks(rows)
                o, u = curves(a)
                if q <= 2:
                    self.assertEqual((o, u), reference_curves(list(map(set, rows))))
                self.assertEqual([i for i in range(len(o)) if o[i] > u[i]],
                                 list(range(2*q+2, 4*q+3, 2)))
                self.assertLessEqual(max(x-y for x, y in zip(o, u)), 1)
        # Check the first nontrivial rank-four instance without relying on the proof.
        rows = oscillating_final(1)
        a = masks(rows)
        g = greedy(a)[0]
        o, u = curves(a)
        self.assertEqual(o, u)
        self.assertEqual(g[8:12], [27, 29, 31, 33])
        self.assertEqual(o[8:12], [27, 30, 31, 34])
        for q in range(2, 7):
            a = masks(oscillating_final(q))
            for k in range(6*q+2, 8*q+4):
                self.assertEqual(greedy(a)[0][k], 2*k+8*q+3)

    def test_bounds_are_not_ordered_and_invalid_partitions_are_rejected(self):
        # alpha improves on DUAL in the first case; the reverse in the second.
        for a, k, expected in (((3, 5, 9), 2, (3, 4)),
                               ((7, 11, 19, 37, 194), 3, (8, 7))):
            parts, alpha = capacity_proofs(a)
            record = certificates(a, [k])[0]
            cap = capacity(record["union_size"], alpha, k)
            self.assertEqual((cap, record["dual_upper"]), expected)
            sets = [{v for v in range(8) if (s >> v) & 1} for s in a]
            check_partitions(sets, parts)
            for invalid in (parts[:-1], [[]] + parts[1:], [[0]] + parts[1:]):
                with self.assertRaises(ValueError):
                    check_partitions(sets, invalid)
        with self.assertRaises(ValueError):
            packing((15,))
        with self.assertRaises(ValueError):
            masks([[1, 1, 2]])
        with self.assertRaises(FileExistsError), tempfile.TemporaryDirectory() as directory:
            run(Path(directory))

    def test_projection_missing_state_and_witness_corruption(self):
        source = [[8, 9, 11], [0, 5, 8], [1, 10, 11], [3, 5, 6], [5, 6, 10], [0, 1, 6],
                  [3, 8, 10], [8, 9, 11], [0, 2, 11], [0, 5, 9], [2, 8, 9], [8, 9, 11]]
        obj = summarize_case(EXAMPLE, masks(source))
        sets = list(map(set, source))
        check_projection(obj, EXAMPLE, sets, defaultdict(Counter))
        self.assertEqual((len(obj["states"]), obj["distinguishing_triple"]), (4, [0, 2, 6]))
        for i in range(4):
            bad = deepcopy(obj)
            if i == 0:
                bad["states"].pop()
            elif i == 1:
                bad["states"][0]["O1"] += 1
            elif i == 2:
                bad["states"][0]["columns"][0] = False
            else:
                bad["distinguishing_triple"] = None
            with self.assertRaises(ValueError):
                check_projection(bad, EXAMPLE, sets, defaultdict(Counter))
        witness = example(source)
        check_example(witness, source)
        for i in range(3):
            bad = deepcopy(witness)
            if i == 0:
                bad["switches"].pop()
            elif i == 1:
                bad["switches"][0][2] = True
            else:
                bad["switches"][:0] = [[5, 6, 1, 10], [5, 6, 10, 1]]
            with self.assertRaises(ValueError):
                check_example(bad, source)


def set_size(rows):
    return len(set().union(*rows))
