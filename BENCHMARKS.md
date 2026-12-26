# Cancun interpreter benchmarks

**8/8 transactions matched in each of five interleaved rounds** against alloy-rs/evm2 and bluealloy/revm. All exited with `Success`. See the [results and per-round CPU measurements](bench/results/current.json).

On process CPU, blevm delivered higher compute throughput than both alloy-rs/evm2 and bluealloy/revm on six of eight transactions. On `hash_10k` its compute throughput was 0.98× that of evm2 and 1.11× that of revm, and the gap to evm2 is smaller than the variation between rounds. `snailtracer` was the most expensive transaction for all three engines. Its compute throughput in blevm was 0.54× that of evm2 and 0.94× that of revm.

## Process CPU and compute throughput

Both throughput columns divide **blevm Mgas/s by the named engine's Mgas/s**. Values above 1.00× mean blevm is faster. Higher Mgas/s means more execution gas processed per second on that case. Gas prices vary by opcode, so compare engines within a row.

| Case | blevm µs | evm2 µs | revm µs | vs evm2 | vs revm | blevm Mgas/s | evm2 Mgas/s | revm Mgas/s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `fibonacci-calldata` | 16.121 | 27.305 | 52.673 | 1.69× | 3.27× | 3,911.11 | 2,309.14 | 1,197.03 |
| `factorial` | 19.130 | 27.331 | 59.810 | 1.43× | 3.13× | 3,452.74 | 2,416.71 | 1,104.35 |
| `bswap64` | 1.459 | 1.707 | 1.595 | 1.17× | 1.09× | 527.76 | 451.08 | 482.76 |
| `counter` | 0.847 | 1.641 | 1.110 | 1.94× | 1.31× | 26,327.04 | 13,588.67 | 20,089.19 |
| `erc20_transfer` | 3,467.981 | 6,547.234 | 7,722.697 | 1.89× | 2.23× | 3,895.29 | 2,063.28 | 1,749.23 |
| `hash_10k` | 4,096.304 | 4,014.900 | 4,556.702 | 0.98× | 1.11× | 622.96 | 635.59 | 560.02 |
| `snailtracer` | 78,079.940 | 42,488.516 | 73,277.897 | 0.54× | 0.94× | 2,626.37 | 4,826.41 | 2,798.48 |
| `subcall_1000_1wei` | 233.200 | 245.844 | 274.821 | 1.05× | 1.18× | 29,376.09 | 27,865.25 | 24,927.15 |

## Wall time and wall throughput

The guest started with a one-minute load average of 42.35 on eight vCPUs. The 25 `snailtracer` wall samples for blevm had an interquartile range of 102.73 ms, while its five process CPU means spanned 1.58 ms. Wall time includes waits to be scheduled. Prefer process CPU for comparing compute cost on this host.

| Case | blevm µs | evm2 µs | revm µs | vs evm2 | vs revm | blevm Mgas/s | evm2 Mgas/s | revm Mgas/s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `fibonacci-calldata` | 16.036 | 26.974 | 52.286 | 1.68× | 3.26× | 3,931.84 | 2,337.47 | 1,205.89 |
| `factorial` | 18.949 | 27.127 | 59.730 | 1.43× | 3.15× | 3,485.72 | 2,434.88 | 1,105.83 |
| `bswap64` | 1.466 | 1.688 | 1.512 | 1.15× | 1.03× | 525.24 | 456.16 | 509.26 |
| `counter` | 0.823 | 1.629 | 1.083 | 1.98× | 1.32× | 27,094.78 | 13,688.77 | 20,590.03 |
| `erc20_transfer` | 3,410.890 | 7,076.131 | 9,390.895 | 2.07× | 2.75× | 3,960.49 | 1,909.06 | 1,438.50 |
| `hash_10k` | 7,203.889 | 4,961.816 | 4,621.904 | 0.69× | 0.64× | 354.23 | 514.30 | 552.12 |
| `snailtracer` | 164,478.837 | 55,444.097 | 104,146.787 | 0.34× | 0.63× | 1,246.77 | 3,698.62 | 1,969.02 |
| `subcall_1000_1wei` | 230.270 | 242.297 | 272.954 | 1.05× | 1.19× | 29,749.88 | 28,273.17 | 25,097.65 |

## Workload, spread and allocations

Warmups are per engine per round. Samples are per engine across all rounds. The remaining measurements describe blevm. Wall IQR uses sorted sample indices `floor(3n/4)` and `floor(n/4)`. CPU range shows the lowest and highest round means. The harness saves the last round's integer mean deltas of `std.perf.heap_allocs()` and `std.perf.buffer_copies()` per execution. Copies count runtime buffer events.

