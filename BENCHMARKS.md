# Cancun interpreter benchmarks

**8/8 transactions matched in each of five interleaved rounds** against alloy-rs/evm2 and bluealloy/revm. All exited with `Success`. See the [results and per-round CPU measurements](bench/results/current.json).

blevm used less process CPU than both Rust runners on counter and the value-bearing subcall loop. On Fibonacci and factorial it used about 11% less than revm and 65% and 87% more than evm2, respectively. Snailtracer had the largest absolute gap, at 80.22 ms of CPU for blevm, 42.62 ms for evm2 and 73.50 ms for revm.

## Process CPU and compute throughput

Both ratio columns divide **blevm time by the named engine's time**. Values below 1 favor blevm. Higher Mgas/s means more execution gas processed per second on that case. Gas prices vary by opcode, so compare engines within a row.

| Case | blevm µs | evm2 µs | revm µs | / evm2 | / revm | blevm Mgas/s | evm2 Mgas/s | revm Mgas/s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `fibonacci-calldata` | 44.951 | 27.325 | 50.644 | 1.65× | 0.89× | 1,402.66 | 2,307.45 | 1,244.98 |
| `factorial` | 51.564 | 27.547 | 57.904 | 1.87× | 0.89× | 1,280.95 | 2,397.76 | 1,140.70 |
| `bswap64` | 1.825 | 1.741 | 1.588 | 1.05× | 1.15× | 421.92 | 442.27 | 484.89 |
| `counter` | 1.040 | 1.651 | 1.149 | 0.63× | 0.91× | 21,441.35 | 13,506.36 | 19,407.31 |
| `erc20_transfer` | 8,158.001 | 6,602.337 | 7,587.563 | 1.24× | 1.08× | 1,655.89 | 2,046.06 | 1,780.39 |
| `hash_10k` | 4,387.924 | 4,011.933 | 4,532.686 | 1.09× | 0.97× | 581.56 | 636.06 | 562.99 |
| `snailtracer` | 80,223.179 | 42,621.023 | 73,501.304 | 1.88× | 1.09× | 2,556.20 | 4,811.40 | 2,789.98 |
| `subcall_1000_1wei` | 228.760 | 245.916 | 277.591 | 0.93× | 0.82× | 29,946.25 | 27,857.09 | 24,678.41 |

## Wall time and wall throughput

The guest was busy. Snailtracer's 25 wall samples for blevm had an interquartile range of 176.80 ms. The gap between wall and CPU time includes descheduling. Prefer process CPU for comparing compute cost here, and treat small differences cautiously on both clocks.

| Case | blevm µs | evm2 µs | revm µs | / evm2 | / revm | blevm Mgas/s | evm2 Mgas/s | revm Mgas/s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `fibonacci-calldata` | 44.746 | 26.778 | 50.384 | 1.67× | 0.89× | 1,409.09 | 2,354.58 | 1,251.41 |
| `factorial` | 51.771 | 27.153 | 57.301 | 1.91× | 0.90× | 1,275.83 | 2,432.55 | 1,152.70 |
| `bswap64` | 1.810 | 1.693 | 1.573 | 1.07× | 1.15× | 425.41 | 454.81 | 489.51 |
| `counter` | 1.039 | 1.602 | 1.103 | 0.65× | 0.94× | 21,461.98 | 13,919.48 | 20,216.68 |
| `erc20_transfer` | 12,544.082 | 10,426.062 | 11,152.998 | 1.20× | 1.12× | 1,076.91 | 1,295.67 | 1,211.22 |
| `hash_10k` | 8,125.177 | 7,996.524 | 4,751.808 | 1.02× | 1.71× | 314.07 | 319.12 | 537.03 |
| `snailtracer` | 202,744.315 | 117,910.229 | 91,121.457 | 1.72× | 2.22× | 1,011.46 | 1,739.18 | 2,250.48 |
| `subcall_1000_1wei` | 231.990 | 244.493 | 271.804 | 0.95× | 0.85× | 29,529.31 | 28,019.23 | 25,203.84 |

## Workload, spread and allocations

