#!/usr/bin/env python3
"""Build the ordinary and diagnostic WASM modules with locked dependencies."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--output', type=Path, default=ROOT/'dist')
p.add_argument('--target-dir', type=Path, default=ROOT/'target/wasm')
p.add_argument('--sysroot', type=Path, help='optional alternate Rust sysroot containing the WASM standard library')
p.add_argument('--linker', help='optional wasm-ld path')
a = p.parse_args()
a.output.mkdir(parents=True, exist_ok=True)
flags = ['-C', 'link-arg=-zstack-size=8388608']
if a.sysroot: flags += ['--sysroot='+str(a.sysroot.resolve())]
if a.linker: flags += ['-C', 'linker='+a.linker]
env = dict(os.environ, CARGO_ENCODED_RUSTFLAGS='\x1f'.join(flags))
env.pop('RUSTFLAGS', None)
if hasattr(os, 'sched_setaffinity'):
    housekeeping = set(range(6)) | set(range(8, 14))
    available = os.sched_getaffinity(0) & housekeeping
    if available:
        os.sched_setaffinity(0, available)
records = []
for crate, artifact in [('rook-wasm', 'rook.wasm'), ('rook-diag-wasm', 'rook-diag.wasm')]:
    manifest = ROOT/'crates'/crate/'Cargo.toml'
    command = ['cargo', 'build', '--offline', '--locked', '--release', '--manifest-path', str(manifest), '--target', 'wasm32-unknown-unknown', '--target-dir', str(a.target_dir.resolve())]
    subprocess.run(command, env=env, check=True)
    source = a.target_dir/'wasm32-unknown-unknown/release'/(crate.replace('-', '_')+'.wasm')
    target = a.output/artifact
    shutil.copyfile(source, target)
    records.append(dict(file=target.name, bytes=target.stat().st_size, sha256=hashlib.sha256(target.read_bytes()).hexdigest()))
for name in ('rook-test.html', 'rook.js', 'rook-worker.js'):
    target = a.output/name
    shutil.copyfile(ROOT/'wasm'/name, target)
    records.append(dict(file=name, bytes=target.stat().st_size, sha256=hashlib.sha256(target.read_bytes()).hexdigest()))
(a.output/'wasm-build.json').write_text(json.dumps(dict(rustc=subprocess.check_output(['rustc', '-vV'], text=True), flags=flags, artifacts=records), indent=2)+'\n')
