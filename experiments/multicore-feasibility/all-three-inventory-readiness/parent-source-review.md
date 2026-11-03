# Owner source review

I verified both76-file maps against all compiler inputs and current canonical
paired76. Exactly three files differ; no compiler input is added or removed.
Reconstructing the worker from the baseline requires only its hint documentation
and the two both_done→all_done substitutions inside is_complete_now. The evaluator
change is one comment. Complete, all_done, dispatch, failure, transport and actual
cache recovery bodies are literal. Numerical kernels and all existing caller
gates/consumption charges are unchanged.

The changed blocked-pawn control now requires false despite both colors ready;
its real complete still waits and preserves the actual cache. The added real
worker control checks completed/current/stale/zero/terminal epochs and forced
hints. Together with existing evaluator generation/search/mode/stop controls,
these are the selected18 default executions; they remain unrun.

This hint acquires no output or lease. Enlarged eager production uses only the
same admitted immutable Position and unused local row, with unchanged ordinary
and417-bound tactical producers. It cannot select/rollback a pawn cache or nest
a FULL. Normal complete and enclosing activation still drain actual readers and
preserve completed state on failure. Added speculation may overrun or be wasted;
owner wait PCs establish neither pawn-tail frequency nor saved work.

Proceed with one matching generic admission, then a separately frozen old/new1/4
screen if it passes. No PGO, tuning, canonical adoption or qualification is
selected. Retain all existing artifacts and the parked lazy-low variant.
