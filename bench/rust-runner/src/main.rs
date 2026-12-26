use alloy_consensus::{TxLegacy, transaction::Recovered};
use alloy_primitives::{Address, Bytes, TxKind, U256, hex};
use serde::{Deserialize, Serialize};
use std::{env, fs, hint::black_box, time::Instant};

#[derive(Deserialize)]
struct Manifest {
    cases: Vec<BenchCase>,
}

#[derive(Deserialize)]
struct BenchCase {
    name: String,
    iters: usize,
    warmup: usize,
    env: EnvSpec,
    sender: String,
    to: String,
    value: String,
    gas_limit: String,
    data: String,
    pre: Vec<PreAccount>,
}

#[derive(Deserialize)]
struct EnvSpec {
    coinbase: String,
    timestamp: String,
    number: String,
    gas_limit: String,
    base_fee: String,
}

#[derive(Deserialize)]
struct PreAccount {
    address: String,
    balance: String,
    nonce: String,
    code: String,
    storage: Vec<(String, String)>,
}

#[derive(Serialize)]
struct BenchResult {
    engine: String,
    name: String,
    exit: String,
    execution_gas_used: u64,
    tx_gas_used: u64,
    intrinsic_gas: u64,
    return_hex: String,
    iters: usize,
    median_ns: u64,
    min_ns: u64,
    max_ns: u64,
    cpu_ns_raw: u64,
    cpu_overhead_ns: u64,
    cpu_ns_total: u64,
    cpu_ns_per_iter: u64,
    samples_ns: Vec<u64>,
}

fn process_cpu_ns() -> u64 {
    let mut ts = libc::timespec { tv_sec: 0, tv_nsec: 0 };
    // SAFETY: ts is a writable timespec for the duration of the call.
    if unsafe { libc::clock_gettime(libc::CLOCK_PROCESS_CPUTIME_ID, &mut ts) } != 0 {
        panic!("process CPU clock: {}", std::io::Error::last_os_error());
    }
    ts.tv_sec as u64 * 1_000_000_000 + ts.tv_nsec as u64
}

// Measure the empty interval, including the same two wall clock reads.
// Only the part of the CPU clock calls between their timestamps contributes.
fn cpu_overhead_ns() -> u64 {
    let mut costs = [0; 1001];
    for cost in &mut costs {
        let start = process_cpu_ns();
        let t0 = Instant::now();
        let elapsed = t0.elapsed().as_nanos() as u64;
        *cost = process_cpu_ns() - start;
        black_box(elapsed);
    }
    costs.sort_unstable();
    costs[costs.len() / 2]
}

fn parse_hex_bytes(s: &str) -> Vec<u8> {
    let trimmed = s.strip_prefix("0x").unwrap_or(s);
    if trimmed.is_empty() {
        return Vec::new();
    }
    hex::decode(trimmed).unwrap_or_else(|e| panic!("bad hex {s}: {e}"))
}

fn parse_u256(s: &str) -> U256 {
    let trimmed = s.strip_prefix("0x").unwrap_or(s);
    U256::from_str_radix(trimmed, 16).unwrap_or_else(|e| panic!("bad u256 {s}: {e}"))
}

fn parse_u64(s: &str) -> u64 {
    let trimmed = s.strip_prefix("0x").unwrap_or(s);
    u64::from_str_radix(trimmed, 16).unwrap_or_else(|e| panic!("bad u64 {s}: {e}"))
}

fn parse_addr(s: &str) -> Address {
    s.parse::<Address>().unwrap_or_else(|e| panic!("bad addr {s}: {e}"))
}

fn intrinsic_gas(data: &[u8]) -> u64 {
    let mut gas = 21_000u64;
    for &b in data {
        gas += if b == 0 { 4 } else { 16 };
    }
    gas
}

fn stats(samples: &[u64]) -> (u64, u64, u64) {
    let mut sorted = samples.to_vec();
    sorted.sort_unstable();
    let min = sorted[0];
    let max = sorted[sorted.len() - 1];
    let median = sorted[sorted.len() / 2];
    (median, min, max)
}

