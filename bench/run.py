#!/usr/bin/env python3
"""Reproducible 3-way EVM benchmark & parity harness (blevm vs alloy-rs/evm2 vs bluealloy/revm)."""

import argparse
import json
import os
import platform
import statistics
import subprocess
import sys
import time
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


def summarize(samples: list[int], gas: int) -> dict:
    s = sorted(samples)
    n = len(s)
    med = int(statistics.median(s))
    q1 = s[n // 4]
    q3 = s[(3 * n) // 4]
    mgas_s = (gas / (med / 1e9)) / 1e6 if med > 0 else 0.0
    return {
        "n": n,
        "median_ns": med,
        "min_ns": s[0],
        "max_ns": s[-1],
        "iqr_ns": q3 - q1,
        "mgas_per_sec": round(mgas_s, 2),
    }


def fmt_time(ns: int) -> str:
    if ns >= 1_000_000:
        return f"{ns / 1e6:.3f} ms"
    if ns >= 1_000:
        return f"{ns / 1e3:.2f} us"
    return f"{ns} ns"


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

    collected: dict[str, dict[str, list[int]]] = {}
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
                collected.setdefault(name, {}).setdefault(eng, []).extend(row["samples_ns"])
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
        print("| Benchmark | Exec Gas | blevm (before) | blevm (after) | Speedup | evm2 | revm | after / evm2 | after / revm | Parity |")
        print("|---|---:|---:|---:|---:|---:|---:|---:|---:|---|")
        for name, row in results.items():
            b0 = baseline[name]["engines"]["blevm"]["median_ns"]
            b1 = row["engines"]["blevm"]["median_ns"]
            e1 = row["engines"]["evm2"]["median_ns"]
            r1 = row["engines"]["revm"]["median_ns"]
            sp = b0 / b1 if b1 > 0 else 0.0
            print(f"| `{name}` | {row['execution_gas_used']:,} | {fmt_time(b0)} | {fmt_time(b1)} | **{sp:.2f}x** | {fmt_time(e1)} | {fmt_time(r1)} | {b1/e1:.2f}x | {b1/r1:.2f}x | PASS |")
    elif not args.blevm_only:
        print("| Benchmark | Exec Gas | blevm (median) | evm2 (median) | revm (median) | blevm / evm2 | blevm / revm | allocs | copies | Parity |")
        print("|---|---:|---:|---:|---:|---:|---:|---:|---:|---|")
        for name, row in results.items():
            b = row["engines"]["blevm"]["median_ns"]
            e = row["engines"]["evm2"]["median_ns"]
            r = row["engines"]["revm"]["median_ns"]
            al = row["blevm_perf"].get("heap_allocs_per_iter", 0)
            cp = row["blevm_perf"].get("buffer_copies_per_iter", 0)
            print(f"| `{name}` | {row['execution_gas_used']:,} | {fmt_time(b)} | {fmt_time(e)} | {fmt_time(r)} | {b/e:.2f}x | {b/r:.2f}x | {al} | {cp} | PASS |")
    else:
        print("| Benchmark | Exec Gas | blevm (median) | min | max | Mgas/s | allocs | copies |")
        print("|---|---:|---:|---:|---:|---:|---:|---:|")
        for name, row in results.items():
            st = row["engines"]["blevm"]
            al = row["blevm_perf"].get("heap_allocs_per_iter", 0)
            cp = row["blevm_perf"].get("buffer_copies_per_iter", 0)
            print(f"| `{name}` | {row['execution_gas_used']:,} | {fmt_time(st['median_ns'])} | {fmt_time(st['min_ns'])} | {fmt_time(st['max_ns'])} | {st['mgas_per_sec']:.2f} | {al} | {cp} |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
