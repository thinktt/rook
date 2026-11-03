# Owner sampler: 10ms Rust smoke

The single retained Rust `panic=abort` life passed with native and joined-controller exits 0. It completed in 0.439s within the original 60s adapter main-entry clock; imports precede that clock. No retry, rebuild, C repeat or separate auditor ran.

All 29 delivered samples were recorded and dumped; 28 mapped to the main ELF. Structural and clean checks passed, with zero error bits, overruns, overflow, wrong TID or clock failures. The owner and joined helper reported distinct, enabled 8,192-byte alternate stacks on CPU14, and normal completion succeeded.

All three recorded PID/TIDs were absent afterward; H8 and 240 housekeeping entries were restored, with nine retained identities unchanged. [results.json](results.json) binds raw result `2696f630`, actual joined observation `08e053ed`, setup `cf348316` and retained runtime/handler/build proof.

This supports initialization and normal-exit compatibility only. It makes no unwinding, stack-overflow recovery, engine, attribution-precision or overhead claim. Memory was unrecorded.
