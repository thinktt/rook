# Workspace storage compaction — 2026-10-29

Toby requested less disk usage while preserving reproduction materials and end
results. This is archival cleanup, not resumed engine research.

Only Cargo `target/` trees under the external `workspaces/` directory are moved
into cold storage. Source, manifests, scripts, reports, profiles and raw evidence
outside those build directories remain at their existing paths. Separately
retained winning images and profiles are unchanged. Some exact test executables
and intermediate build files cited by historical receipts are now archived;
this is not a claim that their old absolute paths remain immediately readable.

The build products are retained in one compressed archive rather than discarded,
because existing receipts can bind their exact bytes. Every archived entry is
checked against the pre-compaction inventory before expanded copies are removed.
Every remaining workspace entry is checked afterward for unchanged contents,
permissions and symlink targets. The manifests, procedure and full receipt live
outside Git at:

`/home/legolas/rook2-experiments/workspace-compaction-20261029-01/`

See [storage receipt](storage.json) for exact counts, sizes and archive SHA256.
The earlier cleanup receipt describes the preceding intact-snapshot state; this
record explicitly supersedes its immediate on-disk availability for `target/`
contents. No historical receipt or original manifest is rewritten.

## Space result

The workspace occupied 11.28 GiB before cleanup. It now occupies 3.91 GiB,
plus 1.93 GiB for the archive and verification records: approximately 5.84 GiB
combined, saving 5.44 GiB (48%). The separate earlier cleanup archive is unchanged.
116 build trees / 13,859 entries were archived; 407,559 retained entries passed
unchanged-content verification. The leader's 69 source inputs, 37 protected
predecessor artifacts and current c242/1a81 binary/profile match recorded hashes.
No engine builds, tests or benchmark runs were performed.

## Restore an exact build tree

Verify `build-products.tar.zst` against the SHA256 in `storage.json` first. To
restore all archived build trees to their original paths:

```sh
tar --zstd -xf /home/legolas/rook2-experiments/workspace-compaction-20261029-01/build-products.tar.zst \
  -C /home/legolas/rook2-experiments/workspaces
```

To restore only one tree, append its exact relative path from `archivedTrees` in
the receipt, for example `single-owner-20261028-01/target`. Use a fresh empty
staging directory instead of the original workspace if it has been modified
since cleanup; do not overwrite new work. Restoring files is not authorization
to execute old experiments. Source-based reproduction can instead rebuild the
needed targets using the recorded recipe, inputs and toolchain.

The archive is deliberately outside Git. Retain it with its manifest/receipt
when transferring this machine's evidence to a successor.