Warmups are per engine per round. Samples are per engine across all rounds. The remaining measurements describe blevm. Wall IQR uses sorted sample indices `floor(3n/4)` and `floor(n/4)`. CPU range shows the lowest and highest round means. The harness saves the last round's integer mean deltas of `std.perf.heap_allocs()` and `std.perf.buffer_copies()` per execution. Copies count runtime buffer events.

| Case | Exec gas | Warmups | Samples | Wall IQR µs | CPU range µs | Allocs | Copies | Parity |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `fibonacci-calldata` | 63,051 | 20 | 1,000 | 1.154 | 44.752–72.205 | 11 | 1 | 5/5 |
| `factorial` | 66,051 | 20 | 1,000 | 1.986 | 51.292–74.027 | 11 | 1 | 5/5 |
| `bswap64` | 770 | 50 | 5,000 | 0.029 | 1.795–2.107 | 14 | 1 | 5/5 |
| `counter` | 22,299 | 50 | 5,000 | 0.099 | 1.036–1.390 | 20 | 1 | 5/5 |
| `erc20_transfer` | 13,508,786 | 20 | 1,000 | 23,961.859 | 7,884.614–8,407.119 | 63 | 1 | 5/5 |
| `hash_10k` | 2,551,843 | 2 | 50 | 23,881.518 | 4,286.094–4,637.033 | 25 | 1 | 5/5 |
| `snailtracer` | 205,066,838 | 1 | 25 | 176,798.591 | 78,550.898–82,646.975 | 82 | 1 | 5/5 |
| `subcall_1000_1wei` | 6,850,505 | 5 | 250 | 25.282 | 228.255–297.965 | 26 | 2 | 5/5 |

## Where the time goes

**Hardware instruction and cycle counters were unavailable.** Linux `perf` was absent and `perf_event_open` returned `ENOENT` for both events. There are no measured IPC, branch misses, cache misses or stall counts. Available measurements include wall and process CPU time, execution gas, Blood heap allocations and buffer copies, allocation sites and requested bytes, and SIGPROF function samples. Blood's SIGPROF backend provides self-time without call stacks or line samples.

| Case | Mapped samples | Largest costs in the symbol build |
|---|---:|---|
| Fibonacci | 142 | 97.2% in `interpret` |
| Factorial | 170 | 97.1% in `interpret`, 1.8% in full-width `wrapping_mul` |
| Snailtracer | 202 | 74.8% in `interpret`, 5.0% in `signed_div`, 4.5% in 128-by-64 division |
| Subcalls | 198 | 21.2% in `interpret`, 16.7% in call preparation, 14.6% in transfer, 7.6% in resume |
| bswap64 | 145 | 45.5% in `interpret`, 13.1% in `jump_map` |
| Counter | 130 | 15.4% in `jump_map`, 14.6% in `interpret`, 13.1% in the Linux vDSO |
| ERC-20 | 179 | 52.0% in `std.crypto.keccak_f1600`, 26.8% in `interpret` |
| Hash loop | 186 | 61.8% in `std.crypto.keccak_f1600`, 34.4% in `interpret` |

The samples cover the whole runner, including clock reads and result handling. Small percentages are noisy. The interpreter includes inlined arithmetic, stack and memory work. Its sample share cannot isolate the cost of dispatch. The allocation profile for ten subcall executions attributed 4.4 MiB of cumulative requests to the balance undo vector, including its growth. Across five ERC-20 executions, the log topic, descriptor and byte buffers accounted for 5.0, 3.7 and 2.5 MiB respectively.

### Blood 0.0.23 code generation

These examples use the stripped executable's disassembly, cross-checked against source lines in a separate thin-LTO symbol build. Instruction addresses depend on the build.

