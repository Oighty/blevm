#!/usr/bin/env python3
"""Compare local Blood builds with alternating order and a fixed per-case workload."""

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
    return row["samples_ns"], round(seconds * 1e9 / count)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binaries", nargs="+", type=Path)
    parser.add_argument("--rounds", type=int, default=4)
    args = parser.parse_args()
    if args.rounds < 1:
        parser.error("select at least one round")
    binaries = [path.resolve() for path in args.binaries]
    baseline = json.loads((BENCH / "results/baseline.json").read_text())["results"]
    samples = {(case, binary): ([], []) for case in ITERATIONS for binary in binaries}
    for r in range(args.rounds):
        first = r % len(binaries)
        for case, count in ITERATIONS.items():
            for binary in binaries[first:] + binaries[:first]:
                wall, cpu = measure(binary, case, count, baseline[case])
                times, costs = samples[case, binary]
                times.extend(wall)
                costs.append(cpu)
    print("case\tbuild\twall_ns\tprocess_cpu_ns_per_iteration")
    for (case, binary), (times, costs) in samples.items():
        print(case, binary, int(statistics.median(times)), int(statistics.median(costs)), sep="\t")


if __name__ == "__main__":
    main()
