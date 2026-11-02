# Parent source review: direct guarded BMI1 pointer

Reviewed50c81ffa, source only. The exact v1-to-direct delta is limited to
influence.rs and influence/coherent.rs; all77 compiler-input identities match
the manifest, and the21 test-source controls are unchanged. Source file counts
are not candidate numbers. Frozen v1/39fc and baseline75 remain preserved.

The field is an encapsulated unsafe function pointer. Production installation
requires exact bmi1 request plus actual capability detection; the test factory
also clamps synthetic availability to hardware. No other unchecked factory,
public pointer field or Default exists. Clones copy an admitted pointer and
host conversion moves the evaluator. Safe build invokes that pointer inside
one documented unsafe block. The generic safe function can coerce to this
pointer type; the BMI1 entry is visible only to its parent for direct selection.
There is no public unsafe API or new CPU-feature lifetime assumption.

No source-level safety/semantic blocker found. The numerical body, helper tail,
selector, map authority, charges, worker/cache graph and test sources retain
v1 behavior. This is pre-timing removal of an observed extra call/return, not
a measured rescue or arithmetic/ISA retune. Actual cold direct-address and
indirect-call lowering, absence of a new return copy and numeric checks remain
UNRUN. Source typing alone is not evidence the machine-level call was removed.

Imp3 all-CPU build/native/compiler hold remains active; no new admission clock,
compiler, import check or engine timing is authorized before explicit resource
release and parent frozen-stage activation. Direct compiler admission is next
priority; v1 timing is unselected.