* The silent interpreter reserves `0x640` bytes of native stack at `0x2a711`. DUP loads a 32-byte word, spills it with `vmovups %ymm0, 0x100(%rsp)` at `0x2a9c5`, tests the stack limit and vector capacity, then reloads it at `0x2a9f4`. SWAP borrows a mutable slice and still spills one word. The compiler specializes the tracer layers. The silent loop has no indirect tracer call.
* The jump scan uses vector comparisons, `vpmovmskb` and `tzcntq` to find PUSH and JUMPDEST bytes. A taken jump still checks the bitset index against the vector length. At `0x2acdb`, `jae` branches to the bounds failure path if the index is too large. MLOAD checks the end of its 32-byte slice at `0x2b95e` even after expansion. These branches identify retained checks. The profiles give no evidence of traps firing.
* Integer lowering already uses `adcq` for ADD, `sbbq` for SUB and `mulxq` for widening multiplication. The full-width wrapping product has six `mulxq` and four `imulq` instructions. LLVM MCA 19 models that 63-instruction function at 102 micro-ops and 25.5 cycles of reciprocal throughput on x86-64-v3. This is a straight-line model. A whole-interpreter estimate would include mutually exclusive opcode paths and cannot be interpreted as cycles per opcode.
* Returning to a parent involves two 384-byte `memcpy` calls at `0x1da97` and `0x1daab` around the frame replacement. The runtime buffer-copy counter does not count these struct moves.

These observations describe limits of this source and toolchain combination. SIGPROF cannot assign a fraction of the remaining gap to an individual spill, bounds branch or copy.

## Measurement

The first seven [fixtures](bench/cases.json) come from alloy-rs/evm2 and the value-bearing subcall loop comes from bluealloy/revm. All three runners use Cancun gas rules, the same initial accounts, calldata, block inputs and gas budgets. Each round rotates which engine starts. Each case runs its own warmups. Profiling runs are separate.

* [blevm](src/bench_cli.blood) times `provide { InMemory(db) } { execute(...) }`. Input cloning and counter reads are outside both clocks. Code acquisition, jump analysis, the journal and construction of the receipt and unapplied delta are inside.
* The [Rust runner](bench/rust-runner/src/main.rs) prepares bytecode and requests jump tables ahead of time. Both clocks exclude database cloning and EVM setup and teardown. evm2 times `transact(&tx).unwrap().commit()`. revm times `transact_one(tx.clone()).unwrap()`, including the transaction clone. These APIs do different amounts of work. Both Rust engines enable `std`, `map-foldhash` and `asm-keccak`. Blood uses the standard library's legacy Keccak.
* Each iteration reads the Linux process CPU clock (`CLOCK_PROCESS_CPUTIME_ID`) immediately outside the two wall reads. Each runner calibrates each case in each round with 1,001 empty intervals in the same order, including both wall reads. Only the portions of the CPU clock calls between timestamps contribute to that delta. Across all 120 batches the median calibration was **271 ns**, with a range of 266–348 ns.
* The runners sum raw per-call CPU deltas and subtract the median empty interval times the iteration count once per batch, flooring at zero. [run.py](bench/run.py) requires positive integer values, checks that subtraction and checks that the per-call mean equals integer division of the corrected total by the sample count. The JSON keeps raw totals, per-call overheads, corrected totals and means for every round. Residual clock variation matters most on microsecond cases.
* Wall time is the integer median of all individual wall samples. CPU is the median of five corrected round means, including any expensive calls in each round. CPU measures scheduled user and kernel time and largely excludes time waiting to run. It can vary with host contention. Each throughput column divides execution gas by the corresponding time in µs. Gas excludes transaction intrinsic gas and precedes refunds.
* The harness checks case coverage, engine labels and sample counts, then compares exit status, execution gas and all returned bytes across engines and rounds. Each runner reports the last result in its batch. These checks cover eight transactions and do not compare every iteration, state delta or log.

## Environment

Run started 2026-12-26 13:36:02 UTC on Debian 13, Linux 6.12.115+ x86-64, glibc 2.41, KVM. The guest had eight Intel Xeon vCPUs (family 6, model 207, stepping 2). The 1/5/15-minute load averages were 38.28 / 38.42 / 39.29. There was no CPU pinning or load isolation.

