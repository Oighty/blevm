# Cancun interpreter benchmarks

**8/8 cases matched in all five rounds.** The geometric mean of the eight frozen-to-optimized speedups was **2.16×**, with equal weight per case. Snailtracer fell from 569.05 to 144.45 ms. Factorial fell from 201.77 to 60.97 µs. The biggest allocation change was ERC-20, from 10,055 to 63 heap allocations per execution.

blevm recorded lower medians than both Rust engines on ERC-20 and the subcall loop. The ERC-20 spread exceeds the gap between all three engines. On subcalls the lead over evm2 was only 6 µs. Treat those rankings cautiously. The largest remaining wall-clock gaps were against evm2 on snailtracer and against revm on the hash loop.

## Five interleaved rounds

[Before](bench/results/baseline.json) and [after](bench/results/optimized.json) use the same release flags. Times are **median (IQR) in µs**. Speedup is before divided by after. The next two ratios divide optimized blevm time by the corresponding Rust time, so smaller is better. All exits were `Success`.

| Case | Exec gas | Before | After | Speedup | alloy-rs/evm2 | bluealloy/revm | After / evm2 | After / revm | Parity |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `fibonacci-calldata` | 63,051 | 162.253 (6.121) | 51.656 (2.802) | **3.14×** | 25.127 (0.141) | 49.983 (0.694) | 2.06× | 1.03× | 5/5 |
| `factorial` | 66,051 | 201.768 (5.694) | 60.965 (2.546) | **3.31×** | 24.497 (0.427) | 57.192 (1.294) | 2.49× | 1.07× | 5/5 |
| `bswap64` | 770 | 4.578 (0.070) | 2.144 (0.050) | **2.14×** | 1.614 (0.055) | 1.504 (0.080) | 1.33× | 1.43× | 5/5 |
| `counter` | 22,299 | 1.842 (0.032) | 1.218 (0.084) | **1.51×** | 1.565 (0.096) | 1.059 (0.065) | 0.78× | 1.15× | 5/5 |
| `erc20_transfer` | 13,508,786 | 20,081.398 (36,278.130) | 9,739.640 (15,675.493) | **2.06×** | 10,514.950 (25,099.344) | 10,296.664 (9,744.618) | 0.93× | 0.95× | 5/5 |
| `hash_10k` | 2,551,843 | 13,185.113 (20,619.807) | 12,633.274 (18,013.094) | **1.04×** | 4,696.338 (20,096.294) | 4,606.748 (1,042.332) | 2.69× | 2.74× | 5/5 |
| `snailtracer` | 205,066,838 | 569,050.769 (596,884.277) | 144,453.704 (128,430.798) | **3.94×** | 49,323.913 (20,837.054) | 87,013.638 (31,000.642) | 2.93× | 1.66× | 5/5 |
| `subcall_1000_1wei` | 6,850,505 | 390.030 (60.758) | 236.198 (20.516) | **1.65×** | 242.173 (3.650) | 270.567 (4.513) | 0.98× | 0.87× | 5/5 |

Throughput is **Mgas/s**. Warmups are per round. Sample counts are per engine over five rounds. Allocations and buffer copies are per execution, measured by `std.perf.heap_allocs()` and `std.perf.buffer_copies()` around the same Blood call as the timer. The CLI averages the counter deltas with integer division. The JSON retains the final round's counters. A buffer copy counts a runtime event. It does not count every load, store or libc copy.

| Case | Warmups | Samples | Before | After | evm2 | revm | Blood allocations | Blood copies |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `fibonacci-calldata` | 20 | 1,000 | 388.60 | 1,220.59 | 2,509.29 | 1,261.45 | 16 → 11 | 1 → 1 |
| `factorial` | 20 | 1,000 | 327.36 | 1,083.42 | 2,696.29 | 1,154.90 | 16 → 11 | 1 → 1 |
| `bswap64` | 50 | 5,000 | 168.20 | 359.14 | 477.08 | 511.97 | 19 → 14 | 1 → 1 |
| `counter` | 50 | 5,000 | 12,105.86 | 18,307.88 | 14,248.56 | 21,056.66 | 25 → 20 | 1 → 1 |
| `erc20_transfer` | 20 | 1,000 | 672.70 | 1,386.99 | 1,284.72 | 1,311.96 | 10,055 → 63 | 1 → 1 |
| `hash_10k` | 2 | 50 | 193.54 | 201.99 | 543.37 | 553.94 | 30 → 25 | 1 → 1 |
| `snailtracer` | 1 | 25 | 360.37 | 1,419.60 | 4,157.55 | 2,356.72 | 88 → 82 | 1 → 1 |
| `subcall_1000_1wei` | 5 | 250 | 17,564.05 | 29,003.23 | 28,287.65 | 25,319.07 | 2,030 → 26 | 1,001 → 2 |

