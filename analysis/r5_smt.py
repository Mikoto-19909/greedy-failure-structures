"""Optional Z3 search for split loss intervals. Never used as an optimum label."""
from __future__ import annotations

import json
from itertools import combinations
from math import comb

from r5_instances import smallest_split


def search(upper: int) -> dict:
    """Exhaust ordered five-row systems up to column permutations (empty columns omitted)."""
    if type(upper) is not int or not 1 <= upper <= 9:
        raise ValueError("expected 1 through 9 active elements as an upper bound")
    import z3
    # Any fixed Greedy trajectory can be reindexed in its decision order.
    # Conversely, tying in this order implements the low-index convention.
    solver = z3.SolverFor("QF_LIA")
    solver.set(timeout=120_000, random_seed=0)
    counts = {s: z3.Int(f"c{s}") for s in range(1, 32)}
    solver.add(*(x >= 0 for x in counts.values()), sum(counts.values()) <= upper)
    f = [sum(n for col, n in counts.items() if col & t) for t in range(32)]
    for i in range(5):
        solver.add(f[1 << i] == 3)
        solver.add(*(f[(1 << (i + 1)) - 1] >= f[((1 << i) - 1) | (1 << j)]
                     for j in range(i + 1, 5)))
    # Steps 1 and 5 are necessarily optimal. Two components force 2 bad, 3 good, 4 bad.
    for k in (2, 3, 4):
        choices = [sum(1 << i for i in sel) for sel in combinations(range(5), k)]
        better = z3.Or(*(f[s] > f[(1 << k) - 1] for s in choices))
        solver.add(z3.Not(better) if k == 3 else better)
    profiles = []
    while True:
        status = solver.check()
        if status == z3.unsat:
            break
        if status != z3.sat:
            raise RuntimeError(f"unfinished SMT search: {solver.reason_unknown()}")
        model = solver.model()
        vals = [model.eval(x).as_long() for x in counts.values()]
        profiles.append(vals)
        solver.add(z3.Or(*(x != v for x, v in zip(counts.values(), vals))))
    return {"active_upper": upper, "profiles": sorted(profiles), "exhausted": True,
            "variables": len(counts), "k_subsets": sum(comb(5, k) for k in (2, 3, 4))}


def verify_unknown(study, projection):
    """Block every reported support-count solution and ask if any were missed."""
    import z3
    from collections import Counter
    from r5_evidence import r3_inputs, read_csv, require

    def key(row):
        return row["graph"], row["direction"], row["replica"]

    from validate_r5_mechanisms import reference_four

    records = list(read_csv(study / "r3.csv"))
    labels = {key(row): row["cert"] for row in records}
    require(len(records) == len(labels) == 12000, "missing or duplicated R3 keys")
    pending = {tag for tag, mode in labels.items() if mode == "open"}
    saved = {}
    with (projection / "projections.jsonl").open(encoding="utf-8") as stream:
        for rec in map(json.loads, stream):
            tag = tuple(rec["key"])
            if tag in pending:
                require(tag not in saved, "duplicate unresolved projection")
                saved[tag] = rec
    require(saved.keys() == pending, "missing unresolved projections")

    checked = 0
    for tag, rows, _ in r3_inputs():
        require(labels.get(tag) == reference_four(list(map(set, rows)))["cert"],
                f"changed screening decision {tag}")
        if tag not in pending:
            continue
        pending.remove(tag)
        w = [[len(set(s) & set(t)) for t in rows] for s in rows]
        # A column must induce a clique. Include empty and singleton columns.
        supports = [0]
        for i in range(12):
            allowed = sum(1 << j for j in range(i) if w[i][j])
            supports += [s | (1 << i) for s in supports if s & allowed == s]
        solver = z3.SolverFor("QF_LIA")
        solver.set(timeout=30_000, random_seed=0)
        x = {s: z3.Int(f"support{s}") for s in supports}
        solver.add(*(v >= 0 for v in x.values()), sum(x.values()) == 12)
        for i in range(12):
            for j in range(i+1):
                pair = (1 << i) | (1 << j)
                solver.add(sum(v for s, v in x.items() if s & pair == pair) == w[i][j])
        seen = set()
        for state in saved[tag]["states"]:
            col = state["columns"]
            require(len(col) == 12 and all(type(s) is int and s in x for s in col)
                    and tuple(sorted(col)) not in seen, f"bad columns {tag}")
            seen.add(tuple(sorted(col)))
            cnt = Counter(col)
            eq = z3.And(*(v == cnt[s] for s, v in x.items()))
            require(solver.check(eq) == z3.sat, f"infeasible or unfinished {tag}")
            solver.add(z3.Not(eq))
            checked += 1
        require(solver.check() == z3.unsat, f"unreported alternative or unfinished {tag}")
    require(not pending, "unknown input keys")
    return {"unsat_after_blocking": len(saved), "solutions_checked": checked}


def main() -> None:
    import argparse
    from pathlib import Path
    import z3

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--study", type=Path)
    parser.add_argument("--projection", type=Path)
    args = parser.parse_args()
    if bool(args.study) != bool(args.projection):
        parser.error("supply both independently verified output directories or neither")

    results = [search(n) for n in (8, 9)]
    rows = smallest_split()
    expected = []
    # The bridge can be chosen either before or after the intact third pair.
    for order in (rows, (rows[0], rows[2], rows[1], *rows[3:])):
        pattern = [sum(1 << i for i, s in enumerate(order) if v in s) for v in range(9)]
        expected.append([pattern.count(i) for i in range(1, 32)])
    if results[0]["profiles"] or results[1]["profiles"] != sorted(expected):
        raise ValueError(f"bounded conjecture refuted: {results}")
    report = {"z3": z3.get_version_string(), "results": results}
    if args.study:
        report["inversion"] = verify_unknown(args.study, args.projection)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
