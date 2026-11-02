# Only the previously unstarted lives

The original -01 compile failure, -02 expected-stop fixture failure, -03 wrapped
error compile failure and -04 adapter import failure remain immutable. Source -04
changes only the cfg(test) fixture from original source72; production bytes match.
The -04 raw contains all4 census+7 TT passing controls and the one successful
generic feature build, image d4314e3b9c9b9245912d83f1362e38e7f3cc7bf97f20e1199d3acb3427e01eb9.
Neither replay had started. None of those successful stages is repeated.

`continue_lives.py` binds that failed state and all prior pins, plus its new source
and this plan. It aliases the unchanged depth3 collector's `collector_common`
import before loading it. No engine/source/selection-policy change is made. Only
ON35,43 once and one saved audit run in a fresh external -05 raw. Same H10,
14/6/4 gate, inventory hooks, prefetchOFF, 180s life caps and120s audit reserve.
The original absolute start64479698899778/deadline65379698899778 remains in force.
Original failed status is explicit; saved re-audit verifies all reused stages,
all raw posts/wait4/placement/reports/N/R, report-negative controls, unchanged pins
and both finite housekeeping restorations. No successful replay is repeated.

Proposed authorized repair command, on H:

```
taskset -c 0-3,8-13 /usr/bin/python3 -B continue_lives.py --output /home/legolas/rook2-experiments/q-reply-lookahead-counts-20261102-05
```
