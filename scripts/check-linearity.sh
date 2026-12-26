#!/bin/sh
set -eu

# Compile against the actual checkpoint implementation in a disposable workspace.
cd "$(dirname "$0")/.."
scratch=$(mktemp -d "$PWD/.probe.XXXXXXXX")
probe=$scratch/project
trap 'rm -rf "$scratch"' EXIT
mkdir -p "$probe/src" "$probe/vendor"
cp -R vendor/uint "$probe/vendor/"
cp src/journal.blood "$probe/src/"
cd "$probe"
echo 'Workspace { members: [".", "vendor/*"], toolchain: "0.0.23" }' > workspace.blood
echo 'Package { name: "probe", src: "src", deps: [Dep { name: "uint" }] }' > package.blood
cat > src/misuse.blood <<'BLOOD'
namespace probe

pub fn drop_frame(mut d: journal.Delta) {
    let ticket = journal.begin(mut d)
}

pub fn forge() -> journal.JournalCheckpoint {
    journal.JournalCheckpoint { depth: 1, cursor: 0, log_count: 0, refund: 0 }
}
BLOOD
if blood --all-errors check > diagnostics 2>&1; then
    echo "Blood accepted invalid checkpoint usage" >&2
    exit 1
fi
for diagnostic in linear_not_consumed privacy_violation; do
    if ! grep -q "$diagnostic" diagnostics; then
        cat diagnostics >&2
        exit 1
    fi
    echo "rejected as expected  $diagnostic"
done