| Case | Exec gas | Warmups | Samples | Wall IQR µs | CPU range µs | Allocs | Copies | Parity |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `fibonacci-calldata` | 63,051 | 20 | 1,000 | 0.192 | 16.006–16.167 | 16 | 1 | 5/5 |
| `factorial` | 66,051 | 20 | 1,000 | 0.209 | 18.980–19.449 | 16 | 1 | 5/5 |
| `bswap64` | 770 | 50 | 5,000 | 0.024 | 1.453–1.483 | 13 | 1 | 5/5 |
| `counter` | 22,299 | 50 | 5,000 | 0.137 | 0.835–0.895 | 19 | 1 | 5/5 |
| `erc20_transfer` | 13,508,786 | 20 | 1,000 | 1,336.371 | 3,419.727–3,512.552 | 63 | 1 | 5/5 |
| `hash_10k` | 2,551,843 | 2 | 50 | 7,996.140 | 3,981.865–4,129.738 | 28 | 1 | 5/5 |
| `snailtracer` | 205,066,838 | 1 | 25 | 102,729.146 | 77,169.564–78,752.602 | 82 | 1 | 5/5 |
| `subcall_1000_1wei` | 6,850,505 | 5 | 250 | 10.605 | 223.213–239.986 | 26 | 2 | 5/5 |

## Where the time goes

Blood used SIGPROF for the separate symbol build. Linux `perf` was unavailable, so `--lines` returned function samples without line attribution, call stacks or hardware counters. The samples include the whole runner, including clock reads and result handling. The small sample counts make these percentages approximate.

| Case | Mapped samples | Largest costs in the symbol build |
|---|---:|---|
| Fibonacci | 58 | 91.4% in `run_loop`, 5.2% in `interpret` |
| Factorial | 46 | 100% in `run_loop` |
| bswap64 | 125 | 47.2% in `interpret`, 15.2% in the Linux vDSO |
| Counter | 97 | 35.1% in the Linux vDSO, 12.4% in `interpret` |
| ERC-20 | 87 | 60.9% in `interpret`, 13.8% in `std.seek`, 12.6% in `storage_op` |
| Hash loop | 191 | 56.5% in `keccak256`, 33.5% in `interpret` |
| Snailtracer | 211 | 78.2% in `interpret`, 5.2% in `signed_div`, 3.3% in 128-by-64 division |
| Subcalls | 155 | 18.1% in libc, 17.4% in `interpret`, 14.2% each in call preparation and map insertion |

Fibonacci and factorial spend most of their time executing [decoded stack loops](src/compute.blood). Snailtracer spends most of its time in the general interpreter, which includes inlined arithmetic, stack and memory work. The samples cannot separate dispatch from those operations. The [Keccak cache](src/memory.blood) can reuse a digest when ERC-20 transfers repeat the same pair of 32-byte inputs. The hash loop still spends over half its samples in [Keccak-256](src/keccak.blood).

### Blood 0.0.23 code generation

These addresses refer to the thin-LTO symbol build on x86-64-v3. The timing tables use the stripped executable.

* In the silent specialization of `run_loop`, a four-byte instruction selects word registers. PUSH constants and DUP/SWAP mappings are resolved during decoding. The ADD at `0x265a8` uses three `adcq` instructions for the high limbs. SUB at `0x265f1` uses three `sbbq`. LLVM still stores limbs to a temporary, but the result stores at `0x269f4` use the integer registers directly. Each scheduled move between iterations uses a single YMM load and store.
* The general interpreter reserves `0x640` bytes of native stack. DUP still spills a 32-byte word at `0x362e0`. A short forward jump can scan directly from a known instruction boundary. The bitset path retains an index check before `btq` at `0x3712f`. MLOAD retains a slice bounds check at `0x375c0` after memory expansion.
* Full-width wrapping multiplication uses six `mulxq` and four `imulq` instructions. LLVM MCA 19 models it at 102 micro-ops and 25.5 cycles of reciprocal throughput. This estimate applies to a straight-line function. A model that sums mutually exclusive interpreter paths cannot give cycles per opcode.

## Measurement

The first seven [fixtures](bench/cases.json) come from alloy-rs/evm2 and the value-bearing subcall loop comes from bluealloy/revm. All three runners use Cancun gas rules, the same initial accounts, calldata, block inputs and gas budgets. Each round rotates which engine starts. Each case runs its own warmups. Profiling runs are separate.

