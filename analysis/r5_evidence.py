"""Read-only access to the published inputs. Shared I/O, no decision or bound logic."""
from __future__ import annotations

import csv
import io
import json
from pathlib import Path
import subprocess
import tarfile

ROOT = Path(__file__).resolve().parents[1]
R2 = "4a419f338d70068fa988fa97027734cdcda0a036:results/r2_grid_v1"
R3 = "8663e0dcf576ab156535ff7403bb7e4715091357:results/r3_confirmation_v1"
R4 = "b0c274f6be0d810b873184f0e81af41039f1a300:results/r4_dual_comparison_v1"


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def _table(source, name, columns, expected):
    blob = subprocess.check_output(["git", "show", f"{source}/{name}.csv"], cwd=ROOT)
    records = {}
    for row in csv.DictReader(io.StringIO(blob.decode("utf-8-sig"))):
        key = tuple(row[c] for c in columns)
        require(key not in records, f"duplicate published row {key}")
        records[key] = row
    require(len(records) == expected, f"incomplete published table {name}")
    return records


def _graphs(source):
    revision, directory = source.split(":")
    command = ["git", "archive", "--format=tar", revision, f"{directory}/graphs"]
    # Read members in memory. There is no extraction and no reconstruction from seeds.
    with subprocess.Popen(command, stdout=subprocess.PIPE, cwd=ROOT) as proc:
        with tarfile.open(mode="r|", fileobj=proc.stdout) as archive:
            for item in archive:
                if item.isfile() and item.name.endswith(".json"):
                    graph = json.load(archive.extractfile(item))
                    name = Path(item.name).stem
                    require(graph["status"] == "complete" and
                            graph["task"]["base_graph_id"] == name, f"bad source {name}")
                    yield name, graph
        proc.stdout.read()
        if proc.wait():
            raise RuntimeError(f"git archive failed for {revision}")


def r3_inputs():
    labels = _table(R3, "endpoint_results", ("base_graph_id", "direction", "replica"), 12000)
    expected = {f"r3-confirm-r{i:04}" for i in range(3000)}
    for name, graph in _graphs(R3):
        require(name in expected, f"unexpected source {name}")
        expected.remove(name)
        chains = graph["chains"]
        require(len(chains) == 4 and {(c["direction"], c["replica"]) for c in chains} ==
                {(-1, 0), (-1, 1), (1, 0), (1, 1)}, f"missing or repeated chain {name}")
        for chain in chains:
            key = (name, str(chain["direction"]), str(chain["replica"]))
            row = labels.pop(key)
            endpoint, = chain["endpoints"]
            require(len(endpoint["sets"]) == 12 and row["instance_id"] == endpoint["instance_id"]
                    and int(row["chain_seed"]) == chain["seed"]
                    and int(row["exposure"]) == endpoint["exposure"]
                    and all(int(row[x]) == endpoint["values"][x]
                            for x in ("greedy", "optimum", "forced_optimum", "first_loss")),
                    f"endpoint differs from published table {key}")
            yield key, endpoint["sets"], row
    require(not expected and not labels, "R3 graph set incomplete")


def r2_inputs():
    keys = ("base_graph_id", "k")
    source = _table(R2, "budget_results", keys, 13000)
    old = _table(R4, "budget_results", keys, 13000)
    expected = {f"r2-exploration-n{n}-d{d}-r{i:04}"
                for n in (12, 16, 20) for d in (2, 3, 4) for i in range(200)}
    for name, graph in _graphs(R2):
        task = graph["task"]
        n, d = task["n"], task["d"]
        require(name in expected and len(graph["sets"]) == n and
                name == f"r2-exploration-n{n}-d{d}-r{task['repetition']:04}",
                f"unexpected graph {name}")
        expected.remove(name)
        data = {}
        for val in graph["values"]:
            k = val["k"]
            key = (name, str(k))
            row = source.pop(key)
            r4 = old.pop(key)
            require(val["reference_status"] == "optimal"
                    and all(row[x] == r4[x] == str(val[x]) for x in ("greedy", "optimum", "instance_id"))
                    and all(row[x] == r4[x] == str(task[x]) for x in ("n", "d")),
                    f"R2/R4 linkage differs {key}")
            data[k] = r4
        require(sorted(data) == task["budgets"], f"incomplete published budgets {name}")
        yield name, n, d, graph["sets"], data
    require(not expected and not source and not old, "R2 graph set incomplete")


def history_rows():
    """The 60 pilot cases and 6,000 confirmation cases, without functional fixtures."""
    for tag, folder, population, n in (("R1", "r1_prefix_exchange_v1", "pilot", 60),
                                      ("R1c", "r1c_confirmation_v1", "confirmation", 6000)):
        seen = set()
        with (ROOT / "experiments" / folder / "paths.jsonl").open(encoding="utf-8") as stream:
            for line in stream:
                item = json.loads(line)
                if tag == "R1" and item["population"] == "fixture":
                    continue
                key = (item["case_id"], item["repetition"])
                require(item["population"] == population and item["k"] == 4 and key not in seen,
                        "unexpected pilot or confirmation row")
                seen.add(key)
                yield tag, item
        require(seen == {(case, i) for case in ("overlap", "overlap_control")
                         for i in range(n//2)}, "history incomplete")


def dump_csv(path, records):
    records = iter(records)
    first = next(records)
    with path.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(first), lineterminator="\n")
        writer.writeheader()
        writer.writerow(first)
        writer.writerows(records)


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as stream:
        yield from csv.DictReader(stream)
