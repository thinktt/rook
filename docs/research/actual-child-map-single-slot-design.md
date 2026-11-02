# Actual ordinary-child map: one owned ready-only slot

2026-11-01. Source/evidence design only; no implementation, freeze, test, build
or native run. Baseline is the exact69 source files at
`/home/legolas/rook2-experiments/workspaces/single-owner-20261028-01`.
The question is one fourth thread making the **actual** ordinary MAIN child's
coherent Influence, while the existing owner and two color FULL roles remain.
It is separate from TT prefetch, sibling prediction and child-preparation pools.

**Recommend at most one integrated generic discriminator of the protocol below,
conditional on the lifecycle/placement controls.** It can answer whether this
specific ready-only producer ever pays its real costs. The evidence does not
justify a scheduler, transition mirror, transport tuning or a speed prediction.
If honest four-thread admission or safe cleanup requires a broad rewrite, stop
at economic rejection rather than enlarge this experiment.

The saved [paired-demand report](../../experiments/multicore-feasibility/main-child-map-lead-fixture-repair/report.md)
has ordinary-bound attempts1,639,019/424,745 and demands1,457,775/218,023 for
original35/08. Among5,703/853 paired samples,256×actual paired
sum(min(Lowned,map)) was261.679/15.414ms; corresponding Lpre indicators were
296.940/15.450ms. These are optimistic **observed-policy indicators**, not
speed bounds, readiness, c242 costs or exact wall partitions. The owned figures
are about160ns/36ns per eligible attempt before publication, delivery, retirement,
backlog or remote-service cost. Actual admitted jobs/readiness remain unknown.

Use one logical outstanding job per Search, built from two private bounded
`sync_channel(1)` transports: owned `Job{epoch,id,position}` and owned
`Done{epoch,id,map}`. The owner alone admits jobs and keeps Outstanding until
matching Done is acquired. Thus there cannot be one running job plus another
queued job, despite the two transport buffers. Use `try_send`/`try_recv` on all
hot owner paths; this means no wait for capacity/data or numerical completion,
not a claim that standard-library synchronization is wait-free or free.
Do not add raw shared payload cells or custom unsafe Send/Sync implementations.

The fourth helper is created/pinned before protocol input, parks outside guarded
search scopes, and uses fixed active `try_recv` polling/spin_loop inside them.
This is a deliberate CPU-cost choice to avoid one wake syscall per~200ns kernel;
its full active-core time counts. Cold activation/parking uses a small checked
control/Condvar handshake following the existing FULL scope pattern, without
extending the colors packet, done predicate or ownership. No hot per-job wake,
per-job thread/Arc allocation, queue refill, work stealing or adaptive backoff.
The channels/control are created once; do not assume their moves, cache traffic
or implementation incur zero allocation/cost without checking the actual build.

1. At the existing ordinary MAIN else-branch after frontier admission and real
   `Node::child`, check the **same** depth/ply/maximum-depth handoff gate as the
   ensuing call and Search-owned coherent permission. Try to reap a completed
   abandoned job once. If occupied, count busy and return no ticket; never wait
   or evict a live result. Otherwise publish a value copy of that child's actual
   Position and a fresh checked/nonwrapping(epoch,id). No projected/reconstructed
   child, parent/Node/retained pointer or root/evaluator borrow is sent.
2. Return a private linear, non-Clone, !Send ticket explicitly into that child's
   ordinary wrapper and its two original ensure sites. Identity is a generation
   and activation ID, never ply, TT key, placement hash or "next map". A tiny
   owner-only registration shared with the ticket can be Arc-backed atomic
   id/abandoned metadata, so ticket Drop marks exactly its still-live ID without
   locking or borrowing Search across recursion. The helper never accesses it;
   channel synchronization, not these owner metadata atomics, publishes payloads.
   This prices per-ticket Arc bookkeeping and avoids making public Search !Send
   through an Rc field. No payload reference escapes either endpoint.
3. The helper owns Job, calls only `Influence::build_coherent(&position)`, and
   ends all input/kernel/accounting accesses before moving Done into the result
   transport. It reads no TT/history, pawn cache, learning, RootContext, Node,
   work clock, Host or logical diagnostic counter. Publication transfers owned
   bytes after construction; the owner can acquire only a fully initialized map.
   A full result channel is an invariant failure, not permission to overwrite.
   After result send completes, helper publishes a separate exact done_id Release.
   Demand checks it once Acquire before any result-channel receive; output bytes
   written before done do not count as ready, and no in-progress copy becomes
   an implicit waiting grace period.