fn run_evm2(case: &BenchCase, iters_override: Option<usize>) -> BenchResult {
    use evm2::{
        BaseEvmTypes, Evm, Precompiles, SpecId,
        bytecode::Bytecode,
        env::BlockEnvExt,
        ethereum::{RecoveredTxEnvelope, TxEnvelope, ethereum_tx_registry},
        evm::{AccountInfo, InMemoryDB},
    };

    let spec = SpecId::CANCUN;
    let block = BlockEnvExt {
        number: parse_u256(&case.env.number),
        beneficiary: parse_addr(&case.env.coinbase),
        timestamp: parse_u256(&case.env.timestamp),
        gas_limit: parse_u256(&case.env.gas_limit),
        basefee: parse_u256(&case.env.base_fee),
        ..BlockEnvExt::default()
    };

    let mut base_db = InMemoryDB::default();
    for acc in &case.pre {
        let addr = parse_addr(&acc.address);
        let code_bytes = Bytes::from(parse_hex_bytes(&acc.code));
        let bytecode = Bytecode::from_stored(code_bytes);
        let _ = bytecode.legacy_jump_table();
        let mut info = AccountInfo::default().with_code(bytecode);
        info.balance = parse_u256(&acc.balance);
        info.nonce = parse_u64(&acc.nonce);
        base_db.insert_account_info(&addr, info);
        for (k, v) in &acc.storage {
            base_db.insert_account_storage(&addr, &parse_u256(k), &parse_u256(v));
        }
    }

    let input_bytes = parse_hex_bytes(&case.data);
    let intr = intrinsic_gas(&input_bytes);
    let tx_legacy = TxLegacy {
        chain_id: None,
        nonce: 0,
        gas_price: 0,
        gas_limit: parse_u64(&case.gas_limit),
        to: TxKind::Call(parse_addr(&case.to)),
        value: parse_u256(&case.value),
        input: Bytes::from(input_bytes),
    };
    let tx: RecoveredTxEnvelope = Recovered::new_unchecked(
        TxEnvelope::Legacy(tx_legacy),
        parse_addr(&case.sender),
    );

    let iters = iters_override.unwrap_or(case.iters);
    let warmup = if iters_override.is_some() { 0 } else { case.warmup };

    for _ in 0..warmup {
        let mut evm: Evm<'static, BaseEvmTypes> =
            Evm::new(spec, block, ethereum_tx_registry(spec), base_db.clone(), Precompiles::base(spec));
        let res = evm.transact(&tx).unwrap().commit();
        let _ = black_box(res);
    }

    let mut samples = Vec::with_capacity(iters);
    let mut last_res = None;
    let cpu_overhead_ns = cpu_overhead_ns();
    let mut cpu_ns_raw = 0;
    for _ in 0..iters {
        let mut evm: Evm<'static, BaseEvmTypes> =
            Evm::new(spec, block, ethereum_tx_registry(spec), base_db.clone(), Precompiles::base(spec));
        let cpu_start = process_cpu_ns();
        let t0 = Instant::now();
        let res = evm.transact(&tx).unwrap().commit();
        let elapsed = t0.elapsed().as_nanos() as u64;
        cpu_ns_raw += process_cpu_ns() - cpu_start;
        samples.push(elapsed);
        last_res = Some(black_box(res));
    }
    let cpu_ns_total = cpu_ns_raw.saturating_sub(cpu_overhead_ns * iters as u64);

    let res = last_res.unwrap();
    let (median_ns, min_ns, max_ns) = stats(&samples);
    let exit = if res.is_success() { "Success" } else { "Failed" }.to_string();
    let exec_gas = res.total_gas_spent.saturating_sub(res.intrinsic_gas_required);
    BenchResult {
        engine: "evm2".to_string(),
        name: case.name.clone(),
        exit,
        execution_gas_used: exec_gas,
        tx_gas_used: res.total_gas_spent,
        intrinsic_gas: intr,
        return_hex: format!("0x{}", hex::encode(&res.output)),
        iters,
        median_ns,
        min_ns,
        max_ns,
        cpu_ns_raw,
        cpu_overhead_ns,
        cpu_ns_total,
        cpu_ns_per_iter: cpu_ns_total / iters as u64,
        samples_ns: samples,
    }
}

