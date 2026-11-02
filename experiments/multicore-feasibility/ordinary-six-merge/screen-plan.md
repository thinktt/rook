# Fixed generic ordering screen

Source-only setup; no preparation, tests, builds or native lives have been run by this setup author. Parent reviews and schedules execution. This screen compares the original generic TT-prefetch image `a38e197c9f99c26d3b380c7fda396d363f928e63ba18b4b26107da1af940292e` against the generic six-merge-v2 image `21bc34bbc40f56c5f4b3ed6e2a76a0d84fdadf0713aba527ef4eec4a225a424f`. It admits source-ready-v2 SHA `47fc10224a00f03943a1ebbb3b2a03f9120b0a89d4aa65b18ca61c18b97c4ed4` and focused-closure SHA `4c0504456dda8b79bb921f91c89033e63346a184376bb4d9bae3d755a6d9659f`, with the actual focused result, all four stage stream hashes, default8/branch9/TT7 controls and generic build receipts. V1 evidence remains historical.

Both images use `--threads=1` or `--threads=3`, `--owner-local-inventory --q-owner-local-inventory --tt-prefetch`. Each of profile35/08/43 has one warmup per configuration followed by three measured rounds: 48 fresh replay lives, 12 warmups plus 36 measured. `screen_common.schedule()` freezes case and configuration rotations before execution. Three rotations across four configurations are not a fully balanced four-slot design; no retuning or retries follow results. No idle process, PGO, qualification or adoption claim belongs to this lane.

The existing released replay checker and wire tap check complete original semantic posts/work projection. Their original adapter does not provide an independent cold exact final N/R record on these images, and the tap does not capture the cleanup `end(data)` quit write; original checker success, native wait4 and joined process ownership supply terminal evidence. The screen does not relabel the work projection as final N/R parity.

Use existing `colors-three/account_threads.py`, pre-first-input placement gate, original native receipt and original saved-data lifetime auditor. Mode1 must have actual owner14 and one native thread; mode3 must have owner14, named white6 and black4, each singleton affinity, before search input. All supervisory/Node/Python work uses H0-3,8-13, with inherited engine masks narrowed by the released adapter. Reapply housekeeping before every life, restore the recorded masks once after collection and audit the saved restoration receipts. This is affinity control rather than exclusive-host isolation.

Each Node replay is owned by a fresh existing `SingleLifeOwner` subreaper, including adopted detached descendants. No overlapping lifetime is permitted. Signals set a stop flag; the driver retains ownership while bounded TERM/KILL cleanup drains children. Each life gets 180s including eight seconds reserved for cleanup. One monotonic 1800s limit covers preparation validation, collection, restoration and the terminal auditor; collection reserves 120s for the auditor. Failures retain all completed and partial evidence, prevent subsequent lives and return failure. No automatic retry or lost failure is allowed.

The saved auditor reparses all 48 original streams (560 posts), exact image/argv and frozen fixture/tool hashes, actual named placement, native exits, Node ownership, schedule and monotonic deadlines, housekeeping restoration, search elapsed, whole-native CPU/elapsed and maximum RSS. It reports three-observation median/min/max per case/configuration and sums case medians (RSS stays per case). Native CPU includes joined native threads and the released small preexec wrapper scope. Search elapsed and whole-process elapsed remain separate. The in-pipeline audit is itself supervised and waited; a subsequent saved-only audit independently checks its actual exit receipt and output hashes.

After parent source checks, freeze once into an external fresh file (this command performs saved-data admission only):

```sh
taskset -c 0-3,8-13 /usr/bin/python3 -B /home/legolas/rook2-multicore/experiments/multicore-feasibility/ordinary-six-merge/screen.py prepare \
  --candidate /home/legolas/rook2-experiments/ordinary-six-merge-focused-20261102-01/rook2-candidate \
  --candidate-sha256 21bc34bbc40f56c5f4b3ed6e2a76a0d84fdadf0713aba527ef4eec4a225a424f \
  --candidate-build /home/legolas/rook2-experiments/ordinary-six-merge-focused-20261102-01/candidate-build \
  --focused-receipt /home/legolas/rook2-experiments/ordinary-six-merge-focused-20261102-01/result.json \
  --output /home/legolas/rook2-experiments/ordinary-six-merge-screen-preparation-20261102-01.json
```

Then, only in the scheduled native window:

```sh
taskset -c 0-3,8-13 /usr/bin/python3 -B /home/legolas/rook2-multicore/experiments/multicore-feasibility/ordinary-six-merge/screen.py run \
  --preparation /home/legolas/rook2-experiments/ordinary-six-merge-screen-preparation-20261102-01.json \
  --output /home/legolas/rook2-experiments/ordinary-six-merge-screen-20261102-01
```

After the driver exits, a saved-only terminal audit uses a fresh output path:

```sh
taskset -c 0-3,8-13 /usr/bin/python3 -B /home/legolas/rook2-multicore/experiments/multicore-feasibility/ordinary-six-merge/screen_audit.py \
  /home/legolas/rook2-experiments/ordinary-six-merge-screen-20261102-01 \
  --output /home/legolas/rook2-experiments/ordinary-six-merge-screen-20261102-01/terminal-audit.json
```

The parent records and waits for this last audit process too before closing the experiment. All run logs, binaries and bulky saved evidence stay external. These scripts never invoke Cargo, rustc, build helpers, tests, binutils or old campaign drivers.
