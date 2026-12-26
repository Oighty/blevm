# Blood 0.0.23 field notes

Observed on Linux with `blood 0.0.23 (#304e45c1, store vintage #ce5d0f30)`, Clang 19 and LLD. These are observations from building this project. The vendored package revision and the compiler build have different identifiers.

## A small guard the checker refused

This reduced version of the stack model reproduced `[check] unsupported construct: guard` at `n.to_i64()` in a separate package.

```blood
namespace probe

priv enum Fault { Underflow }

priv fn take(n: u64) -> u64 fails { Fault } {
    if n == 0 { fail .Underflow }
    n - 1
}

priv fn guard(h: u64) -> bool {
    match try take(h) {
        .Ok(n) if h >= 1 && n.to_i64() == h.to_i64() - 1 && n <= 1024 => true,
        _ => false,
    }
}
```

Binding `let result = try take(h)` and matching `result` reproduced it too. [The height model](src/limits.blood) uses `if result is .Ok(n)` and an ordinary condition inside the branch. Simple scalar guards work in [opcode dispatch](src/interpreter.blood). I did not isolate the exact compiler pass responsible.

## Failure shrinking really ran

In a disposable package named `probe`, I wrote a deliberately false property.

```blood
namespace probe

test "bad stack limit" (seed: u64, mut random: std.Tape) {
    let height = random.uint_span(0, 1024)
    random.show("height", height)
    assert height < 257
}
```

With `blood test --seeds 8`, seed 0 produced 310. The runner used 19 of 192 shrink probes and reduced the draw to 257. Running the following command in that package reproduced `assertion_failed: 257 >= 257`.

```sh
blood test --replay 'bt1_21_probe.bad stack limit_0_257' --engine vm
```

The token contains spaces and a dot. My first shell extraction stopped at `bt1_21_probe` and Blood rejected the partial token. Copy the whole quoted rerun command. Tape shrinking minimizes draws heuristically. The frame proof's shortest witness comes from the BFS arrival tree, a different mechanism.

## Linear resources survive a vector round trip

[The compile-fail script](scripts/check-linearity.sh) builds a separate workspace using the project's real `journal.blood`. These are the two failures it requires.

| Change in namespace `probe` | Diagnostic |
| --- | --- |
| Bind `let ticket = journal.begin(mut d)` and return | `linear_not_consumed` |
| Construct `journal.JournalCheckpoint { depth: 1, cursor: 0, log_count: 0, refund: 0 }` | `privacy_violation` |

`Vec.new_linear<Suspended>()` and `try_pop()` let the interpreter move a parent and checkpoint together. Even after popping to exhaustion, the vector still has a linear element type. [The drive loop](src/execute.blood) asserts emptiness and consumes the container with `Vec.drain_with`. The tracer can borrow the same checkpoint for a pre-rollback audit without taking ownership.

## Visibility and ownership surprises

- With `priv struct Stack` and `pub fn Stack.pop` in one file, `f.stack.pop()?` in another file in the same namespace failed with `dot_call`. Making the receiver type public and keeping its buffer field private fixed lookup.
- A `journal.Delta {}` literal in a sibling namespace failed with `privacy_violation` even though all fields have defaults. `journal.Delta.new()` constructs it at home. Same-package reads of private fields still work for the auditor.
- In a generic `restore<K: Eq + std.Hash + Copy, V: Copy>`, `map.insert(key, v)` on borrowed arguments produced `convention_mismatch`. The diagnostic requested a move or clone. Explicit `key.clone()` and `v.clone()` work. All instantiations here use fixed-size words, slot keys or integer nonces.
- A catch arm with two statements needed its own braces. Writing `catch { err => abort(mut active, err)` followed by `.None }` gave `expected =>, found }`. The block expression in `drive` both marks the frame and returns the empty option.
- An untyped list starting with `[0, 1, 63, 64, gas, std.u64.MAX]` in a `for` header produced `untyped_literal` even with a typed element later. Starting with `0u64` fixed it. The final model iterates a range instead.

## Package resolution and caches

Blood's documented first-party form is `Dep { name: "verify", source: .Blood }`. I tried it alongside `uint` with `blood pkg lock`. Git failed to resolve `github.com` in this sandbox and an elevated fetch was unavailable. That experiment could not establish whether the remote release tag resolves. There was no compiler barrier to consuming the checker from a workspace.

[The vendor notes](vendor/README.md) pin the available source and list every extraction and loop change. A fresh cache with `BLOOD_OFFLINE=1` passed check, lint, test, run, the compile-fail probe and an optimized build. No manifest points to a reference checkout.

The login shell initially returned `blood: command not found`. Prepending `$HOME/.blood/bin` resolved the installed compiler. A scratch package under `/tmp` with `BLOOD_CACHE_DIR=/tmp/blood-cache` also hit `cache directory "/tmp/blood-cache" is inside checkout "/tmp"`. The compile-fail script now places its disposable workspace under the repository and removes it on exit. The cache stays outside the checkout.

## Lints worth keeping

`blood test` can pass while the binary is unfinished. During development `unwired_export` flagged public methods that only tests reached until the CLI ran the interpreter. `large_copy_struct` identified 216-byte and 104-byte copies of the original environment and message types. Removing `Copy` made message ownership explicit. `unmarked_copy` flagged the tiny proof configurations where deriving it made sense.

The full upstream verification package also attracted advice in unrelated drivers. The vendored subset keeps the explorer and changes three reverse-and-pop loops to ordered iteration. The final project needs no lint suppression. CI checks the zero-findings line because advice alone can still leave a successful command status.