4. At that activation's original **scratch-None** ensure, try the result once.
   Accept only exactly matched(epoch,id), live registration and nonterminal
   worker. Install/copy the complete128B map into that local scratch **before** clearing
   Outstanding or acknowledging another job. Receiving Done alone is not the
   owner reuse boundary; no borrowed reference into channel storage is exposed. Empty/busy means mark this ticket abandoned immediately
   and run the unchanged local producer. Never try again at the second ensure,
   after local build, or during a scout retry. A late result is discard-only.
5. Supplied scratch Some wins unchanged and triggers no consume/charge. Ready
   selection belongs **inside** the existing scratch-None production boundary:
   prefilling scratch before calling ensure would wrongly skip the original
   `DIAGNOSTICS` influence_builds increment. Ready/local both charge that logical
   creation once; Some charges zero. Influence itself charges no semantic
   relation query; its consumers retain those charges and N/R chronology.
6. All normal/Stopped returns settle the linear ticket via a narrow wrapper;
   Drop marks abandonment on early return/unwind. Abandonment never clears
   Outstanding. The completed stale map may be reaped once at a later admission
   or demand, then discarded before another job is admitted. Descendants while
   busy build locally; they cannot consume an ancestor's result. No per-frame
   retirement wait, background cancellation/reset or reuse before completion.

`Position` is160B, including mailbox, chronological source lists, attack planes,
EP/rights and identities; Influence is128B. Both are owned values, automatically
Send-compatible here. An ID is sufficient only because the private explicit
call chain ties it to this one immutable child until demand; FAST mutates retained
state, not Position. Native EP, castling, promotion and rights transitions remain
`Node::child`'s work. Payload sizes are not actual transferred cache bytes: job/
result envelopes, copying, channel metadata, refcounts and cache ownership add
cost. Even discarded jobs compute and return a map in this protocol.

| Path | Required behavior |
|---|---|
| MAIN first attempt entering ordinary | May submit after actual child; first own scratch-None ensure alone may consume. |
| Direct Q gate, frontier skip, root capture, IIO's separate child loop, mate probe, null transition, scout retry | No submission/ticket for that transition; unchanged original producers. |
| MAIN loop reached inside IIO/null/retry recursion | Its own actual MAIN children remain eligible; no dynamic-extent exclusion. |
| Early charge stop, draw or TT cutoff | No map demand/charge; abandon any submitted ticket without waiting. |
| Fast demand followed by normal ensure | One consume/local build, same scratch; no duplicate helper demand. |
| Public/custom positions or permission cleared | Existing scalar route; no helper or geometry upgrade inferred from Node/hash. |
| Supplied map, root/Q/FULL public entry | Authoritative existing map/route; no ready-map substitution. |
| branch-transactions or child-preparation build | Initial private worker option unsupported/rejected cold; canonical calls fall back unchanged. No shared worker in detached clones/journals. |

Keep the existing private Search activation facade and original FULL checkpoint,
geometry clearing and timing cleanup order. Add a separate map checkpoint around
the same body; partial opening, nested scopes and unwind must restore both even
when one cleanup fails. After the original FULL restoration attempt, disable map
admission, abandon any remaining job, drain its real completion and park the
helper before the outer call returns. Closing a nested scope must not resurrect
an earlier depth after terminal shutdown. Search end may wait for retirement;
**ready-only applies to demand, not to terminal cleanup**. No new work-clock or
Host poll is added. Host stop/abort/I/O and other Stopped variants keep their
canonical poll/result and ticket abandonment; cleanup cost delays actual return
and must be measured, not hidden from go→move/native lifetime.

Worker Drop/shutdown closes admission, drains or joins every started thread before
payload destruction; it never detaches to claim success. Persistent channels and
owned messages prevent a stale task referencing dead search frames. Startup
failure rolls back the new thread without replacing the existing FULL pair.
Disconnect, wrong ID, exhausted generations, failed publish or worker panic is a
sticky invalid experiment, never a ready result or an ordinary domain miss.
Use local fallback if a normal numerical result remains possible, retain the
original Host/Stopped result, and report the transport failure outside wire so
qualification rejects it. Always attempt both cleanup paths; cleanup errors must
not replace an existing unwind. Production panic-abort is terminal, not recoverable
by catch_unwind. A pure finite kernel is not a hard OS scheduling deadline:
standard Rust cannot cancel/time-bound arbitrary join. Existing external bounded
native supervision remains indispensable; failure to retire invalidates the run
and must never permit a subsequent search/slot reset.

