# Cancun interpreter benchmarks

**8/8 transactions matched in each of five interleaved rounds** against alloy-rs/evm2 and bluealloy/revm. All exited with `Success`. See the [results and per-round CPU measurements](bench/results/current.json).

blevm used less process CPU than both Rust runners on counter, erc20_transfer against revm, hash_10k against revm and the value-bearing subcall loop. On hash_10k it used 1% more process CPU than evm2 and 12% less than revm. On Fibonacci and factorial it used about 12% and 11% less than revm and 65% and 88% more than evm2, respectively. Snailtracer had the largest absolute gap, at 79.49 ms of CPU for blevm, 42.08 ms for evm2 and 71.63 ms for revm. Keccak-256 is the private Blood implementation in [src/keccak.blood](src/keccak.blood).

## Process CPU and compute throughput

Both ratio columns divide **blevm time by the named engine's time**. Values below 1 favor blevm. Higher Mgas/s means more execution gas processed per second on that case. Gas prices vary by opcode, so compare engines within a row.

| Case | blevm µs | evm2 µs | revm µs | / evm2 | / revm | blevm Mgas/s | evm2 Mgas/s | revm Mgas/s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `fibonacci-calldata` | 44.623 | 27.125 | 50.746 | 1.65× | 0.88× | 1,412.97 | 2,324.46 | 1,242.48 |
| `factorial` | 51.253 | 27.324 | 57.438 | 1.88× | 0.89× | 1,288.72 | 2,417.33 | 1,149.95 |
| `bswap64` | 1.774 | 1.703 | 1.557 | 1.04× | 1.14× | 434.05 | 452.14 | 494.54 |
| `counter` | 1.040 | 1.619 | 1.144 | 0.64× | 0.91× | 21,441.35 | 13,773.32 | 19,492.13 |
| `erc20_transfer` | 7,259.509 | 6,565.528 | 7,702.050 | 1.11× | 0.94× | 1,860.84 | 2,057.53 | 1,753.92 |
| `hash_10k` | 4,024.707 | 3,979.917 | 4,565.652 | 1.01× | 0.88× | 634.04 | 641.18 | 558.92 |
| `snailtracer` | 79,488.971 | 42,077.179 | 71,625.161 | 1.89× | 1.11× | 2,579.81 | 4,873.59 | 2,863.06 |
| `subcall_1000_1wei` | 242.578 | 245.015 | 270.437 | 0.99× | 0.90× | 28,240.42 | 27,959.53 | 25,331.24 |

## Wall time and wall throughput

The guest was busy. Snailtracer's 25 wall samples for blevm had an interquartile range of 118.70 ms. The evm2 wall median for hash_10k, 7.97 ms, is far above its 3.91 ms minimum, so wall ratios on that row are not meaningful. The gap between wall and CPU time includes descheduling. Prefer process CPU for comparing compute cost here, and treat small differences cautiously on both clocks.

| Case | blevm µs | evm2 µs | revm µs | / evm2 | / revm | blevm Mgas/s | evm2 Mgas/s | revm Mgas/s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `fibonacci-calldata` | 44.146 | 26.829 | 50.118 | 1.65× | 0.88× | 1,428.24 | 2,350.11 | 1,258.05 |
| `factorial` | 50.456 | 27.128 | 57.227 | 1.86× | 0.88× | 1,309.08 | 2,434.79 | 1,154.19 |
| `bswap64` | 1.793 | 1.667 | 1.517 | 1.08× | 1.18× | 429.45 | 461.91 | 507.58 |
| `counter` | 1.019 | 1.591 | 1.091 | 0.64× | 0.93× | 21,883.22 | 14,015.71 | 20,439.05 |
| `erc20_transfer` | 11,091.600 | 10,803.800 | 11,954.705 | 1.03× | 0.93× | 1,217.93 | 1,250.37 | 1,130.00 |
| `hash_10k` | 4,221.376 | 7,972.362 | 4,618.470 | 0.53× | 0.91× | 604.51 | 320.09 | 552.53 |
| `snailtracer` | 140,776.295 | 52,547.165 | 107,400.212 | 2.68× | 1.31× | 1,456.69 | 3,902.53 | 1,909.37 |
| `subcall_1000_1wei` | 240.428 | 242.530 | 269.258 | 0.99× | 0.89× | 28,492.96 | 28,246.01 | 25,442.16 |

