# Actual-child map lead: measure the opportunity before adding a worker

The retained three-thread search builds a coherent Influence map on the
coordinator before the color helpers can consume it. A distinct scaling idea is
to start preparing the map for an **actually selected** child while the owner
constructs and enters that child. This avoids predicting sibling searches, but
does not yet establish useful overlap or a profitable fourth thread.

One possible producer owns a copy of the actual child Position, receives it
after construction and builds one map. The owner would select the result only
at that frame's original scratch-None demand, preserving supplied maps, logical
charges, retained state, TT/learning/pawn order and Host behavior. A TT hit,
draw or stop may return before that demand. The producer's publication, map
copy, real retirement on every return, worker lifecycle and any wait or wasted
work must be priced. A no-wait fallback would also need safe ownership while a
discarded job finishes.

A broader alternative keeps a private mirror of the entered search path and
publishes compact transitions earlier. That reduces repeated Position copies but
must reconstruct each child before building its map. It needs ordered frame and
root epochs, null/IIO/retry handling, bounded backlog and a real recovery path
if work is dropped; a ply number or position hash is insufficient. Q subtrees
can be excluded only while the mirror stays at their ordinary parent. This is
not the failed sibling forecast or whole-branch replay, but it adds indispensable
stream work and can queue maps that TT or draw returns never need. An independent
source challenge emphasized these costs and the distinction between waiting for
partial work and using only results already ready.

The existing [sampled owner diagnostic](../../experiments/multicore-feasibility/owner-phases/report.md)
suggests substantial map and child-construction pools in one generic profile35
run. Its 216 ns map and 109 ns child means come from different populations and
cannot be added into available lead time or treated as c242 costs. The earlier
[current-node review](earlier-current-node-influence.md) also found little
unconditional work after TT and before map demand. A new measurement must pair
the same child's actual lead and map, including frames that never demand a map.

The proposed small observation is restricted to the first attempt for an
ordinary MAIN child after frontier admission. A private activation ticket marks
the time immediately before and after the real child construction, then that
same frame's first scratch-None map demand and map-build span. Direct Q handoff,
charge/stop, draw and TT returns are classified separately; a descendant's map
must never satisfy the ticket. Scout retries are counted separately and receive
no first-attempt credit. Fixed-stride samples feed bounded joint histograms and
the sums of `min(lead, map)`; no trace forest, result cache or worker is needed.

For the single-owned producer, use **post-child** lead and count both demanded
and discarded jobs. The pre-child interval is a more generous comparison for a
transition producer, but its own reconstruction must consume part of that
interval. In a simplified waiting model with lead L, helper reconstruction C,
equal local and helper map cost M, and no backlog, at most
`min(M, max(0, L - C))` can overlap before delivery costs. A ready-only consumer
needs the whole reconstruction and map to finish
before demand. Even the count-scaled sampled minimum assumes free publication,
delivery, reconstruction and no backlog; it is a diagnostic indicator for the
observed policy, not a hard bound, readiness result or c242 speed forecast.
The mirror's full event volume and Q/retry policy are outside this narrow cohort.
Periodic sampling, clocks, altered layout and the retained readiness-dependent
inventory hooks can all change the measured intervals.

An isolated source-only observer is being prepared. No producer, queue, native
observation or adoption is selected by this note. The retained c242 image and
all earlier experiments remain unchanged.