The guest was busy. The optimized hash loop had an 18.01 ms IQR on a 12.63 ms median, and snailtracer had just 25 samples. The two five-round runs took place at different times. The unfiltered 1.04× hash result above is the wall-clock comparison. In a separate short run the same binaries used 9.03 and 4.38 ms of process CPU per hash-loop execution. These measurements answer different questions.

## Where the time went

I used `blood guide perf`, then built the original source with symbols for sampling. Linux `perf` was absent. Blood fell back to its SIGPROF helper. It reports function self-time and explicitly cannot supply line samples or PMU counters with this backend. The source locations below come from allocation instrumentation and annotated assembly. The short profiles had 53–91 mapped samples each, so the percentages identify large costs only.

| Case | Baseline sampling and allocation evidence |
|---|---|
| Fibonacci | 50.7% arithmetic, 19.4% stack opcodes and 11.9% shuffle |
| Factorial | 44.0% arithmetic, 25.3% stack opcodes, 13.2% shuffle and 6.6% wide multiply |
| bswap64 | 25.0% arithmetic, 19.4% execution setup and 16.7% stack opcodes |
| counter | 16.9% in `execute`, 11.7% arithmetic and 9.1% map insertion |
| ERC-20 | 41.5% in Keccak-f. Five runs allocated 25,005 topic buffers and 25,005 byte buffers in `log_op`. |
| hash_10k | 43.4% in Keccak-f, 20.8% arithmetic and 7.5% memory expansion |
| snailtracer | 36.6% arithmetic, 21.1% stack opcodes, 9.9% shuffle and 5.6% expansion |
| subcalls | 21.1% in libc. Ten runs showed 10,010 host code clones and 10,010 jump vector allocations. |

### Measured changes

These are **process CPU µs per execution** from a separate three-round comparison. The order rotates by one build each round. Each cell is the median of three child user-plus-system times divided by the case iteration count. It includes startup, fixture decoding and JSON output. This especially affects the short cases. The middle columns are cumulative development builds with symbols. The two endpoints are the actual stripped benchmark binaries. Use these rows to locate changes, with small differences subject to noise and code layout.

| Case | Frozen | Stack | Memory | Words | Journal | Reuse | Locals | Dispatch | Final |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `fibonacci-calldata` | 164.85 | 81.05 | 84.14 | 60.39 | 60.22 | 61.51 | 58.42 | 57.01 | 59.85 |
| `factorial` | 205.19 | 102.07 | 103.26 | 68.02 | 67.69 | 68.63 | 68.71 | 63.90 | 64.24 |
| `bswap64` | 4.78 | 3.78 | 3.06 | 2.69 | 2.45 | 2.46 | 2.46 | 2.37 | 2.33 |
| `counter` | 2.01 | 1.79 | 1.64 | 1.53 | 1.37 | 1.36 | 1.37 | 1.38 | 1.36 |
| `erc20_transfer` | 12,820.00 | 10,886.80 | 10,519.60 | 9,468.60 | 8,262.40 | 8,203.00 | 8,146.40 | 7,950.80 | 8,074.60 |
| `hash_10k` | 9,028.57 | 6,910.43 | 5,454.00 | 4,785.71 | 4,781.29 | 4,670.29 | 4,704.29 | 4,428.57 | 4,377.86 |
| `snailtracer` | 245,061.00 | 159,127.00 | 142,847.00 | 101,779.00 | 99,337.00 | 101,280.00 | 90,524.00 | 93,405.00 | 91,259.00 |
| `subcall_1000_1wei` | 355.38 | 281.32 | 282.54 | 254.99 | 264.60 | 255.69 | 254.43 | 248.73 | 235.37 |