## Workload, spread and allocations

Warmups are per engine per round. Samples are per engine across all rounds. The remaining measurements describe blevm. Wall IQR uses sorted sample indices `floor(3n/4)` and `floor(n/4)`. CPU range shows the lowest and highest round means. The harness saves the last round's integer mean deltas of `std.perf.heap_allocs()` and `std.perf.buffer_copies()` per execution. Copies count runtime buffer events.

| Case | Exec gas | Warmups | Samples | Wall IQR µs | CPU range µs | Allocs | Copies | Parity |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `fibonacci-calldata` | 63,051 | 20 | 1,000 | 1.285 | 43.734–48.475 | 11 | 1 | 5/5 |
| `factorial` | 66,051 | 20 | 1,000 | 1.522 | 49.963–55.566 | 11 | 1 | 5/5 |
| `bswap64` | 770 | 50 | 5,000 | 0.024 | 1.768–1.791 | 14 | 1 | 5/5 |
| `counter` | 22,299 | 50 | 5,000 | 0.133 | 1.034–1.084 | 20 | 1 | 5/5 |
| `erc20_transfer` | 13,508,786 | 20 | 1,000 | 16,865.373 | 7,197.994–7,615.554 | 63 | 1 | 5/5 |
| `hash_10k` | 2,551,843 | 2 | 50 | 4,115.996 | 4,016.308–4,310.503 | 25 | 1 | 5/5 |
| `snailtracer` | 205,066,838 | 1 | 25 | 118,702.571 | 79,284.215–81,704.623 | 82 | 1 | 5/5 |
| `subcall_1000_1wei` | 6,850,505 | 5 | 250 | 52.244 | 222.354–276.926 | 26 | 2 | 5/5 |

## Where the time goes

**Hardware instruction and cycle counters were unavailable.** Linux `perf` was absent and `perf_event_open` returned `ENOENT` for both events. There are no measured IPC, branch misses, cache misses or stall counts. Available measurements include wall and process CPU time, execution gas, Blood heap allocations and buffer copies, allocation sites and requested bytes, and SIGPROF function samples. Blood's SIGPROF backend provides self-time without call stacks or line samples.

| Case | Mapped samples | Largest costs in the symbol build |
|---|---:|---|
| Fibonacci | 150 | 97.3% in `interpret` |
| Factorial | 133 | 97.7% in `interpret`, 1.5% in full-width `wrapping_mul` |
| Snailtracer | 227 | 77.5% in `interpret`, 7.0% in `signed_div`, 4.0% in 128-by-64 division |
| Subcalls | 171 | 26.3% in `interpret`, 12.3% in libc, 12.3% in transfer, 8.8% in `environment`, 8.8% in call preparation |
| bswap64 | 140 | 34.3% in `interpret`, 21.4% in `jump_map` |
| Counter | 122 | 22.1% in the Linux vDSO, 13.9% in `jump_map`, 9.0% in `interpret` |
| ERC-20 | 164 | 38.4% in `keccak256`, 35.4% in `interpret`, 3.0% in the KECCAK256 opcode handler |
| Hash loop | 170 | 58.2% in `keccak256`, 34.1% in `interpret`, 4.7% in the KECCAK256 opcode handler |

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
* The [Rust runner](bench/rust-runner/src/main.rs) prepares bytecode and requests jump tables ahead of time. Both clocks exclude database cloning and EVM setup and teardown. evm2 times `transact(&tx).unwrap().commit()`. revm times `transact_one(tx.clone()).unwrap()`, including the transaction clone. These APIs do different amounts of work. Both Rust engines enable `std`, `map-foldhash` and `asm-keccak`. Blood uses its own legacy Keccak-256 in [src/keccak.blood](src/keccak.blood).
* Each iteration reads the Linux process CPU clock (`CLOCK_PROCESS_CPUTIME_ID`) immediately outside the two wall reads. Each runner calibrates each case in each round with 1,001 empty intervals in the same order, including both wall reads. Only the portions of the CPU clock calls between timestamps contribute to that delta. Across all 120 batches the median calibration was **261 ns**, with a range of 257–350 ns.
* The runners sum raw per-call CPU deltas and subtract the median empty interval times the iteration count once per batch, flooring at zero. [run.py](bench/run.py) requires positive integer values, checks that subtraction and checks that the per-call mean equals integer division of the corrected total by the sample count. The JSON keeps raw totals, per-call overheads, corrected totals and means for every round. Residual clock variation matters most on microsecond cases.
* Wall time is the integer median of all individual wall samples. CPU is the median of five corrected round means, including any expensive calls in each round. CPU measures scheduled user and kernel time and largely excludes time waiting to run. It can vary with host contention. Each throughput column divides execution gas by the corresponding time in µs. Gas excludes transaction intrinsic gas and precedes refunds.
* The harness checks case coverage, engine labels and sample counts, then compares exit status, execution gas and all returned bytes across engines and rounds. Each runner reports the last result in its batch. These checks cover eight transactions and do not compare every iteration, state delta or log.

