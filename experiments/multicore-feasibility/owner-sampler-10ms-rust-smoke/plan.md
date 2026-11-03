# Prospective one-life 10ms Rust-std compatibility smoke

Selected after parent source review and the separately passed C control. Guarded import/AST checks passed with zero native launches or affinity mutations; fresh guest preflight passed. Exactly one
`adapter.py --output <fresh-absolute-directory>` invocation runs the existing
`/home/legolas/rook2-experiments/owner-sampler-20261101-01/rust-runtime-pie`
with the existing sampler library, argv containing only that binary, and an
explicit10000us request. No rebuild, C repeat, retry, sweep, engine profile or
automatic follow-on exists. The C adapter and old failed1ms evidence are unchanged.

The adapter pins both actual binaries, original Rust/collector sources, old raw
result, saved runtime ELF stdout and compiler-version stdout, the old helper and
standalone Placement source. The pinned old result binds the actual Rust build
command and saved ELF metadata. Rust image SHA256 is
`e11f9ba5715f3228e2ec996ea6cb30e03c2acb5c77a7e4664b9a35d28fd6a141`;
library is `ad7dd6817f1d1c1b260684906eecff59df5f41a802370bf5995cc73536925786`.
The saved ELF is PIE/DYN; no new compiler/binutils/runtime probe is required.

Actual old build: `/usr/bin/rustc --edition=2021 -C opt-level=2 -C debuginfo=1
-C panic=abort -C target-cpu=x86-64 -C relocation-model=pic -C link-arg=-pie`.
Saved compiler is Rust1.85.1 (4eb161250,2025-03-15), LLVM19.1.7, GNU x86-64.
It tests Rust-std startup and normal return with panic=abort; it does not test
unwinding, panic recovery, delivered SIGSEGV, stack overflow or engine recursion.
The source busy loop budgets300ms owner CPU; the original validator requires
at least250ms, nonzero work and at least10 delivered samples. That floor stays.

The helper source is hash-checked before loading into an isolated in-memory
namespace; its old main is removed and never invoked. Only validate_runtime's
chained timer-configuration assertion changes1000000→10000000ns. All sample,
runtime, loss, PC/PIE and normal-exit checks remain literal. Its private H is
prospectively H8={0,1,8–13}; the standalone hash-pinned Placement is loaded
separately, with no old common chain or C-adapter import.

The existing run_command watcher retains its20s work/watch limit, up to2s failure reaping, WNOWAIT/join/group cleanup and output caps. One original60s clock begins at main entry and includes
pins, setup, one life, validation, restore and post-input identity checks. Start,
deadline/end nanoseconds and adapter PID/startTicks are retained. H8 is applied
once; original PID/TID/startTicks/affinity, partial apply/error, restore rows/errors
and the adapter's separately restored affinity are saved even on failure. No
global/security setting changes. Parent native scheduling remains external.

The unchanged runtime validator requires two distinct owner/helper TIDs with
owner TID=PID, both observed on CPU14 with singleton affinity14. Each queries an
enabled alternate stack from its ordinary stack: pointer>0, size≥2048, flags0.
The helper is created after the busy phase and joined before successful checksum
and completion output; normal process exit and empty stderr are mandatory.
Collector creator/clock owner/recipient/terminal TID must all be the owner, with
exact armed10000000ns startup/final readback, zero setup/error/wrong-TID/overflow/
handler-replacement flags, complete sequential sample records, and summed
overruns≤1% of delivered samples. Overruns never weight PCs. At least one sample
must occur during the busy phase and at least one map to the main ELF; every PC
must have a captured mapping and any main-ELF load bias must match saved PT_LOAD.

A pass means this one coarse collector configuration coexists with the retained
Rust-std alternate-stack initialization and normal teardown. There is no function
ranking, exact-engine compatibility, profiling accuracy or overhead conclusion.
No metadata obstacle was found. The parent guarded source check loaded only helper definitions, verified the sole validator delta and saved ELF parser, and checked all artifact hashes. No build or native life ran before freeze.