* [blevm](src/bench_cli.blood) times `provide { InMemory(db) } { execute(...) }`. Input cloning and counter reads are outside both clocks. Code acquisition, jump analysis, the journal and construction of the receipt and unapplied delta are inside.
* The [Rust runner](bench/rust-runner/src/main.rs) prepares bytecode and requests jump tables ahead of time. Both clocks exclude database cloning and EVM setup and teardown. evm2 times `transact(&tx).unwrap().commit()`. revm times `transact_one(tx.clone()).unwrap()`, including the transaction clone. These APIs do different amounts of work. Both Rust engines enable `std`, `map-foldhash` and `asm-keccak`. Blood uses its own legacy Keccak-256 in [src/keccak.blood](src/keccak.blood).
* Each iteration reads the Linux process CPU clock (`CLOCK_PROCESS_CPUTIME_ID`) immediately outside the two wall reads. Each runner calibrates each case in each round with 1,001 empty intervals in the same order, including both wall reads. Only the portions of the CPU clock calls between timestamps contribute to that delta. Across all 120 batches the median calibration was **260 ns**, with a range of 256–328 ns.
* The runners sum raw per-call CPU deltas and subtract the median empty interval times the iteration count once per batch, flooring at zero. [run.py](bench/run.py) requires positive integer values, checks that subtraction and checks that the per-call mean equals integer division of the corrected total by the sample count. The JSON keeps raw totals, per-call overheads, corrected totals and means for every round. Residual clock variation matters most on microsecond cases.
* Wall time is the integer median of all individual wall samples. CPU is the median of five corrected round means, including any expensive calls in each round. CPU measures scheduled user and kernel time and largely excludes time waiting to run. It can vary with host contention. Each throughput column divides execution gas by the corresponding time in µs. Gas excludes transaction intrinsic gas and precedes refunds.
* The harness checks case coverage, engine labels and sample counts, then compares exit status, execution gas and all returned bytes across engines and rounds. Each runner reports the last result in its batch. These checks cover eight transactions and do not compare every iteration, state delta or log.

## Environment

Run started 2026-12-26 16:40:47 UTC on Debian 13, Linux 6.12.115+ x86-64, glibc 2.41, KVM. The guest had eight Intel Xeon vCPUs (family 6, model 207, stepping 2). The 1/5/15-minute load averages were 42.35 / 43.37 / 44.92. There was no CPU pinning or load isolation.

| Component | Build |
|---|---|
| blevm | `perf/compute-push` at `9773b1a10198`, Blood 0.0.23 `304e45c1`, store `ce5d0f30`, default x86-64-v3, Clang and LLD 19.1.7 |
| alloy-rs/evm2 | [268fe876f6b9](https://github.com/alloy-rs/evm2/tree/268fe876f6b960b893363b920fdf665bd4a11ac4) |
| bluealloy/revm | [61eb0f231227](https://github.com/bluealloy/revm/tree/61eb0f231227db0a89f9cd2cd976cc372b6e94d1) |
| Rust runner | rustc 1.101.0 `4fe83d837`, Cargo 1.101.0, release opt-level 3, thin LTO, one codegen unit |
| Driver | Python 3.13.5 |

| Artifact | SHA-256 |
|---|---|
| Manifest | `2e33a6ac8d62115e24dead1209bd7e96a1af0b112466eaa796b47e219e97859c` |
| blevm | `7a9af6288cd3078929541b60576a14228938cc05f6c124aec69a2a2020b81435` |
| Rust runner | `c341f1285074ca3c3399fc6a0e050065260359a9fd772dc00dad6a8a6eb6ffdc` |
| Results | `bcaa83a01ac8060decfdf89f1846fd7d1f37e2b778e428c3d89d0dff49e0331e` |

## Reproduction

Run from the repository root with the versions above. The [Cargo manifest](bench/rust-runner/Cargo.toml) expects the pinned repositories at `/tmp/ref-alloy-evm2` and `/tmp/ref-revm`. [run.py](bench/run.py) reads the compiler versions from `/home/box/.blood/bin/blood` and `~/.cargo/bin/rustc`.

```sh
export PATH=/home/box/.blood/bin:/home/box/.cargo/bin:$PATH
export BLOOD_CACHE_DIR=/tmp/blood-cache
cargo build --release --locked --manifest-path bench/rust-runner/Cargo.toml
blood build --release --opt 3 --lto thin -o /tmp/blevm
blood build --release --opt 3 --lto thin -o /tmp/blevm-rebuild
sha256sum /tmp/blevm /tmp/blevm-rebuild bench/rust-runner/target/release/blevm-rust-bench
python3 bench/run.py --rounds 5 --blevm-bin /tmp/blevm --out bench/results/current.json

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
for fn in interpret run_loop decode_loop arithmetic wrapping_mul jump_map signed_div
do
    blood profile blevm.main --release --asm --mca --fn "$fn" --limit 2
done
llvm-objdump-19 -d --no-show-raw-insn /tmp/blevm > /tmp/blevm-release.asm
llvm-objdump-19 -dSl --no-show-raw-insn /tmp/blevm-profile > /tmp/blevm.asm
for pair in 'fibonacci-calldata 12000' 'factorial 10000' 'snailtracer 10' \
            'subcall_1000_1wei 2600' 'erc20_transfer 90' 'hash_10k 150' \
            'bswap64 250000' 'counter 300000'
do
    set -- $pair
    blood profile --bin /tmp/blevm-profile --lines --runs 1 --no-checksum -- \
        --bench "$PWD/bench/cases.json" "$1" "$2"
done
```
