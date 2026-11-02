# TT read-prefetch: completed generic screen

The fixed three-case generic screen completed with exact replay fidelity and small, descriptive reductions in aggregate medians. The new flag-on image was0.615% lower than flag-off in mode1 and0.749% lower in mode3 by summed case-median Search wall. Against the preserved generic image, flag-on was0.480% lower in mode1 and0.608% lower in mode3. These three observations per cell do not establish a repeatable gain or its cause. The retained c242/profile1a81 leader remains unchanged; this closes the generic result without adoption or PGO work.

Both seven-test rows passed, default and `branch-transactions`:14 exact focused executions, not the full feature suite. Two finite startup controls passed. All72 fresh Search lives passed the original full-stream comparator and independent native/placement audit:18 warmups,54 measured observations,840 ordered posts,72 distinct native PIDs and72 clean direct native exits. Every variant retained both inventory hooks; only on1/on3 added `--tt-prefetch`. Each case used one warmup per cell followed by three fixed rotated measured rounds. No idle probes or replacement lives ran.

The closeout independently reconsumed all72 saved lifetime/placement/readiness records and rehashed1,366 distinct files, including864 per-life files. Actual mode1 owner14 placement covered36 lives; mode3 owner14/white6/black4 covered36 lives, verified before search input. Per-life and pipeline housekeeping restoration passed. Guest sibling5/7/15 ticks were predominantly idle with minor system/IRQ activity; this is not exclusive host isolation. [Terminal audit](/home/legolas/rook2-experiments/tt-prefetch-continuation-20261101-01/reconciled.json) and [results](results.json) retain complete bindings.

Values below are median [minimum, maximum] of the three measured observations. Search wall and whole-life CPU are seconds; RSS is Linux peak KiB. Whole-life CPU includes all joined threads and startup/shutdown; it is not coordinator-only CPU. Full whole-life/non-Search wall samples and ranges are in results.json.

| Case | Cell | Search wall s | Whole-life CPU s | Peak RSS KiB |
| --- | --- | ---: | ---: | ---: |
| profile-35 | preserved1 | 4.475823 [4.430749, 4.485991] | 4.476846 [4.432324, 4.487033] | 19552 [19488, 19660] |
| profile-35 | preserved3 | 3.735993 [3.718674, 3.759424] | 11.207441 [11.155497, 11.277607] | 19500 [19372, 19672] |
| profile-35 | off1 | 4.494049 [4.441295, 4.494491] | 4.495205 [4.442204, 4.495914] | 19492 [19396, 19584] |
| profile-35 | on1 | 4.444827 [4.403842, 4.456713] | 4.445557 [4.404960, 4.457717] | 19412 [19236, 19556] |
| profile-35 | off3 | 3.747925 [3.713606, 3.769262] | 11.242179 [11.140202, 11.307105] | 19520 [19500, 19720] |
| profile-35 | on3 | 3.720468 [3.686246, 3.722917] | 11.159897 [11.058226, 11.168609] | 19536 [19448, 19592] |
| profile-08 | preserved1 | 0.392396 [0.390106, 0.393231] | 0.394271 [0.392106, 0.395536] | 19392 [19384, 19512] |
| profile-08 | preserved3 | 0.366846 [0.365242, 0.368287] | 1.101227 [1.096532, 1.104909] | 19544 [19524, 19680] |
| profile-08 | off1 | 0.392719 [0.390839, 0.393025] | 0.394529 [0.392451, 0.394748] | 19560 [19440, 19656] |
| profile-08 | on1 | 0.389319 [0.386838, 0.389528] | 0.391298 [0.388678, 0.391359] | 19508 [19460, 19520] |
| profile-08 | off3 | 0.375126 [0.371142, 0.381117] | 1.126382 [1.114344, 1.144205] | 19560 [19532, 19748] |
| profile-08 | on3 | 0.366546 [0.362087, 0.376094] | 1.100646 [1.087153, 1.129124] | 19612 [19456, 19628] |
| profile-43 | preserved1 | 3.487538 [3.479421, 3.526904] | 3.489443 [3.480427, 3.528305] | 19496 [19428, 19604] |
| profile-43 | preserved3 | 3.217907 [3.204484, 3.222798] | 9.653713 [9.613455, 9.668334] | 19640 [19468, 19816] |
| profile-43 | off1 | 3.480309 [3.478597, 3.503871] | 3.482067 [3.479844, 3.505143] | 19512 [19492, 19516] |
| profile-43 | on1 | 3.481506 [3.456837, 3.484207] | 3.482829 [3.458038, 3.485549] | 19580 [19420, 19604] |
| profile-43 | off3 | 3.208123 [3.206597, 3.229075] | 9.624454 [9.619494, 9.687126] | 19624 [19580, 19744] |
| profile-43 | on3 | 3.189243 [3.179314, 3.191036] | 9.567997 [9.536973, 9.573019] | 19584 [19584, 19628] |

