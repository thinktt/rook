#!/usr/bin/env python3
"""Rebuild a trusted archived browser comparison into a fresh Cargo target.

Run on the measurement machine with the recorded compiler on PATH. Read
the frozen source in place, including the original path used by Cargo.
The only inputs supported are the ordinary SIMD build and its standard
profile-use variant. No engine or training workload is run.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def require(ok, message):
    if not ok:
        raise ValueError(message)


def check_sources(root, files):
    for name, expected in files.items():
        file = root / name
        require(file.resolve().is_relative_to(root), f"untrusted path {file}")
        require(sha(file) == expected, f"source mismatch {file}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("build", type=Path, help="trusted measured build directory")
    parser.add_argument("output", type=Path, help="new, empty output path")
    parser.add_argument("--diagnostic", action="store_true",
                        help="also build a diagnostic from the untrained control")
    args = parser.parse_args()
    image = args.build.resolve()
    out = args.output.resolve()
    info = read(image / "build.json")
    require(info["complete"] and not info.get("bootstrap") and not info.get("postlink"),
            "unsupported build")
    root = Path(info["source"]).resolve() if "parentHash" in info else image
    parent = read(root / "build.json")
    expected = info["artifacts"]["rook.wasm"]["sha256"]
    require(expected == sha(image / "rook.wasm"), "archived artifact mismatch")
    require(parent["complete"] and info["files"] == parent["files"], "source lineage mismatch")
    if image != root:
        require(info["parentHash"] == sha(root / "rook.wasm"), "parent mismatch")
    for source in {image, root}:
        check_sources(source, info["files"])
    compiler = subprocess.check_output([os.getenv("RUSTC", "rustc"), "-vV"], text=True)
    require(compiler == info["rustc"], "wrong compiler")
    flags = info["flags"]
    require(info["lto"] == "fat" and flags[0].startswith("--sysroot=/")
            and flags[2].startswith("linker=/"), "unexpected toolchain settings")
    require(flags[1:8] == [
        "-C", flags[2], "-C", "link-arg=-zstack-size=8388608",
        "-C", "target-feature=+simd128,+bulk-memory",
        f"--remap-path-prefix={root}=/rook-build",
    ], "unexpected code generation settings or source path")
    profile = None
    if len(flags) > 8:
        require(not args.diagnostic, "use the untrained control for diagnostic builds")
        require(flags[8].startswith("-Cprofile-use=/") and flags[9:] == [
            "-Cllvm-args=--disable-vp", "-Cllvm-args=--pgo-instr-memop=false",
            "-Cllvm-args=-pgo-warn-missing-function",
        ], "unsupported additional flags")
        profile = Path(flags[8].split("=", 1)[1])
        v = read(image / "verified.json")
        require(v["complete"] and v["images"] == 54 and
                v["profdata"] == sha(profile) == sha(image / "wasm.profdata"),
                "profile mismatch")
    cmd = ["cargo", "build", "--offline", "--locked", "--release",
           "--target", "wasm32-unknown-unknown", "--manifest-path"]
    require(cmd == info["command"], "unexpected build command")
    out.mkdir()
    env = dict(os.environ, CARGO_TARGET_DIR=str(out / "target"),
               CARGO_ENCODED_RUSTFLAGS="\x1f".join(flags), CARGO_PROFILE_RELEASE_LTO="fat")
    for key in ("RUSTFLAGS", "RUSTC_BOOTSTRAP", "RUSTC_WRAPPER", "RUSTC_WORKSPACE_WRAPPER"):
        env.pop(key, None)
    artifacts = {}
    for crate, name in [("rook-wasm", "rook.wasm"), ("rook-diag-wasm", "rook-diag.wasm")]:
        if crate == "rook-diag-wasm" and not args.diagnostic:
            continue
        log = out / (crate + ".log")
        with log.open("xb") as writer:
            subprocess.run(cmd + [f"crates/{crate}/Cargo.toml"], cwd=root, env=env,
                           stdout=writer, stderr=writer, check=True)
        require(not re.search("mismatch|no profile data|stale|invalid profile",
                              log.read_text(), re.I), f"check {log}")
        binary = out / "target/wasm32-unknown-unknown/release" / (crate.replace("-", "_") + ".wasm")
        shutil.copyfile(binary, out / name)
        artifacts[name] = dict(sha256=sha(out / name), bytes=binary.stat().st_size)
    check_sources(root, info["files"])
    if profile:
        require(sha(profile) == v["profdata"], "profile changed during build")
    same = artifacts["rook.wasm"]["sha256"] == expected
    report = dict(source=str(image), origin=str(root), command=cmd, original=expected,
                  sha256=artifacts["rook.wasm"]["sha256"], same=same, artifacts=artifacts,
                  compiler=compiler, flags=flags, manifest=sha(image / "build.json"))
    (out / "result.json").write_text(json.dumps(report, indent=2) + "\n")
    require(same, "rebuild differs from the measured module")
    print(image.name, expected, "identical")


if __name__ == "__main__":
    main()
