"""R5 structural reanalysis of immutable graphs. No R3 chain or benchmark is run."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from functools import reduce
import json
from operator import or_
from pathlib import Path

from r5_evidence import dump_csv, r2_inputs, r3_inputs, read_csv, require
from r5_structure import (capacity, capacity_proofs, certificate, curves, greedy,
                          last_two, masks, pair_bounds)


def compact(x):
    return json.dumps(x, separators=(",", ":"))


def four(a, o, u, g, order):
    d = a[0].bit_count()
    bound = pair_bounds(a)
    w, q, w0, q0 = bound
    end2, end3 = last_two(a, order)
    require(end3 == g[4] and g[4] <= end2 <= u[4] <= o[4], "inconsistent prefix")
    require(w <= 4*d-o[4] <= q and w0 <= 4*d-u[4] <= q0, "invalid pairwise interval")
    return dict(e0=sum((a[0] & s).bit_count() for s in a[1:]),
                tree=w, pairs=q, forced_tree=w0, forced_pairs=q0, cert=certificate(bound),
                O=o[4], O1=u[4], O2=end2, G=g[4],
                step1=o[4]-u[4], step2=u[4]-end2, step3=end2-g[4])


def r3_records():
    for (name, direction, replica), rows, old in r3_inputs():
        a = masks(rows, 12, 3)
        g, order, _ = greedy(a)
        o, u = curves(a)
        rec = four(a, o, u, g, order)
        require((o[4], u[4], g[4], int(o[4] > u[4]), rec["e0"]) ==
                tuple(int(old[x]) for x in ("optimum", "forced_optimum", "greedy",
                                            "first_loss", "exposure")), f"R3 disagreement {name}")
        yield dict(graph=name, direction=direction, replica=replica, **rec)


def r2_records(comparison):
    for name, n, d, rows, published in r2_inputs():
        a = masks(rows, n, d)
        b = reduce(or_, a).bit_count()
        g, order, _ = greedy(a)
        o, u = curves(a)
        partitions, alpha = capacity_proofs(a)
        counts = list(map(len, partitions))
        for k, old in published.items():
            initial, dual = int(old["initial_upper"]), int(old["dual_upper"])
            group = capacity(b, counts, k)
            exact = capacity(b, alpha, k)
            require(o[k] == int(old["optimum"]) and g[k] == int(old["greedy"])
                    and initial == min(b, d*k) and g[k] <= u[k] <= o[k] <= dual <= initial
                    and o[k] <= exact <= group <= initial, f"R4 disagreement {name}/{k}")
            comparison.append(dict(graph=name, d=d, k=k, G=g[k], O=o[k], initial=initial,
                                   dual=dual, clique=group, independence=exact))
        yield dict(graph=name, n=n, d=d, **four(a, o, u, g, order),
                   greedy=compact(g), optimum=compact(o), forced=compact(u),
                   groups=compact(partitions), alpha=compact(alpha))


def summarize_four(rows, d):
    counts = Counter()
    cells = defaultdict(Counter)
    for row in rows:
        o, u, v, g, e = [int(row[k]) for k in ("O", "O1", "O2", "G", "e0")]
        y = int(o > u)
        cells[e][y] += 1
        counts.update(dict(n=1, loss=y, final=int(o > g), only_late=int(o == u > g),
                           step1=o-u, step2=u-v, step3=v-g, gap=o-g,
                           certain=int(row["cert"] != "open")))
        counts[row["cert"] + "_Y" + str(y)] += 1
        if y:
            counts[f"loss_deficit_{4*d-o}"] += 1
        if g < o:
            counts[f"first_at_{1 if o > u else 2 if u > v else 3}"] += 1
    counts["e0_min_errors"] = sum(min(c[0], c[1]) for c in cells.values())
    counts["e0_mixed_rows"] = sum(c[0]+c[1] for c in cells.values() if c[0] and c[1])
    counts["majority_errors"] = min(counts["loss"], counts["n"] - counts["loss"])
    return dict(counts)


def runs(values):
    return sum(a == 0 and b > 0 for a, b in zip(values, values[1:]))


def summarize(path):
    r3 = list(read_csv(path / "r3.csv"))
    r2 = list(read_csv(path / "r2.csv"))
    compare = list(read_csv(path / "r4.csv"))
    out = {"r3": {}, "r2": {}, "r4": {}}
    for sign in ("-1", "1"):
        out["r3"][sign] = summarize_four([x for x in r3 if x["direction"] == sign], 3)
    for d in (2, 3, 4):
        sample = [x for x in r2 if int(x["d"]) == d]
        totals = summarize_four(sample, d)
        shape = Counter()
        for x in sample:
            g, o, u = [json.loads(x[key]) for key in ("greedy", "optimum", "forced")]
            for tag, cost in (("final", g), ("first", u)):
                delta = [y-z for y, z in zip(o, cost)]
                shape[f"{tag}_runs_{runs(delta)}"] += 1
            if d <= 3:
                nu = max(k for k, y in enumerate(o) if y == d*k)
                tau = o.index(o[-1])
                require(max(y-z for y, z in zip(o, g)) == max(o[nu]-g[nu], o[tau]-g[tau]),
                        f"peak counterexample {x['graph']}")
        totals.update(shape)
        out["r2"][d] = totals
    for d in (2, 3, 4):
        counts = Counter()
        for x in compare:
            if int(x["d"]) == d:
                g, o, initial, dual, cq, ia = [int(x[k]) for k in
                                               ("G", "O", "initial", "dual", "clique", "independence")]
                counts.update(dict(n=1, failure=int(g < o), old_cert=int(dual == g),
                                   old_miss=int(g == o < dual), clique_new=int(g == cq < dual),
                                   alpha_new=int(g == ia < dual), clique_better=int(cq < dual),
                                   alpha_better=int(ia < dual), clique_worse=int(cq > dual),
                                   alpha_worse=int(ia > dual), dual_cut=int(dual < initial)))
        out["r4"][d] = dict(counts)
    return out


def run(path):
    path.mkdir(parents=True, exist_ok=False)
    comparison = []
    dump_csv(path / "r3.csv", r3_records())
    dump_csv(path / "r2.csv", r2_records(comparison))
    dump_csv(path / "r4.csv", comparison)
    summary = summarize(path)
    (path / "summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n",
                                       encoding="utf-8")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    print(json.dumps(run(parser.parse_args().output), indent=2))