1. **Stack.** Inline gas and stack helpers, pop through the vector primitive, update arithmetic operands in place, truncate once and read complete PUSH1/PUSH2 immediates directly. CPU time roughly halved on Fibonacci and factorial. The existing height contracts, PUSH padding and stack fault behavior remain covered by tests.
2. **Memory.** Move expansion out of the common path, grow with zero-filling `resize_u8`, read four big-endian limbs, and use bulk copies including overlap-safe MCOPY. Allocate the JUMPDEST bitset on the first taken jump. The hash loop used 21% less CPU at this step. Subcalls lost 1,000 jump allocations with little change in CPU time.
3. **Words.** Return a plain U256 from the validated binary operation, dispatch stack instructions early and use single-limb multiply, division and remainder when both inputs fit. The multiply retains both limbs of the result. Mask addresses directly. Factorial used 34% less CPU and snailtracer 29% less. Full-width fallback, shifts, comparisons, wide reduction and endian primitives still come from the unchanged vendored `uint`.
4. **Journal.** Reserve the initial warm set. Pack log topics and bytes in two append-only buffers with per-log end offsets. A root that starts empty needs one undo entry per new storage key. Nested scopes retain their undo history. ERC-20 used 13% less CPU at this step. Its five-run allocation profile dropped from 28.7 to 11.4 MiB of cumulative requests, including setup.
5. **Reuse.** Move a finished child's input, stack and memory buffers into the next child after clearing their lengths. Reuse immutable code and its jump map only on a matching code address with no deployed override. The subcall case went from 1,025 allocations and 1,001 copies at the previous step to 26 and 2. CPU fell 3%. The two remaining clones acquire root and first callee code.
6. **Locals and dispatch.** Keep gas and PC local across common instructions. Snailtracer used 11% less CPU at that step. Splitting ADD/SUB from the general word path and simplifying shuffle indices then cut factorial CPU by 7%, while snailtracer rose 3%.
7. **Final.** Use `Map.replace` to capture old values during writes and group operand checks for calls and memory areas. This step also includes the EIP-7610 check and preserves partial stacks on faults. Subcall CPU fell another 5%. The other results were mixed.

### Blood 0.0.23 code generation

- The original linked arithmetic path spilled 32-byte words and handled tagged results from fallible helpers. `objdump` showed overlapping loads and stores at offsets 0, 2 and 16, plus a capacity check on pushing the result. ADD already compiled to an add with carry propagation. The larger opportunity was getting words into and out of that operation.
- `blood profile --fn interpret --asm --limit 2` emitted separate bodies for `Silent` and `Recording`. The recording body appends a step. The silent path has no indirect tracer call. The optimized loop still calls `Tracer.before` in source for every opcode. It preserves fault injection and recording.
- The original PUSH path had checked branches for width subtraction and PC advance, and called `memcpy` even for short immediates. Wrapping is scoped to PUSH, shuffle indices and jump scanning. In four paired rounds against the same source with those annotations removed, Fibonacci used 55.38 versus 55.36 CPU µs and factorial used 63.14 versus 62.59. Snailtracer improved from 89.67 to 87.70 CPU ms while subcalls rose from 232 to 245 CPU µs. This control gives little evidence of a consistent speedup from wrapping alone.
- The whole-program static census grew from 668.7 to 717.3 KiB of disassembled code and from 1,481 to 1,589 trap call sites. This includes JSON, sorting and graph exploration. The census counts possible trap sites. Sampling measures which paths run.
- Reprofiling the optimized executable with symbols put Keccak-f at 57.8% of the hash loop and 51.8% of ERC-20. The same run put 76.4% of snailtracer in the inlined interpreter. In the subcall loop, resume, transfer and call preparation together took 37.5%. The value-transfer undo vector still accounted for 4.4 MiB of cumulative allocations over ten iterations.

### Build choice

Thin LTO kept the frozen flags and used less process CPU on five cases, including Fibonacci, factorial and snailtracer. Full LTO produced a smaller executable (490,792 versus 508,384 bytes) and used about 10% less CPU on subcalls. One thin-LTO binary ran the entire official comparison. No PGO, CPU override or per-case flags were used.

Four alternating rounds of [compare_builds.py](bench/compare_builds.py) measured both variants on the final source. All columns are µs per iteration. Wall times use the pooled median of execution samples. CPU times use the process method above. The hash loop in particular shows how much wall time can vary under load.

| Case | Thin wall | Full wall | Thin CPU | Full CPU |
|---|---:|---:|---:|---:|
| `fibonacci-calldata` | 52.338 | 54.067 | 55.155 | 56.660 |
| `factorial` | 60.679 | 62.204 | 63.321 | 65.078 |
| `bswap64` | 2.145 | 2.220 | 2.348 | 2.430 |
| `counter` | 1.203 | 1.169 | 1.362 | 1.329 |
| `erc20_transfer` | 8,199.016 | 8,171.593 | 8,029.500 | 7,957.200 |
| `hash_10k` | 7,798.498 | 4,495.780 | 4,429.642 | 4,564.786 |
| `snailtracer` | 123,014.857 | 120,646.026 | 88,920.500 | 94,694.000 |
| `subcall_1000_1wei` | 234.364 | 206.526 | 243.820 | 218.410 |

