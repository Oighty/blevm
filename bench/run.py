#!/usr/bin/env python3
"""Reproducible 3-way EVM benchmark & parity harness (blevm vs alloy-rs/evm2 vs bluealloy/revm).

Wall times pool individual execution samples. Process CPU times are round
means over the same calls, corrected for the median empty clock interval.
"""

import argparse
import json
import os
import platform
import statistics
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CASES_JSON = ROOT / "bench" / "cases.json"
RUST_BIN = ROOT / "bench" / "rust-runner" / "target" / "release" / "blevm-rust-bench"


def run_cmd(cmd: list[str]) -> str:
    proc = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return proc.stdout


def git_rev(path: str) -> str:
    try:
        return run_cmd(["git", "-C", path, "rev-parse", "--short=12", "HEAD"]).strip()
    except Exception:
        return "unknown"


def get_meta(blevm_bin: str) -> dict:
    blood_ver = run_cmd(["/home/box/.blood/bin/blood", "--version"]).strip()
    rustc_ver = run_cmd([os.path.expanduser("~/.cargo/bin/rustc"), "--version"]).strip()
    cpu_model = "unknown"
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                cpu_model = line.split(":", 1)[1].strip()
                break
    except Exception:
        pass
    load1, load5, load15 = os.getloadavg()
    return {
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "os": platform.platform(),
        "cpu": cpu_model,
        "cores": os.cpu_count(),
        "load_avg_start": [round(load1, 2), round(load5, 2), round(load15, 2)],
        "blood_version": blood_ver,
        "rustc_version": rustc_ver,
        "blevm_commit": git_rev(str(ROOT)),
        "blevm_bin": blevm_bin,
        "evm2_commit": git_rev("/tmp/ref-alloy-evm2"),
        "revm_commit": git_rev("/tmp/ref-revm"),
    }


@dataclass
class Samples:
    wall_ns: list[int] = field(default_factory=list)
    cpu_ns_raw: list[int] = field(default_factory=list)
    cpu_overhead_ns: list[int] = field(default_factory=list)
    cpu_ns_total: list[int] = field(default_factory=list)
    cpu_ns_per_iter: list[int] = field(default_factory=list)