fn run_revm(case: &BenchCase, iters_override: Option<usize>) -> BenchResult {
    use revm::{
        Context, ExecuteEvm, MainBuilder, MainContext,
        context::{BlockEnv, CfgEnv, TxEnv, result::ExecutionResult},
        database::{EmptyDB, InMemoryDB},
        primitives::{hardfork::SpecId as RevmSpecId},
        state::{AccountInfo, Bytecode},
    };

    let mut cfg = CfgEnv::new();
    cfg.set_spec_and_mainnet_gas_params(RevmSpecId::CANCUN);
    cfg.disable_nonce_check = true;
    cfg.tx_gas_limit_cap = Some(u64::MAX);
    cfg = cfg.disable_tx_chain_id_check();

    let mut block = BlockEnv::default();
    block.number = revm::primitives::U256::from(parse_u64(&case.env.number));
    block.beneficiary = revm::primitives::Address::from_slice(parse_addr(&case.env.coinbase).as_slice());
    block.timestamp = revm::primitives::U256::from(parse_u64(&case.env.timestamp));
    block.gas_limit = parse_u64(&case.env.gas_limit);
    block.basefee = parse_u64(&case.env.base_fee);

    let mut base_db = InMemoryDB::new(EmptyDB::new());
    for acc in &case.pre {
        let addr = revm::primitives::Address::from_slice(parse_addr(&acc.address).as_slice());
        let code_raw = parse_hex_bytes(&acc.code);
        let bc = Bytecode::new_legacy(revm::primitives::Bytes::from(code_raw));
        let _ = bc.legacy_jump_table();
        let mut info = AccountInfo {
            balance: revm::primitives::U256::from_be_bytes(parse_u256(&acc.balance).to_be_bytes::<32>()),
            nonce: parse_u64(&acc.nonce),
            code: Some(bc),
            ..Default::default()
        };
        base_db.insert_contract(&mut info);
        base_db.insert_account_info(addr, info);
        for (k, v) in &acc.storage {
            let rk = revm::primitives::U256::from_be_bytes(parse_u256(k).to_be_bytes::<32>());
            let rv = revm::primitives::U256::from_be_bytes(parse_u256(v).to_be_bytes::<32>());
            base_db.insert_account_storage(addr, rk, rv).unwrap();
        }
    }

    let input_bytes = parse_hex_bytes(&case.data);
    let intr = intrinsic_gas(&input_bytes);
    let tx = TxEnv::builder()
        .caller(revm::primitives::Address::from_slice(parse_addr(&case.sender).as_slice()))
        .kind(revm::primitives::TxKind::Call(
            revm::primitives::Address::from_slice(parse_addr(&case.to).as_slice()),
        ))
        .value(revm::primitives::U256::from_be_bytes(parse_u256(&case.value).to_be_bytes::<32>()))
        .data(revm::primitives::Bytes::from(input_bytes))
        .gas_limit(parse_u64(&case.gas_limit))
        .gas_price(0)
        .build()
        .unwrap();

    let iters = iters_override.unwrap_or(case.iters);
    let warmup = if iters_override.is_some() { 0 } else { case.warmup };

    for _ in 0..warmup {
        let mut evm = Context::mainnet()
            .with_cfg(cfg.clone())
            .with_block(block.clone())
            .with_db(base_db.clone())
            .build_mainnet();
        let res = evm.transact_one(tx.clone()).unwrap();
        black_box(res);
    }

    let mut samples = Vec::with_capacity(iters);
    let mut last_res = None;
    let cpu_overhead_ns = cpu_overhead_ns();
    let mut cpu_ns_raw = 0;
    for _ in 0..iters {
        let mut evm = Context::mainnet()
            .with_cfg(cfg.clone())
            .with_block(block.clone())
            .with_db(base_db.clone())
            .build_mainnet();
        let cpu_start = process_cpu_ns();
        let t0 = Instant::now();
        let res = evm.transact_one(tx.clone()).unwrap();
        let elapsed = t0.elapsed().as_nanos() as u64;
        cpu_ns_raw += process_cpu_ns() - cpu_start;
        samples.push(elapsed);
        last_res = Some(black_box(res));
    }
    let cpu_ns_total = cpu_ns_raw.saturating_sub(cpu_overhead_ns * iters as u64);

    let (median_ns, min_ns, max_ns) = stats(&samples);
    let (exit, exec_gas, tx_gas, ret_hex) = match last_res.unwrap() {
        ExecutionResult::Success { gas, output, .. } => {
            let total_before_refund = gas.total_gas_spent();
            (
                "Success".to_string(),
                total_before_refund.saturating_sub(intr),
                total_before_refund,
                format!("0x{}", hex::encode(output.data())),
            )
        }
        ExecutionResult::Revert { gas, output, .. } => {
            let total = gas.total_gas_spent();
            (
                "Revert".to_string(),
                total.saturating_sub(intr),
                total,
                format!("0x{}", hex::encode(&output)),
            )
        }
        ExecutionResult::Halt { gas, .. } => {
            let total = gas.total_gas_spent();
            (
                "Halt".to_string(),
                total.saturating_sub(intr),
                total,
                "0x".to_string(),
            )
        }
    };

    BenchResult {
        engine: "revm".to_string(),
        name: case.name.clone(),
        exit,
        execution_gas_used: exec_gas,
        tx_gas_used: tx_gas,
        intrinsic_gas: intr,
        return_hex: ret_hex,
        iters,
        median_ns,
        min_ns,
        max_ns,
        cpu_ns_raw,
        cpu_overhead_ns,
        cpu_ns_total,
        cpu_ns_per_iter: cpu_ns_total / iters as u64,
        samples_ns: samples,
    }
}

fn main() {
    let args: Vec<String> = env::args().collect();
    let engine = args.get(1).expect("usage: blevm-rust-bench <evm2|revm> <cases.json> [case_filter] [iters_override]");
    let manifest_path = args.get(2).expect("missing cases.json");
    let filter = args.get(3).map(|s| s.as_str()).filter(|s| *s != "all");
    let iters_override = args.get(4).and_then(|s| s.parse::<usize>().ok());

    let raw = fs::read_to_string(manifest_path).expect("read cases.json");
    let manifest: Manifest = serde_json::from_str(&raw).expect("parse cases.json");

    let mut out = Vec::new();
    for case in &manifest.cases {
        if let Some(f) = filter {
            if case.name != f {
                continue;
            }
        }
        let r = match engine.as_str() {
            "evm2" => run_evm2(case, iters_override),
            "revm" => run_revm(case, iters_override),
            other => panic!("unknown engine {other}"),
        };
        out.push(r);
    }

    println!("{}", serde_json::to_string_pretty(&out).unwrap());
}
