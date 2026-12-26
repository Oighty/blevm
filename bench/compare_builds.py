#!/usr/bin/env python3
"""Compare local Blood builds with alternating order and a fixed per-case workload.

Whole-child CPU includes startup, fixture parsing and JSON output. The in-process
CPU field uses the runner's corrected execution times when available.
"""

import argparse
import json
import resource
import statistics
import subprocess
from pathlib import Path

BENCH = Path(__file__).resolve().parent
ITERATIONS = {
    "fibonacci-calldata": 350,
    "factorial": 350,
    "bswap64": 10000,
    "counter": 15000,
    "erc20_transfer": 5,
    "hash_10k": 7,
    "snailtracer": 1,
    "subcall_1000_1wei": 100,
}


def measure(binary, case, count, reference):
    start = resource.getrusage(resource.RUSAGE_CHILDREN)
    row, = json.loads(subprocess.check_output([
        binary, "--bench", BENCH / "cases.json", case, str(count),
    ]))
    end = resource.getrusage(resource.RUSAGE_CHILDREN)
    seconds = end.ru_utime - start.ru_utime + end.ru_stime - start.ru_stime
    if row["name"] != case or len(row["samples_ns"]) != count:
        raise SystemExit(f"Unexpected case or sample count from {binary} for {case}")
    for field in ("exit", "execution_gas_used", "return_hex"):
        if row[field] != reference[field]:
            raise SystemExit(f"{binary} disagrees with baseline on {case} {field}")
    return row["samples_ns"], round(seconds * 1e9 / count), row.get("cpu_ns_per_iter")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binaries", nargs="+", type=Path)
    parser.add_argument("--rounds", type=int, default=4)
    args = parser.parse_args()
    if args.rounds < 1:
        parser.error("select at least one round")
    binaries = [path.resolve() for path in args.binaries]
    baseline = json.loads((BENCH / "results/current.json").read_text())["results"]
    samples = {(case, binary): ([], [], []) for case in ITERATIONS for binary in binaries}
    for r in range(args.rounds):
        first = r % len(binaries)
        for case, count in ITERATIONS.items():
            for binary in binaries[first:] + binaries[:first]:
                wall, child_cpu, loop_cpu = measure(binary, case, count, baseline[case])
                times, child_costs, loop_costs = samples[case, binary]
                times.extend(wall)
                child_costs.append(child_cpu)
                if loop_cpu is not None:
                    loop_costs.append(loop_cpu)
    print("case\tbuild\twall_ns\twhole_child_cpu_ns_per_iter\tcpu_ns_per_iter\tcpu_ns_per_iter_by_round")
    for (case, binary), (times, child_costs, loop_costs) in samples.items():
        loop_median = int(statistics.median(loop_costs)) if loop_costs else "n/a"
        print(case, binary, int(statistics.median(times)), int(statistics.median(child_costs)),
              loop_median, ",".join(map(str, loop_costs)), sep="\t")


if __name__ == "__main__":
    main()