def summarize(samples: Samples, gas: int) -> dict:
    s = sorted(samples.wall_ns)
    n = len(s)
    med = int(statistics.median(s))
    q1 = s[n // 4]
    q3 = s[(3 * n) // 4]
    cpu = samples.cpu_ns_per_iter
    cpu_med = statistics.median(cpu)
    return {
        "n": n,
        "median_ns": med,
        "min_ns": s[0],
        "max_ns": s[-1],
        "iqr_ns": q3 - q1,
        "mgas_per_sec": round(gas * 1000 / med, 2) if med > 0 else 0.0,
        "cpu_ns_raw_by_round": samples.cpu_ns_raw,
        "cpu_overhead_ns_by_round": samples.cpu_overhead_ns,
        "cpu_ns_total_by_round": samples.cpu_ns_total,
        "cpu_ns_per_iter_by_round": cpu,
        "cpu_median_ns": cpu_med,
        "cpu_min_ns": min(cpu),
        "cpu_max_ns": max(cpu),
        "compute_mgas_per_sec": round(gas * 1000 / cpu_med, 2),
    }


def fmt_time(ns: int) -> str:
    if ns >= 1_000_000:
        return f"{ns / 1e6:.3f} ms"
    if ns >= 1_000:
        return f"{ns / 1e3:.2f} us"
    return f"{ns} ns"


def print_comparison(results: dict) -> None:
    print("Median time per iteration. Throughput columns divide blevm Mgas/s by each Rust engine's Mgas/s; above 1.00x means blevm is faster.")
    for title, time_key, rate_key in (
        ("Wall time (pooled samples) and wall Mgas/s", "median_ns", "mgas_per_sec"),
        ("Process CPU time (round means) and compute Mgas/s", "cpu_median_ns", "compute_mgas_per_sec"),
    ):
        print(f"\n{title}\n")
        print("| Benchmark | Exec Gas | blevm µs | evm2 µs | revm µs | vs evm2 | vs revm |"
              " blevm Mgas/s | evm2 Mgas/s | revm Mgas/s | blevm allocs / copies | Parity |")
        print("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|")
        for name, row in results.items():
            b, e, r = (row["engines"][eng] for eng in ("blevm", "evm2", "revm"))
            times = " | ".join(f"{st[time_key] / 1000:.2f}" for st in (b, e, r))
            rates = " | ".join(f"{st[rate_key]:.2f}" for st in (b, e, r))
            perf = row["blevm_perf"]
            print(f"| `{name}` | {row['execution_gas_used']:,} | {times} |"
                  f" {b[rate_key]/e[rate_key]:.2f}x | {b[rate_key]/r[rate_key]:.2f}x | {rates} |"
                  f" {perf['heap_allocs_per_iter']} / {perf['buffer_copies_per_iter']} | PASS |")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rounds", type=int, default=5)
    ap.add_argument("--blevm-bin", default="/tmp/blevm-bench")
    ap.add_argument("--cases", default=str(CASES_JSON))
    ap.add_argument("--case", default="all")
    ap.add_argument("--blevm-only", action="store_true")
    ap.add_argument("--out", default=None)
    ap.add_argument("--compare", default=None)
    args = ap.parse_args()

    meta = get_meta(args.blevm_bin)
    engines = ["blevm"] if args.blevm_only else ["blevm", "evm2", "revm"]

    cases = json.loads(Path(args.cases).read_text())["cases"]
    expected = {c["name"]: c["iters"] for c in cases if args.case in ("all", c["name"])}
    if not expected or args.rounds < 1:
        ap.error("select at least one case and one round")
    baseline = json.loads(Path(args.compare).read_text())["results"] if args.compare else None

    collected = {name: {eng: Samples() for eng in engines} for name in expected}
    parity_ref: dict[str, dict] = {}
    perf_counters: dict[str, dict] = {}

    for r in range(args.rounds):
        order = engines[r % len(engines):] + engines[:r % len(engines)]
        for eng in order:
            if eng == "blevm":
                raw = run_cmd([args.blevm_bin, "--bench", args.cases, args.case])
            else:
                raw = run_cmd([str(RUST_BIN), eng, args.cases, args.case])
            rows = json.loads(raw)
            if len(rows) != len(expected) or {row["name"] for row in rows} != expected.keys():
                print(f"INCOMPLETE ROUND {r + 1} ({eng})", file=sys.stderr)
                return 1
            for row in rows:
                name = row["name"]
                if row["engine"] != eng or len(row["samples_ns"]) != expected[name]:
                    print(f"INVALID SAMPLES on {name} ({eng})", file=sys.stderr)
                    return 1
                raw_cpu = row.get("cpu_ns_raw")
                overhead = row.get("cpu_overhead_ns")
                total = row.get("cpu_ns_total")
                per_iter = row.get("cpu_ns_per_iter")
                if (row["iters"] != expected[name] or expected[name] <= 0
                        or not all(type(x) is int and x > 0 for x in (raw_cpu, overhead, total, per_iter))
                        or raw_cpu - overhead * expected[name] != total
                        or total // expected[name] != per_iter):
                    print(f"INVALID CPU TIME on {name} ({eng}) in round {r + 1}", file=sys.stderr)
                    return 1
                samples = collected[name][eng]
                samples.wall_ns.extend(row["samples_ns"])
                samples.cpu_ns_raw.append(raw_cpu)
                samples.cpu_overhead_ns.append(overhead)
                samples.cpu_ns_total.append(total)
                samples.cpu_ns_per_iter.append(per_iter)
                if eng == "blevm":
                    perf_counters[name] = {
                        "heap_allocs_per_iter": row.get("heap_allocs_per_iter", 0),
                        "buffer_copies_per_iter": row.get("buffer_copies_per_iter", 0),
                    }
                key_check = {
                    "exit": row["exit"],
                    "execution_gas_used": row["execution_gas_used"],
                    "return_hex": row["return_hex"],
                }
                if baseline is not None and any(baseline[name][k] != v for k, v in key_check.items()):
                    print(f"BASELINE PARITY FAILURE on {name} ({eng}) {key_check}", file=sys.stderr)
                    return 1
                if name not in parity_ref:
                    parity_ref[name] = key_check
                elif parity_ref[name] != key_check:
                    print(f"PARITY FAILURE on {name} ({eng}):", file=sys.stderr)
                    print(f"  expected: {parity_ref[name]}", file=sys.stderr)
                    print(f"  got:      {key_check}", file=sys.stderr)
                    return 1
        print(f"round {r + 1}/{args.rounds} ok ({len(expected)}/{len(expected)} cases, order={order})", file=sys.stderr)

    results = {}
    for name, eng_map in collected.items():
        gas = parity_ref[name]["execution_gas_used"]
        entry = {
            "exit": parity_ref[name]["exit"],
            "execution_gas_used": gas,
            "return_hex": parity_ref[name]["return_hex"],
            "parity_ok": True,
            "blevm_perf": perf_counters.get(name, {}),
            "engines": {},
        }
        for eng, samples in eng_map.items():
            entry["engines"][eng] = summarize(samples, gas)
        results[name] = entry

    payload = {"meta": meta, "rounds": args.rounds, "results": results}
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps(payload, indent=2) + "\n")

    print()
    if baseline and not args.blevm_only:
        print("Wall throughput. Throughput columns divide blevm Mgas/s by each engine's Mgas/s; above 1.00x means blevm is faster.")
        print("| Benchmark | Exec Gas | blevm | evm2 | revm | vs evm2 | vs revm | Parity |")
        print("|---|---:|---:|---:|---:|---:|---:|---|")
        for name, row in results.items():
            b1 = row["engines"]["blevm"]
            e1 = row["engines"]["evm2"]
            r1 = row["engines"]["revm"]
            print(f"| `{name}` | {row['execution_gas_used']:,} | {b1['mgas_per_sec']:.2f} | {e1['mgas_per_sec']:.2f} | {r1['mgas_per_sec']:.2f} | {b1['mgas_per_sec']/e1['mgas_per_sec']:.2f}x | {b1['mgas_per_sec']/r1['mgas_per_sec']:.2f}x | PASS |")
        print()
    if not args.blevm_only:
        print_comparison(results)
    else:
        print("| Benchmark | Exec Gas | Wall µs | Wall min | Wall max | Wall Mgas/s | CPU µs | Compute Mgas/s | allocs | copies |")
        print("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
        for name, row in results.items():
            st = row["engines"]["blevm"]
            al = row["blevm_perf"].get("heap_allocs_per_iter", 0)
            cp = row["blevm_perf"].get("buffer_copies_per_iter", 0)
            print(f"| `{name}` | {row['execution_gas_used']:,} | {st['median_ns']/1000:.2f} |"
                  f" {fmt_time(st['min_ns'])} | {fmt_time(st['max_ns'])} | {st['mgas_per_sec']:.2f} |"
                  f" {st['cpu_median_ns']/1000:.2f} | {st['compute_mgas_per_sec']:.2f} | {al} | {cp} |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