## Environment

Run started 2026-12-26 14:16:10 UTC on Debian 13, Linux 6.12.115+ x86-64, glibc 2.41, KVM. The guest had eight Intel Xeon vCPUs (family 6, model 207, stepping 2). The 1/5/15-minute load averages were 53.05 / 51.01 / 48.32. There was no CPU pinning or load isolation.

| Component | Build |
|---|---|
| blevm | `feat/custom-keccak` at `7907406e385f`, Blood 0.0.23 `304e45c1`, store `ce5d0f30`, default x86-64-v3, Clang and LLD 19.1.7 |
| alloy-rs/evm2 | [268fe876f6b9](https://github.com/alloy-rs/evm2/tree/268fe876f6b960b893363b920fdf665bd4a11ac4) |
| bluealloy/revm | [61eb0f231227](https://github.com/bluealloy/revm/tree/61eb0f231227db0a89f9cd2cd976cc372b6e94d1) |
| Rust runner | rustc 1.101.0 `4fe83d837`, Cargo 1.101.0, release opt-level 3, thin LTO, one codegen unit |
| Driver | Python 3.13.5 |

| Artifact | SHA-256 |
|---|---|
| Manifest | `2e33a6ac8d62115e24dead1209bd7e96a1af0b112466eaa796b47e219e97859c` |
| blevm | `2be286a7f2d01ef8a0a060083c26ee6a565ad2c90aaaa9c62f6f7de2749b8628` |
| Rust runner | `c341f1285074ca3c3399fc6a0e050065260359a9fd772dc00dad6a8a6eb6ffdc` |
| Results | `fb1deff0cf25d7073d3caf1ad965c99c3145bd6d7c69852252aa1de8426ca96e` |

## Reproduction

Run from the repository root with the versions above. The [Cargo manifest](bench/rust-runner/Cargo.toml) expects the pinned repositories at `/tmp/ref-alloy-evm2` and `/tmp/ref-revm`. [run.py](bench/run.py) reads the compiler versions from `/home/box/.blood/bin/blood` and `~/.cargo/bin/rustc`.

```sh
export PATH=/home/box/.blood/bin:/home/box/.cargo/bin:$PATH
export BLOOD_CACHE_DIR=/tmp/blood-cache
cargo build --release --locked --manifest-path bench/rust-runner/Cargo.toml
blood build --release --opt 3 --lto thin -o /tmp/blevm-pr4
blood build --release --opt 3 --lto thin -o /tmp/blevm-pr4-rebuild
sha256sum /tmp/blevm-pr4 /tmp/blevm-pr4-rebuild bench/rust-runner/target/release/blevm-rust-bench
python3 bench/run.py --rounds 5 --blevm-bin /tmp/blevm-pr4 --out bench/results/current.json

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
llvm-objdump-19 -d --no-show-raw-insn /tmp/blevm-pr4 > /tmp/blevm-release.asm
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