Two concrete integration blockers must be resolved before implementation admission:
source69 `Evaluator::set_threads`/configured_threads cap capacity at3, so merely
passing `--threads=4` does nothing. Use one explicit private four-thread selection
that retains evaluator3 and adds map1; report requested/configured total4 and
actual named TIDs before input. Preserve ordinary public modes1/2/3. Move new
worker/configuration fields through `Search::map_host`/Session without cloning
or restarting; table replacement is unrelated and must not discard its state.
Reject unsupported affinity/feature combinations cold rather than silently claim4.
Second, proposed mapCPU2 is in the current housekeeping mask0–3,8–13. A later
trial uses prospective H0,1,8–13 with sibling3 idle for every cell and verifies
owner14/FULL6,4/map2 actual masks. The eagerly spawned parked helper has exact
Linux thread name `rook2-map-child`; the separate name-based placement adapter
must identify all four TIDs before input, including both unchanged FULL names.
This design makes no new live affinity/topology query and changes no quiet window.

Focused controls must force real paths, not merely model slot arithmetic: exact
ready-hit versus late-miss maps and complete search state/N/R; nested busy/old-ID/
next-search collisions; delayed input read/result publication proving abandonment
cannot release/reuse storage; normal/early/panic Drop and partial startup/terminal
close; fast→normal and supplied Some charges under D=true/false; Q/null/mate/
frontier/scout retry and actual MAIN-inside-IIO domains; Host stop/abort/I/O and
work limits with unchanged captures; real EP/castle/promotion/rights children and
coherent/scalar equality; public custom positions plus feature/journal fallback;
Session/host/thread inspection and unchanged TT replacement. Use deterministic
barriers/latches and real ensure/recursive seams, not sleep-based readiness tests.
The TT cutoff fixture must actually cut its request window, retaining the lesson
from the two immutable diagnostic failures.

If these controls pass after separate authorization, use one fixed generic
retained3 plus matching candidate3-off and candidate4-on original35/08 pilot, both inventory
hooks, actual normal-stack release replay and exact native/wire work. No PGO or
transport/policy sweep. Report whole native CPU/wall/RSS and search wall, startup,
outer close/drain and idle behavior; logical stats cannot price the fourth core.
Cold bounded counters should distinguish eligible/submitted/busy, demand-ready/
late/local, early-no-demand, discarded completions and terminal failures. After
clean drain, submitted=completed=used+discarded with max_outstanding1; report eligible, admitted and busy-skipped attempts separately. Report both
ready-used/admitted-demand and ready-used/eligible-attempt denominators, with
no-demand admitted jobs separate; free-slot admission selects a timing-dependent
subset, not all eligible observer frames.
Worker counters are local and exposed only on park/close. If optional sparse
clocks are added, price them and keep their uncertainty explicit. A ready-only
hit needs complete remote computation/delivery before demand; the sampled local
minima cannot predict that event or account for admission lost while busy.

Source anchors: `evaluator.rs` Node::child, ensure_influence_for_search and FULL
activation/finish paths; `ordinary.rs` visit_ordinary_impl's two ensure sites and
actual MAIN child/scout branch; `engine.rs` with_full_activation_cleanup,
map_host and geometry permission; `session.rs` go_live; `influence/coherent.rs`
owned pure producer. The saved generic paired diagnostic, not c242 attribution,
is the only timing context used here. The next decision is whether this bounded
protocol is worth one discriminator; no implementation or measurement is approved
by this note.

The independent [adviser challenge](/home/legolas/agent-memos/former-imp2-lead-actual-child-map-challenge-20261101.md)
reinforces these fixed choices. Its joint-bin read found35 higher/same/lower
post-child-lead versus map buckets300/4641/762 and08 counts658/194/1; equal
buckets do not establish readiness. Even99%-complete remote work saves zero
at a missed ready-only demand. No new census or rich timing observer is selected.

The prototype prices its channels, per-ticket Arc operations, owner metadata
atomics, explicit done publication/acquisition,128B installation and checked
statistics. These are choices of this particular protocol, not a lower bound on
map-overlap costs. Production lifecycle waits have no engine wall-time abort: they
use real completion/terminal predicates, with only external supervision bounding
a stalled process. Test-only latches may use assertion deadlines.
