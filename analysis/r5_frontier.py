"""Construct every attainable final score at a fixed optimum and first-step loss."""
from __future__ import annotations

import argparse
import json


def frontier(k, d, optimum, first_loss, active=None):
    """Greatest possible residual O-G_t under the stated scalar constraints."""
    if active is None:
        active = optimum
    if any(type(v) is not int for v in (k, d, optimum, first_loss, active)):
        raise ValueError("integer parameters required")
    if not (k >= 2 and 1 <= d <= optimum <= min(active, k*d)):
        raise ValueError("need k >= 2 and 1 <= d <= O <= min(B,kd)")
    if active > optimum and optimum < d+k-1:
        raise ValueError("O < B requires O >= d+k-1")
    if not 0 <= first_loss <= (optimum-d)//k:
        raise ValueError("infeasible first loss")
    residuals = [optimum, optimum-d]
    for _ in range(1, k):
        r = residuals[-1]
        gain = max(-(-r//k), -((first_loss-r)//(k-1)))
        residuals.append(r-gain)
    return residuals


def witness(k, d, optimum, first_loss, final, active=None):
    """Take the first matching construction along the interpolation chain.

    All rows have length d. The universe consists exactly of 0,...,active-1.
    More indices may be added at the end as duplicate rows.
    """
    if active is None:
        active = optimum
    residuals = frontier(k, d, optimum, first_loss, active)
    if type(final) is not int or not optimum-residuals[-1] <= final <= optimum-first_loss:
        raise ValueError("final score outside the attainable interval")
    low, extra = divmod(optimum-d-first_loss, k-1)
    sizes = [first_loss] + [low + int(i < extra) for i in range(k-1)]
    first = tuple(range(d))
    originals, groups = [], []
    cursor, offset = d, 0
    for size in sizes:
        block = list(range(cursor, cursor+size))
        cursor += size
        groups.append(block)
        if first_loss == 0:
            pad = list(first[:d-size])
        else:
            pad = [(offset+i) % d for i in range(d-size)]
            offset = (offset+d-size) % d
        originals.append(tuple(sorted(block + pad)))

    baits = []

    def assemble():
        fresh = [(*first[:-1], j) for j in range(optimum, active)]
        return (first, *baits, *originals, *fresh)

    if final == optimum-first_loss:
        return assemble()
    for turn in range(1, k-1):
        pivot = max(range(k), key=lambda i: len(groups[i]))
        before = list(map(set, groups))
        whole = before[pivot]
        size = len(whole)
        target = set()
        for _ in range(size):
            i = max(range(k), key=lambda j: len(groups[j]))
            target.add(groups[i].pop())
        # The whole-pivot row reproduces the previous score. Slide one point
        # at a time, retaining the first point taken by the balancing rule.
        current = whole.copy()
        for old, new in zip(sorted(whole-target), sorted(target-whole), strict=True):
            current.remove(old)
            current.add(new)
            residual = sorted((len(block-current) for block in before), reverse=True)
            score = optimum-residuals[turn+1] + sum(residual[:k-turn-1])
            if score == final:
                baits.append(first[:d-size] + tuple(sorted(current)))
                return assemble()
        baits.append(first[:d-size] + tuple(sorted(target)))
    raise ArithmeticError("reachable score not constructed")


def grid(directory):
    """Save inputs, not a list of target formulas alone. The verifier does not import this module."""
    from math import comb

    from r5_evidence import dump_csv, history_rows

    directory.mkdir(parents=True, exist_ok=False)
    totals = dict(parameters=0, witnesses=0, subsets=0)
    with (directory / "grid.jsonl").open("x", encoding="utf-8") as stream:
        for k in range(2, 8):
            for d in range(1, 10):
                for o in range(d, k*d+1):
                    for loss in range((o-d)//k+1):
                        for b in (o, o+2):
                            if b > o and o < d+k-1:
                                continue
                            r = frontier(k, d, o, loss, b)
                            totals["parameters"] += 1
                            for g in range(o-r[-1], o-loss+1):
                                rows = witness(k, d, o, loss, g, b)
                                totals["witnesses"] += 1
                                totals["subsets"] += comb(len(rows), k)
                                print(json.dumps([k, d, o, loss, b, g, r, rows],
                                                 separators=(",", ":")), file=stream)

    def records():
        for study, item in history_rows():
            k = item["k"]
            p = item["prefixes"]
            o, u, v, g = [x["optimal_completion"] for x in p[:4]]
            d = max(map(len, item["sets"]))
            b = len(set().union(*item["sets"]))
            worst = frontier(k, d, o, o-u, b)[-1]
            if not o-u <= o-g <= worst or p[k]["coverage"] != g:
                raise ValueError("archived trajectory contradicts frontier")
            yield dict(study=study, group=item["case_id"], instance=item["instance_id"],
                       d=d, B=b, O=o, O1=u, O2=v, G=g, upper_gap=worst)

    dump_csv(directory / "history.csv", records())
    (directory / "counts.json").write_text(json.dumps(totals, indent=2)+"\n", encoding="utf-8")
    print(json.dumps(totals))


def main():
    from pathlib import Path

    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("k", "d", "optimum", "first_loss", "final", "active"):
        parser.add_argument("--" + name.replace("_", "-"), type=int)
    parser.add_argument("--output", type=Path, help="new replay JSON file (default stdout)")
    parser.add_argument("--grid", type=Path, help="write the complete audit grid to a new directory")
    args = parser.parse_args()
    if args.grid:
        if any(value is not None for key, value in vars(args).items() if key != "grid"):
            parser.error("--grid is a separate mode")
        grid(args.grid)
        return
    try:
        rows = witness(args.k, args.d, args.optimum, args.first_loss, args.final, args.active)
    except ValueError as error:
        parser.error(str(error))
    data = {"schema_version": 1, "universe_size": args.active or args.optimum, "k": args.k,
            "encoding": "elements", "sets": rows}
    if args.output:
        with args.output.open("x", encoding="utf-8") as stream:
            print(json.dumps(data, indent=2), file=stream)
    else:
        print(json.dumps(data, indent=2))


if __name__ == "__main__":
    main()