## What the clocks include

The first seven [cases](bench/cases.json) come from alloy-rs/evm2. The value-bearing subcall loop comes from bluealloy/revm. The runners use Cancun pricing, identical starting accounts, calldata, block inputs and execution gas. Each round rotates the starting engine. The Rust numbers in the table come from the optimized run. The frozen Blood numbers come from a separate five-round run.

- [Blood](src/bench_cli.blood) prepares calldata before starting the clock. It times `provide { InMemory(db) } { execute(...) }`, including code acquisition, jump analysis, journaling and receipt construction. It builds a fresh delta without applying it to the snapshot.
- [Rust](bench/rust-runner/src/main.rs) constructs bytecode and requests the jump tables before measurement. Database cloning and engine setup are outside the clock. evm2 times `transact(&tx).unwrap().commit()`. revm times `transact_one(tx.clone()).unwrap()`. Both use `std`, `map-foldhash` and `asm-keccak`. Blood uses its standard library's scalar legacy Keccak.
- [run.py](bench/run.py) pools all timed samples per engine and case, then takes the integer median. IQR uses sorted indices `3n/4` and `n/4` rounded down. Throughput is execution gas times 1,000 divided by median nanoseconds. Gas excludes transaction intrinsic gas and precedes refunds.
- The runners report their last result per batch. The harness checks case coverage, sample counts, status, execution gas and every returned byte across engines and rounds. With `--compare` it also checks those result fields against the frozen JSON. This covers eight transactions. It does not compare complete state, logs or every timed iteration. The test and proof suites cover additional behavior.

## Machine and revisions