| Sum of case medians | Search wall s | Whole-life wall s | Whole-life CPU s | Non-Search wall ms | RSS KiB sum |
| --- | ---: | ---: | ---: | ---: | ---: |
| preserved1 | 8.355756 | 8.379262 | 8.360560 | 23.077 | 58440 |
| preserved3 | 7.320747 | 7.348072 | 21.962381 | 27.764 | 58684 |
| off1 | 8.367077 | 8.389621 | 8.371801 | 22.280 | 58564 |
| on1 | 8.315653 | 8.338674 | 8.319684 | 22.537 | 58500 |
| off3 | 7.331173 | 7.358385 | 21.993015 | 27.212 | 58704 |
| on3 | 7.276257 | 7.303768 | 21.828540 | 28.700 | 58732 |

The RSS sum is an arithmetic sum of three separate case medians, not a simultaneous footprint. Summed medians are descriptive aggregates; they are not a measured combined run.

| Search-wall median change | on1/off1 | on3/off3 | off1/preserved1 | off3/preserved3 | on1/preserved1 | on3/preserved3 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| profile-35 | -1.095% | -0.733% | +0.407% | +0.319% | -0.693% | -0.416% |
| profile-08 | -0.866% | -2.287% | +0.082% | +2.257% | -0.784% | -0.082% |
| profile-43 | +0.034% | -0.589% | -0.207% | -0.304% | -0.173% | -0.891% |
| Sum of case medians | -0.615% | -0.749% | +0.135% | +0.142% | -0.480% | -0.608% |

Within-image on/off whole-life CPU changes were−0.623% mode1 and−0.748% mode3; whole-life wall changes were−0.607% and−0.742%. Summed RSS median changes were−64KiB and+28KiB. Mode3 flag-on used2.624 times mode1 whole-life CPU while Search wall was12.499% lower. Off/preserved wall drift and overlapping per-case ranges remain visible: profile43 mode1 was+0.034% on/off, and profile08 off3 was+2.257% against preserved3. There is no significance, threshold or causal cache-latency claim.

The original root [pipeline](/home/legolas/rook2-experiments/tt-prefetch-20261101-01/pipeline.json) remains failed at lowering with `AssertionError(('lowering', 1))`; its lowering result remains `AssertionError('no optimized read-prefetch lowering')`. Tests and the one generic build had passed; no cold or replay life had started. The first checker admitted hints only inside ordinary bodies and rejected the actual outlined form. Its raw objdump/nm and failure receipts are preserved unchanged. The transparent continuation reused14 tests, the exact image/build receipt, source-before archive and saved objdump/nm: zero new tests, builds, repeated cold controls or repeated Search lives.

The continuation issued one bounded `readelf -rW` and preserved its actual output. [Outlined proof](/home/legolas/rook2-experiments/tt-prefetch-continuation-20261101-01/lowering/result.json) binds saved instruction bytes to the ELF, the read-T0 pair at0x39b0c/0x39b10 in `RememberedTable::prefetch_position`, and ordinary call0x541bc through GOT0xfdb90. Its actual `R_X86_64_RELATIVE` addend0x39ab0 identifies the outlined helper; five guard branches bypass that call. The helper computes the live48-byte TT group and hints offsets0/47. This is an outlined indirect call with duplicate group/modulo computation before the later authoritative probe, including the helper division path; it is not the originally assumed inline pair. Static lowering and source admission do not establish dynamic hint counts, executed division frequency, cache hits or the cause of timing differences.

The original monotonic start40319351517455 and deadline42119351517455 were retained across failure and repair:1800s without reset. The terminal audit completed at41070591766351,751.240249s from original start. Both raw audits, stage exits, copy hashes and original failure are bound in results/closure. This closeout only read saved data; it did not rerun the expired-clock whole-pipeline CLI, engines, tests, builds, binutils or timing.

Candidate generic image SHA256 `a38e197c9f99c26d3b380c7fda396d363f928e63ba18b4b26107da1af940292e` (7,934,576bytes); preserved generic image `d71c4f9fa662af73c81d891f16c2b56ded2d2ccfbe982ed5ae81829a14fd573d` (7,932,032bytes). Candidate source70/control69 inputs match their build/source receipts. Candidate source-map SHA256 `d1f2802b29a3dfe1c0b65ced1b91021eaff24f152c8ab069f53593c520bdee9b`, control `0d0a778b563104b9c75aeedfa2f61b55f8c1ba3d2dcf1c88f4917a9c8d52da8d`; the canonical JSON encoding is specified in results.json. The source patch/preparations/build receipt and complete file maps are hash-bound there. Five existing source files changed and one test file was added. Rust1.85.1/LLVM19.1.7, x86-64 generic target, opt3/ThinLTO/oneCGU/panicabort/debug1 and no PGO were matched to the preserved generic recipe.

All comparisons concern these generic derivatives and fixed original35/08/43 inputs. They are not c242 timing, dynamic hardware evidence, full gameplay qualification or permission to replace retained artifacts. No discrepancy was found in the saved counts, hashes, summaries or receipts.
