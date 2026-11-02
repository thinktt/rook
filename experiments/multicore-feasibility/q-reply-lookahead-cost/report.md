# Q reply lookahead cost: park this fixed policy

Park this target/stride policy on the measured scope. The descriptive expanded
raw existing-probe exposure is **47.034 ns/all-P on 35 and 75.461 ns/all-P on 43**.
Producer input construction, wasted service, transport/copying, retirement and
interference remain unpriced. This decision is not a universal rejection of
lookahead, and admits no helper follow-on.

| Case | All P /H | Sampled P /hit pairs | Outcome0 /1 /2 pairs | Expanded raw probe ns/all-P |
|---|---:|---:|---:|---:|
|35|101,162 /24,514|3,161 /791|4 /33 /754|47.034|
|43|409,616 /228,914|12,800 /7,241|18 /346 /6,877|75.461|

| Case /outcome | Pairs | Mean raw lead ns | Mean raw probe ns | Raw probe sum ns |
|---|---:|---:|---:|---:|
|35 /0|4|1,249.750|358.500|1,434|
|35 /1|33|1,895.061|411.727|13,587|
|35 /2|754|1,876.813|180.548|136,133|
|43 /0|18|1,705.556|236.111|4,250|
|43 /1|346|1,880.020|244.931|84,746|
|43 /2|6,877|1,207.373|129.555|890,952|

Raw lead means are release-to-native-demand, including intervening owner work.
Raw probe means cover the original demanded projected-checker reply call. Both
include instrumentation/layout effects; the generic image is not the current PGO
image. Every stratum is available here. Full sums/extrema and fixed 8×8 lead-major/
probe-minor bins remain in [35 cost.json](/home/legolas/rook2-experiments/q-reply-lookahead-costs-20261102-01/lives/00-profile-35/cost.json)
and [43 cost.json](/home/legolas/rook2-experiments/q-reply-lookahead-costs-20261102-01/lives/01-profile-43/cost.json);
[results.json](results.json) gives exact rational expansion and raw-bin pointers.
Shared ns bins are 0–63,64–127,128–255,256–511,512–1023,1024–4095,
4096–16383,16384+.

Sampling is fixed every 32nd admitted P, first 31 unsampled, independently of the
later outcome. It can alias phases and is not randomized; rare 0/1 strata remain
sparse, especially the 4/18 outcome0 pairs. The expansion is
sum(H_s × sampled_probe_sum_s / sampled_pair_count_s) / allP. It assumes zero
producer/transport cost and all-ready results. Missing native-hit strata would
make it unavailable, never zero. No statistical unbiasedness, currentCCC
percentage, strict economic bound, min(lead,probe), deadline readiness, free
helper, saved FULL time, worker speedup, qualification or adoption follows.

All 5 cost and 7 TT controls, the single generic feature build, original 35/43 ON once
and independent terminal saved audit passed without repairs/retries. Actual
source OFF/ON parity is a focused control, not another replay. Mode 3, both
owner-local inventory hooks and TT-prefetch ON used actual pre-input gated
owner 14/white 6/black 4. Original strict 25 posts passed. Exact cold N/R was
35=3746843/10506351 and 43=4463030/550379; every inherited counter, close/expiry
partition, reply count and child-work series matched the accepted source 70 count.
The source 71 checker baseline is independently bound. No speculative Position,
future kernel/result or worker ran.

All intervals completed with one epoch; errors/overflow, clock/pair/legacy,
missing-pair, partial/abandoned/unwind masks were zero. Clock reads were 4,743 and
27,282, exactly sampledP+2×sampledHits. State was 2,544 B under 4 KiB; cold reports
were 2,986/3,031 B under 16 KiB. All 16 pure saved-report rejection controls passed.
H 0–3,8–13 applied/restored across five active stages/lives; no owned child remained.
This verifies finite placement/restoration, not continuous host exclusivity.

| Case | Whole native wall s | Native user CPU s | System CPU s | Total CPU s | Peak RSS KiB |
|---|---:|---:|---:|---:|---:|
|35|3.819198584|11.420128|0.008000|11.428128|19,760|
|43|3.313084830|9.910893|0.000000|9.910893|19,772|

Totals: native wall 7.132283414 s; CPU 21.339021 s (user 21.331021 s,
system 0.008000 s). Maximum per-life RSS was 19,772 KiB; RSS peaks are not additive.
These direct wait4 boundaries include all joined threads and the Python pre-exec
prefix. They are diagnostic lifetime evidence, without a comparative performance
claim. Pipeline completion took 30.742956385 s and independent terminal
audit ended at 36.278619562 s of the original 900 s clock;
there was no reset or successful life repeat.

The executed image is `d206eeed0faa54ebaf4fdf0ba53225a5afd247816d4c5182c6c1d748cd9c2871`.
Preparation is `20af7da819524f91c5bd4ee326bb13c0adc053d55ec25df4918de55ff03eaca7`; exact checker 71/source 73 manifest,
patch/proof/plan, six tools, image, audits and native/report receipts are bound in
[closure.json](closure.json). Source-ready, source patch, proof and frozen tools
remain unchanged. Raw products remain external under `/home/legolas/rook2-experiments/q-reply-lookahead-costs-20261102-01`.
