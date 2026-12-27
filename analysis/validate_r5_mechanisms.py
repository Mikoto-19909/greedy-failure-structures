"""Independent R5 verifier. Shared snapshot readers only; no producer calculations."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from itertools import combinations
import json
from pathlib import Path

from r5_evidence import r2_inputs, r3_inputs, read_csv, require
from validate_counterexamples import compare
from validate_r3_counterexamples import metrics, neighbors


def trajectory(sets):
    remaining, seen, path, scores = set(range(len(sets))), set(), [], [0]
    while remaining:
        i = min(remaining, key=lambda j: (-len(sets[j] - seen), j))
        path.append(i)
        remaining.remove(i)
        seen.update(sets[i])
        scores.append(len(seen))
    return path, scores


def reference_curves(sets):
    """Minimum cost per reachable union without row 0, then add it or leave it."""
    n = len(sets)
    first, *other = [sum(2**v for v in row) for row in sets]
    cost = {0: 0}
    for row in other:
        for covered, k in list(cost.items()):
            value = covered | row
            if cost.get(value, n + 1) > k + 1:
                cost[value] = k + 1
    optimum, forced = [0]*(n+1), [0]*(n+1)
    for covered, k in cost.items():
        optimum[k] = max(optimum[k], covered.bit_count())
        forced[k+1] = max(forced[k+1], (covered | first).bit_count())
    for k in range(1, n+1):
        forced[k] = max(forced[k], forced[k-1])
        optimum[k] = max(optimum[k], optimum[k-1], forced[k])
    return optimum, forced


def reference_four(sets):
    """Actual unions. Also compute a maximum spanning tree by growing from one vertex."""
    path, g = trajectory(sets)
    m = len(sets)
    w = [[len(x & y) for y in sets] for x in sets]
    o = u = o2 = 0
    tree = weight = forced_tree = forced_weight = 6 * len(sets[0]) + 1
    first, second = path[:2]
    for sel in combinations(range(m), 4):
        i, j, k, l = sel
        coverage = len(sets[i] | sets[j] | sets[k] | sets[l])
        o = max(o, coverage)
        if i == 0:
            u = max(u, coverage)
        if first in sel and second in sel:
            o2 = max(o2, coverage)
        # Prim, explicitly contracted after each step.
        if w[i][k] > w[i][j]:
            j, k = k, j
        if w[i][l] > w[i][j]:
            j, l = l, j
        a, b = max(w[i][k], w[j][k]), max(w[i][l], w[j][l])
        mst = w[i][j] + max(a, b) + max(min(a, b), w[k][l])
        raw = w[i][j] + w[i][k] + w[i][l] + w[j][k] + w[j][l] + w[k][l]
        tree = min(tree, mst)
        weight = min(weight, raw)
        if not i:
            forced_tree = min(forced_tree, mst)
            forced_weight = min(forced_weight, raw)
    mode = "open"
    if forced_weight <= tree:
        mode = "safe"
    if forced_tree > weight:
        mode = "loss"
    require(mode == "open" or (mode == "loss") == (o > u), "false certificate")
    return dict(e0=sum(sum(x in row for row in sets[1:]) for x in sets[0]),
                tree=tree, pairs=weight, forced_tree=forced_tree, forced_pairs=forced_weight,
                cert=mode, O=o, O1=u, O2=o2, G=g[4], step1=o-u, step2=u-o2, step3=o2-g[4])


def independence_numbers(sets):
    """Bron-Kerbosch pivot search on compatibility graphs."""
    result = []
    for j in range(1, len(sets[0])+1):
        adj = [{i for i, other in enumerate(sets) if len(row & other) < j} for row in sets]

        def largest(p, x, size, best):
            if not p or size + len(p) <= best:
                return max(size, best)
            pivot = max(p | x, key=lambda i: len(adj[i] & p))
            for v in sorted(p - adj[pivot]):
                best = largest(adj[v] & p, adj[v] & x, size+1, best)
                p.remove(v)
                x.add(v)
            return best

        result.append(largest(set(range(len(sets))), set(), 0, 0))
    return result


def check_partitions(sets, groups):
    n = len(sets)
    require(len(groups) == len(sets[0]), "missing threshold")
    for j, partition in enumerate(groups, 1):
        union = set()
        for mask in partition:
            require(type(mask) is int and 0 < mask < 2**n, "invalid clique")
            members = {i for i in range(n) if mask >> i & 1}
            require(not members & union and
                    all(len(sets[i] & sets[h]) >= j for i, h in combinations(members, 2)),
                    "bad partition or pair")
            union.update(members)
        require(len(union) == n, "incomplete partition")
        # Recheck the reported deterministic construction, including its order.
        ordered = sorted(range(n), key=lambda i: -sum(len(sets[i] & s) >= j for s in sets))
        rebuilt = []
        for i in ordered:
            place = next((group for group in rebuilt if
                          all(len(sets[i] & sets[h]) >= j for h in group)), None)
            if place is None:
                rebuilt.append([i])
            else:
                place.append(i)
        compare(partition, [sum(2**i for i in group) for group in rebuilt])


def decompose(sets, n):
    """Inverse Gram by eliminating an entire row and all its incident columns."""
    size = len(sets)
    original = [[len(x & y) for x in sets] for y in sets]

    def visit(w, active, left):
        if not active:
            yield (0,) * left
            return
        i = min(active, key=lambda v: sum(w[v][j] > 0 for j in active))
        r = w[i][i]
        if r > left:
            return
        others = active - {i}
        # Slots are the r columns using i. Distribute each adjacent row into
        # exactly its required number of slots. Sort only to quotient slot order.
        states = {(1 << i,) * r}
        for j in sorted(others, key=lambda j: -w[i][j]):
            if w[i][j]:
                candidates = set()
                for slots in states:
                    for chosen in combinations(range(r), w[i][j]):
                        updated = list(slots)
                        for slot in chosen:
                            updated[slot] |= 1 << j
                        candidates.add(tuple(sorted(updated)))
                states = candidates
        for slots in states:
            reduced = [row[:] for row in w]
            for col in slots:
                members = [v for v in others if col >> v & 1]
                for v in members:
                    for u in members:
                        reduced[v][u] -= 1
            if any(not 0 <= reduced[v][u] <= reduced[v][v] for v in others for u in others):
                continue
            for tail in visit(reduced, {v for v in others if reduced[v][v]}, left - r):
                yield tuple(sorted(slots + tail))

    return set(visit(original, set(range(size)), n))


def check_projection(rec, key, sets, counters):
    compare(rec["key"], list(key))
    n = len(sets)
    available = decompose(sets, n)
    columns = [tuple(state["columns"]) for state in rec["states"]]
    require(all(len(col) == n and all(type(x) is int and 0 <= x < 1 << n for x in col)
                for col in columns), "invalid column mask")
    require(len(available) == len(columns) and set(columns) == available, f"bad projection {key}")
    src = sorted(sum(1 << i for i, s in enumerate(sets) if j in s) for j in range(n))
    require(tuple(src) in available, "original missing")

    def signature(cols, pinned):
        return Counter((x.bit_count(), bool(x & 1) and pinned) for x in cols)

    feasible = []
    for col, state in zip(columns, rec["states"], strict=True):
        level = sum(signature(col, p) == signature(src, p) for p in (False, True))
        alt = [{j for j, bits in enumerate(col) if bits >> i & 1} for i in range(n)]
        g = trajectory(alt)[1][4]
        o = u = 0
        for i, j, k, l in combinations(range(n), 4):
            value = len(alt[i] | alt[j] | alt[k] | alt[l])
            o = max(o, value)
            if i == 0:
                u = max(u, value)
        compare(state, dict(columns=list(col), level=level, O=o, O1=u, G=g))
        feasible.append((level, o, u, g, alt))
    query = None
    if len({o != u for _, o, u, _, _ in feasible}) > 1:
        for i, j, k in combinations(range(n), 3):
            by_answer = defaultdict(set)
            for _, o, u, _, alt in feasible:
                by_answer[len(alt[i] & alt[j] & alt[k])].add(o != u)
            if all(len(group) == 1 for group in by_answer.values()):
                query = [i, j, k]
                break
    compare(rec["distinguishing_triple"], query)
    family = "r2" if len(key) == 1 else f"r3_{key[1]}"
    for i, level in enumerate(("gram", "degrees", "pinned")):
        selection = [s[1:4] for s in feasible if s[0] >= i]
        c = counters[f"{family}_{level}"]
        c["n"] += 1
        c[f"count_{len(selection)}"] += 1
        for label, vector in zip(("O", "O1", "G"), zip(*selection), strict=True):
            c[f"amb_{label}"] += int(min(vector) < max(vector))
        for j, label in enumerate(("first", "final"), 1):
            errors = [s[0] - s[j] for s in selection]
            c[f"{label}_min"] += int(min(errors) > 0)
            c[f"{label}_max"] += int(max(errors) > 0)


def check_example(example, source):
    compare(example["key"], ["r3-confirm-r0234", "1", "1"])
    compare(example["source"], source)
    original = [set(s) for s in source]
    current = original
    require(type(example["switches"]) is list and len(example["switches"]) == 6,
            "expected the six-switch witness")
    for op in example["switches"]:
        require(type(op) is list and len(op) == 4 and
                all(type(i) is int and 0 <= i < 12 for i in op), "invalid switch coordinates")
        nxt = [rows for action, rows in neighbors(12, current) if op == action]
        require(len(nxt) == 1 and nxt[0][0] == original[0], "invalid switch")
        current = nxt[0]
    compare(example["alternative"], [sorted(s) for s in current])
    require(all(len(original[i] & original[j]) == len(current[i] & current[j])
                for i, j in combinations(range(12), 2)), "pairwise mismatch")
    for rows, target in ((original, [10, 10, 10]), (current, [10, 9, 9])):
        vals = metrics(12, rows, 4, 495)
        compare([vals[x] for x in ("optimum", "forced_optimum", "greedy")], target)


def four_summary(sample, d):
    result = Counter()
    cells = defaultdict(list)
    result["n"] = len(sample)
    for key in ("loss", "final", "only_late", "step1", "step2", "step3", "gap", "certain"):
        result[key] = 0
    for x in sample:
        y = x["step1"] > 0
        result["loss"] += y
        result["final"] += x["G"] != x["O"]
        result["only_late"] += x["G"] < x["O"] and not y
        result["gap"] += sum(x[f"step{i}"] for i in (1, 2, 3))
        result["certain"] += x["cert"] in ("loss", "safe")
        result[x["cert"] + "_Y" + str(int(y))] += 1
        cells[x["e0"]].append(y)
        for i in (1, 2, 3):
            result[f"step{i}"] += x[f"step{i}"]
        if y:
            result[f"loss_deficit_{4*d-x['O']}"] += 1
        for i, label in enumerate(("O1", "O2", "G"), 1):
            if x[label] != x["O"]:
                result[f"first_at_{i}"] += 1
                break
    result["e0_min_errors"] = sum(min(v.count(True), v.count(False)) for v in cells.values())
    result["e0_mixed_rows"] = sum(len(v) for v in cells.values() if len(set(v)) > 1)
    result["majority_errors"] = min(result["loss"], len(sample)-result["loss"])
    return dict(result)


def check_csv(row, reference):
    compare(row, {k: str(v) for k, v in reference.items()})


def check_r4(row, name, k, d, b, proof, alpha, old, totals):
    graph = int(old["greedy"])
    opt = int(old["optimum"])
    initial, dual = int(old["initial_upper"]), int(old["dual_upper"])
    # Sum the horizontal layers of the caps in the other direction.
    def cap(numbers):
        return min(b, sum(sum(v >= i for v in numbers) for i in range(1, k+1)))
    group = cap(list(map(len, proof)))
    tight = cap(alpha)
    require(graph <= opt <= tight <= group <= initial and initial == min(k*d, b)
            and opt <= dual <= initial, f"unsound bound {name}/{k}")
    check_csv(row, dict(graph=name, d=d, k=k, G=graph, O=opt, initial=initial,
                        dual=dual, clique=group, independence=tight))
    totals["n"] += 1
    totals["failure"] += graph != opt
    totals["old_cert"] += dual == graph
    totals["old_miss"] += graph == opt and dual != graph
    totals["dual_cut"] += dual != initial
    for label, new in (("clique", group), ("alpha", tight)):
        totals[label + "_better"] += new < dual
        totals[label + "_worse"] += new > dual
        totals[label + "_new"] += new == graph and dual != graph


def validate(study, projection):
    tables = {t: iter(read_csv(study / f"{t}.csv")) for t in ("r2", "r3", "r4")}
    summary = json.loads((study / "summary.json").read_text(encoding="utf-8"))
    counts, groups = defaultdict(Counter), defaultdict(list)
    shapes, caps = defaultdict(Counter), defaultdict(Counter)
    with (projection / "projections.jsonl").open(encoding="utf-8") as stream:
        def projected(key, sets):
            line = stream.readline()
            require(line, "projection file truncated")
            check_projection(json.loads(line), key, sets, counts)

        for key, rows, old in r3_inputs():
            sets = list(map(set, rows))
            ref = reference_four(sets)
            check_csv(next(tables["r3"], None), dict(graph=key[0], direction=key[1],
                                                    replica=key[2], **ref))
            require(all(ref[x] == int(old[y]) for x, y in (("O", "optimum"), ("O1", "forced_optimum"),
                                                          ("G", "greedy"), ("e0", "exposure")))
                    and int(old["first_loss"]) == int(ref["O"] > ref["O1"]), "bad R3 label")
            groups[key[1]].append(ref)
            projected(key, sets)
            if key == ("r3-confirm-r0234", "1", "1"):
                check_example(json.loads((projection / "witness.json").read_text(encoding="utf-8")), rows)
        for name, n, d, rows, old in r2_inputs():
            sets = list(map(set, rows))
            four = reference_four(sets)
            groups[d].append(four)
            _, g = trajectory(sets)
            o, u = reference_curves(sets)
            rec = next(tables["r2"], None)
            require(rec is not None, "R2 data truncated")
            for key, vector in (("optimum", o), ("forced", u), ("greedy", g)):
                compare(json.loads(rec.pop(key)), vector)
            proof = json.loads(rec.pop("groups"))
            check_partitions(sets, proof)
            alpha = independence_numbers(sets)
            compare(json.loads(rec.pop("alpha")), alpha)
            check_csv(rec, dict(graph=name, n=n, d=d, **four))
            for tag, values in (("first", u), ("final", g)):
                gap = [x-y for x, y in zip(o, values, strict=True)]
                components = sum(gap[i] > 0 and not gap[i+1] for i in range(n))
                shapes[d][f"{tag}_runs_{components}"] += 1
            if d == 3:
                projected((name,), sets)
            for k, published in old.items():
                require(int(published["optimum"]) == o[k] and int(published["greedy"]) == g[k],
                        "archived graph or reference differs")
                check_r4(next(tables["r4"], None), name, k, d, o[-1], proof, alpha, published, caps[d])
        require(not stream.read(), "unexpected projection record")
    require(all(next(it, None) is None for it in tables.values()), "unexpected CSV row")
    expected = {"r2": {}, "r3": {}, "r4": {}}
    for d in (2, 3, 4):
        expected["r2"][str(d)] = {**four_summary(groups[d], d), **shapes[d]}
        expected["r4"][str(d)] = dict(caps[d])
    for sign in ("-1", "1"):
        expected["r3"][sign] = four_summary(groups[sign], 3)
    compare(summary, expected)
    compare(json.loads((projection / "summary.json").read_text(encoding="utf-8")),
            {k: dict(v) for k, v in counts.items()})
    return {name: sum(x["n"] for x in batch.values()) for name, batch in expected.items()}


def reference_frontier(k, d, o, loss):
    """Use direct integer feasibility, independently of the closed recurrence."""
    bounds = [o, o-d]
    while len(bounds) <= k:
        r = bounds[-1]
        least = next(a for a in range(d+1) if k*a >= r and (k-1)*a >= r-loss)
        bounds.append(r-least)
    return bounds


def check_constructed(rows, k, d, o, loss, b, g):
    require(k <= len(rows) <= 2*k-1+b-o and all(len(s) == len(set(s)) == d and
            all(type(x) is int and 0 <= x < b for x in s) for s in rows), "invalid row")
    sets = list(map(set, rows))
    require(len(set().union(*sets)) == b, "incorrect union")
    path, scores = trajectory(sets)
    require(scores[k] == g and path[0] == 0, "incorrect constructed Greedy")
    bounds = reference_frontier(k, d, o, loss)
    require(all(o-x <= r for x, r in zip(scores[:k+1], bounds, strict=True)),
            "prefix violates frontier")
    if g == o-bounds[-1]:
        require([o-x for x in scores[:k+1]] == bounds, "worst witness misses prefix equality")
    count, best, forced = 0, 0, 0
    for choice in combinations(range(len(rows)), k):
        count += 1
        value = len(set().union(*(sets[i] for i in choice)))
        best = max(value, best)
        if choice[0] == 0:
            forced = max(value, forced)
    require(best == o and forced == o-loss, "incorrect constructed optima")
    return count


def validate_grid(path):
    from r5_evidence import history_rows

    totals = dict(parameters=0, witnesses=0, subsets=0)
    with (path / "grid.jsonl").open(encoding="utf-8") as file:
        for k in range(2, 8):
            for d in range(1, 10):
                for o in range(d, k*d+1):
                    for loss in range(d+1):
                        if k*loss > o-d:
                            continue
                        bounds = reference_frontier(k, d, o, loss)
                        for b in [o] + ([o+2] if o-d >= k-1 else []):
                            totals["parameters"] += 1
                            for g in range(o-bounds[k], o-loss+1):
                                line = file.readline()
                                require(line, "missing witness")
                                info = json.loads(line)
                                compare(info[:-1], [k, d, o, loss, b, g, bounds])
                                totals["subsets"] += check_constructed(info[-1], k, d, o, loss, b, g)
                                totals["witnesses"] += 1
        require(not file.read(), "unexpected witness")
    compare(json.loads((path / "counts.json").read_text(encoding="utf-8")), totals)
    records = iter(read_csv(path / "history.csv"))
    for tag, item in history_rows():
        sets = list(map(set, item["sets"]))
        order, scores = trajectory(sets)
        require(len(sets) == 16 and order[:4] == item["greedy_selected"], "wrong history path")
        g = scores[4]
        a, b = order[:2]
        o = u = v = 0
        for i, j, k, l in combinations(range(16), 4):
            coverage = len(sets[i] | sets[j] | sets[k] | sets[l])
            o = max(o, coverage)
            if a in (i, j, k, l):
                u = max(u, coverage)
                if b in (i, j, k, l):
                    v = max(v, coverage)
        compare([x["optimal_completion"] for x in item["prefixes"]], [o, u, v, g, g])
        maximum = reference_frontier(4, scores[1], o, o-u)[-1]
        check_csv(next(records, None), dict(study=tag, group=item["case_id"], instance=item["instance_id"],
                                            d=scores[1], B=scores[-1], O=o, O1=u, O2=v, G=g,
                                            upper_gap=maximum))
    require(next(records, None) is None, "unexpected history item")
    return totals


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--study", type=Path)
    parser.add_argument("--projection", type=Path)
    parser.add_argument("--frontier", type=Path)
    args = parser.parse_args()
    if bool(args.study) != bool(args.projection) or not (args.frontier or args.study):
        parser.error("supply --study and --projection together, or --frontier, or all three")
    if args.study:
        print("Verified", validate(args.study, args.projection))
    if args.frontier:
        print("Verified frontier", validate_grid(args.frontier))