| Item | Value |
|---|---|
| Guest | Debian GNU/Linux 13 (trixie), Linux 6.12.115+ x86-64, glibc 2.41, KVM |
| CPU | Intel(R) Xeon(R) Processor, family 6 model 207 stepping 2, 1 socket × 8 vCPUs, 1 thread per core, 16,386,408 KiB guest RAM |
| Frozen start, UTC and 1/5/15 minute load | 2026-12-26T04:48:42Z, 64.51 / 63.68 / 62.48 |
| Optimized start, UTC and 1/5/15 minute load | 2026-12-26T05:09:01Z, 61.52 / 62.70 / 63.39 |
| Blood | 0.0.23, build `304e45c1`, store `ce5d0f30`, default x86-64-v3, Debian Clang and LLD 19.1.7 |
| Rust | rustc 1.101.0 (`4fe83d837`, LLVM 23.1.8), cargo 1.101.0 (`6b5fa4792`), release opt-level 3, thin LTO, one codegen unit |
| Driver | Python 3.13.5, no CPU pinning or load isolation |
| blevm | `feat/benchmarks-and-opt` on `ae7763b73616913ef879a3bbbf398730bef40cfc`. Both runs include the uncommitted harness. The optimized run also includes the interpreter changes. |
| alloy-rs/evm2 | [268fe876f6b960b893363b920fdf665bd4a11ac4](https://github.com/alloy-rs/evm2/tree/268fe876f6b960b893363b920fdf665bd4a11ac4) |
| bluealloy/revm | [61eb0f231227db0a89f9cd2cd976cc372b6e94d1](https://github.com/bluealloy/revm/tree/61eb0f231227db0a89f9cd2cd976cc372b6e94d1) |

The Git ID alone cannot distinguish the two builds. These SHA-256 values identify the artifacts used here.

| Artifact | SHA-256 |
|---|---|
| Manifest | `2e33a6ac8d62115e24dead1209bd7e96a1af0b112466eaa796b47e219e97859c` |
| Frozen JSON | `6d294137f30bd2246e2e6e4fdf4d458f7b143e7640f02c0c75fabc402ce5ec62` |
| Frozen executable | `3eb5c94dbaf1d2916e0bdd0dc333f1d1e8c38d91e536c9303792c19da99d79f9` |
| Optimized executable | `bdc30facf7f24922445ffac2e9b6edd960867d5595f7f8beaef0647877592d9a` |
| Rust runner | `db3ce521839a1d1623dde8d6ce8bd782af12273db6c4d6309877674a96fac274` |
| Optimized Blood source list, hashed below | `9c2544d4b843f9cd90ee7c80af658750654039591876442bda655cb8a5e9f3a3` |

## Reproduction

Run from the repository root with the pinned Blood toolchain and the two read-only checkouts at the revisions above. The [Rust manifest](bench/rust-runner/Cargo.toml) expects `/tmp/ref-alloy-evm2` and `/tmp/ref-revm`. The original release runner was reused for both measurements. If absent, build it with `cargo build --locked --release --manifest-path bench/rust-runner/Cargo.toml`. The orchestrator reads compiler versions from `/home/box/.blood/bin/blood` and `~/.cargo/bin/rustc`.

```sh
export PATH=/home/box/.blood/bin:/home/box/.cargo/bin:$PATH
export BLOOD_CACHE_DIR=/tmp/blood-cache
sha256sum package.blood workspace.blood src/*.blood vendor/*/*.blood | sha256sum

blood check
blood lint
blood test
blood test src/properties_tests.blood --seeds 128
scripts/check-linearity.sh
blood run
blood run --release -- --bench bench/cases.json fibonacci-calldata 1

blood build --release --opt 3 --lto thin -o /tmp/blevm-optimized
python3 bench/run.py --rounds 5 --blevm-bin /tmp/blevm-optimized --out bench/results/optimized.json --compare bench/results/baseline.json
```

The verification run passed 56 tests, all six properties at 128 seeds each, and both compile-fail probes. Lint reported zero findings. The three exact graphs covered 41,690 states and 137,531 edges. Replacing STATICCALL with CALL still produced `[Action.StaticCall, Action.Store, Action.Stop]`. The CI smoke step checks the Fibonacci result against the frozen JSON without a Rust build.

### Rebuild the baseline and compare compiler settings

The benchmark CLI was added after the base commit. Restore that commit's interpreter with the current CLI and main entry to reproduce the old executable. This yielded the exact frozen SHA-256 here. Write any fresh baseline measurements to a separate file.

```sh
scratch=$(mktemp -d "$PWD/.probe.XXXXXXXX")
mkdir "$scratch/project"
git archive ae7763b73616913ef879a3bbbf398730bef40cfc package.blood workspace.blood src vendor | tar -x -C "$scratch/project"
cp src/main.blood src/bench_cli.blood "$scratch/project/src/"
(cd "$scratch/project" && blood build --release --opt 3 --lto thin -o /tmp/blevm-rebuilt)
sha256sum /tmp/blevm-rebuilt
python3 bench/run.py --rounds 5 --blevm-bin /tmp/blevm-rebuilt --out /tmp/blevm-rebuilt.json
blood build --release --opt 3 --lto full -o /tmp/blevm-full
python3 bench/compare_builds.py --rounds 4 /tmp/blevm-optimized /tmp/blevm-full
```

For the overflow control, copy the optimized `src/*.blood` into the disposable project's `src/`, remove the three `@overflow(wrap)` lines there, rebuild with thin LTO and pass that executable as the second argument to `compare_builds.py`. The intermediate development builds in the CPU table are local measurements. The source tree contains the two reproducible endpoints.

### Profile a build

The following commands use Blood's profiler helpers from [bf06b569](https://github.com/anomalyco/blood/tree/bf06b569ead3ad09daa354f34d08e836e1f1a02f/tools/prof). Run from either source tree with the manifest path set to this checkout's file. Use the arithmetic assembly command on the original tree, where that helper was separately visible. `--no-checksum` allows varying timing samples in profiler output. It does not change benchmark parity checks.

```sh
cases="$PWD/bench/cases.json"
export PROF_DIR=/tmp/bl-prof
sh /tmp/ref-blood/tools/prof/build.sh "$PROF_DIR"
blood guide perf
blood build --release --opt 3 --lto thin --symbols -o /tmp/blevm-profile
blood profile blevm.main --release --static --limit 40
blood profile blevm.main --release --asm --fn interpret --limit 2
blood profile blevm.main --release --asm --fn arithmetic --limit 1
for pair in 'fibonacci-calldata 1600' 'factorial 1600' 'bswap64 60000' 'counter 150000' \
            'erc20_transfer 20' 'hash_10k 25' 'snailtracer 1' 'subcall_1000_1wei 900'
do
    set -- $pair
    blood profile --bin /tmp/blevm-profile --lines --runs 1 --no-checksum -- --bench "$cases" "$1" "$2"
done
blood profile --bin /tmp/blevm-profile --alloc --runs 1 --no-checksum -- --bench "$cases" erc20_transfer 5
blood profile --bin /tmp/blevm-profile --alloc --runs 1 --no-checksum -- --bench "$cases" subcall_1000_1wei 10
```

The longer follow-up samples used the same SIGPROF library directly with 200 hash, 120 ERC-20, 10 snailtracer or 6,000 subcall executions. For example, run `LD_PRELOAD="$PROF_DIR/libprof.so" /tmp/blevm-profile --bench "$cases" hash_10k 200 >/dev/null`.
