# Blood sources

Both packages come from [anomalyco/blood at bf06b569](https://github.com/anomalyco/blood/tree/bf06b569ead3ad09daa354f34d08e836e1f1a02f/pkg) under the [MIT license](LICENSE). This is the available source checkout. The compiler is the separate 0.0.23 release, build `304e45c1`.

- `uint/` contains the upstream manifest, `limb.blood`, `u128.blood`, `u256.blood` and `u512.blood` unchanged.
- `verify/` contains the breadth-first explorer and its supporting definitions. Its local manifest uses `caps: []`. The original batch paths assume Blood's own workspace layout.

To audit the subset against that revision, compare `verify/model.blood` with the concatenation of these upstream ranges in order.

| File under `pkg/verify` | Inclusive lines |
| --- | --- |
| `model.blood` | 1–118, 181–235, 268–281, 571–682 |
| `reach.blood` | 9–36 |
| `pbt.blood` | 90–93 |

`verify/space.blood` omits the asserting `Spec.explore` wrapper at lines 193–206. The two initial-state drains iterate by ownership in source order. The exact explorer uses `for … else` to detect a full initial frontier and iterates its action buffer in order, cloning each action for the graph. These changes address Blood 0.0.23's `reverse_pop_drain` and `manual_for_else` lints. State interning, BFS queueing, witnesses, bounds and proof construction come from upstream.

Only the exact safety explorer is used by blevm. The upstream test suites, campaigns, conformance, liveness and linearizability drivers are outside this subset.