| Component | Build |
|---|---|
| blevm | `feat/raw-compute-opt` at `deee5d8eb391` with working tree changes, Blood 0.0.23 `304e45c1`, store `ce5d0f30`, default x86-64-v3, Clang and LLD 19.1.7 |
| alloy-rs/evm2 | [268fe876f6b9](https://github.com/alloy-rs/evm2/tree/268fe876f6b960b893363b920fdf665bd4a11ac4) |
| bluealloy/revm | [61eb0f231227](https://github.com/bluealloy/revm/tree/61eb0f231227db0a89f9cd2cd976cc372b6e94d1) |
| Rust runner | rustc 1.101.0 `4fe83d837`, Cargo 1.101.0, release opt-level 3, thin LTO, one codegen unit |
| Driver | Python 3.13.5 |

| Artifact | SHA-256 |
|---|---|
| Manifest | `2e33a6ac8d62115e24dead1209bd7e96a1af0b112466eaa796b47e219e97859c` |
| blevm | `316e630b3c8ea3290b61ff9d8a0a02cd8d3ffdc118a1b7902f1baab755fd3248` |
| Rust runner | `c341f1285074ca3c3399fc6a0e050065260359a9fd772dc00dad6a8a6eb6ffdc` |
| Results | `841090fafcf29dd73a2ae4e156b2983050f13d68cacd8a6217feb2d9d82bf54f` |

## Reproduction

Run from the repository root with the versions above. The [Cargo manifest](bench/rust-runner/Cargo.toml) expects the pinned repositories at `/tmp/ref-alloy-evm2` and `/tmp/ref-revm`. [run.py](bench/run.py) reads the compiler versions from `/home/box/.blood/bin/blood` and `~/.cargo/bin/rustc`.

```sh
export PATH=/home/box/.blood/bin:/home/box/.cargo/bin:$PATH
export BLOOD_CACHE_DIR=/tmp/blood-cache
cargo build --release --locked --manifest-path bench/rust-runner/Cargo.toml
blood build --release --opt 3 --lto thin -o /tmp/blevm-pr3
blood build --release --opt 3 --lto thin -o /tmp/blevm-pr3-rebuild
sha256sum /tmp/blevm-pr3 /tmp/blevm-pr3-rebuild bench/rust-runner/target/release/blevm-rust-bench
python3 bench/run.py --rounds 5 --blevm-bin /tmp/blevm-pr3 --out bench/results/current.json

blood check
blood lint
blood test
blood test src/properties_tests.blood --seeds 128
scripts/check-linearity.sh
blood run
```

For sampling, build the [Blood profiler helpers](https://github.com/anomalyco/blood/tree/bf06b569ead3ad09daa354f34d08e836e1f1a02f/tools/prof) from a checkout at `/tmp/ref-blood`. The symbol build retains the release optimization flags. Timing output varies, so profiler runs disable checksum comparison. The parity harness runs separately on the stripped executable.

```sh
export PROF_DIR=/tmp/bl-prof
sh /tmp/ref-blood/tools/prof/build.sh "$PROF_DIR"
blood build --release --opt 3 --lto thin --symbols -o /tmp/blevm-profile
for fn in interpret arithmetic wrapping_mul jump_map signed_div
do
    blood profile blevm.main --release --asm --mca --fn "$fn" --limit 2
done
llvm-objdump-19 -d --no-show-raw-insn /tmp/blevm-pr3 > /tmp/blevm-release.asm
llvm-objdump-19 -dSl --no-show-raw-insn /tmp/blevm-profile > /tmp/blevm.asm
for pair in 'fibonacci-calldata 12000' 'factorial 10000' 'snailtracer 10' \
            'subcall_1000_1wei 3000' 'erc20_transfer 90' 'hash_10k 160' \
            'bswap64 250000' 'counter 350000'
do
    set -- $pair
    blood profile --bin /tmp/blevm-profile --lines --runs 1 --no-checksum -- \
        --bench "$PWD/bench/cases.json" "$1" "$2"
done
blood profile --bin /tmp/blevm-profile --alloc --runs 1 --no-checksum -- \
    --bench "$PWD/bench/cases.json" subcall_1000_1wei 10
blood profile --bin /tmp/blevm-profile --alloc --runs 1 --no-checksum -- \
    --bench "$PWD/bench/cases.json" erc20_transfer 5
```
