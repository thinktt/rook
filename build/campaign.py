#!/usr/bin/env python3
"""Build the campaign engines in the release container and verify their bytes."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
PROFILES = ROOT / "build/profiles"
# Cargo's package IDs and native debug information include the source path.
# Keep the measured paths inside the container, independent of its host mounts.
BUILD_ROOT = Path("/home/legolas/rook2-experiments/astra-1229")
NATIVE_SOURCE = BUILD_ROOT / "p355"
WASM_SOURCE = BUILD_ROOT / "browser/builds/w1100"
IDENTITIES = {
    "rook2": "bcecb7fe059eac178759a1c0821b9e8b7b7a4b56f3b11f797dea6068d308fd42",
    "rook.wasm": "44dbaf6951d2d9d5981861553fbf6194db4ab6d879b1a54d71729c7f01d88d34",
}
PROFILE_HASHES = {
    "native": "c3e9a594c7ae970d0f3d444496abbee342535a244f838f04efda88d60d571532",
    "wasm": "176fc0d821848351e8aea2a47b8a44ebbb92d990e4dbbfbdfee964c4244588d7",
}


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def stage_sources():
    pins = dict(line.split("  ", 1)[::-1]
                for line in (PROFILES / "campaign-sources.sha256").read_text().splitlines())
    expected = {name for name in pins if name.startswith("src/")}
    actual = {path.relative_to(ROOT).as_posix() for path in (ROOT / "src").rglob("*") if path.is_file()}
    if expected != actual:
        raise SystemExit("source files differ from the campaign training inputs")
    for name, digest in pins.items():
        path = ROOT / name
        if not path.is_file() or sha256(path) != digest:
            raise SystemExit(f"source differs from the campaign training inputs: {name}")

    for source in (NATIVE_SOURCE, WASM_SOURCE):
        source.mkdir(parents=True)
        for name in pins:
            if source == NATIVE_SOURCE and name.startswith("crates/"):
                continue
            dest = source / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, dest)


def build(kind, source, env, work):
    profile_text = PROFILES / f"campaign-{kind}.proftext"
    if sha256(profile_text) != PROFILE_HASHES[kind]:
        raise SystemExit(f"{kind} profile checksum differs from the campaign input")
    profile = work / f"{kind}.profdata"
    subprocess.run(["llvm-profdata-22", "merge", str(profile_text), "-o", str(profile)], env=env, check=True)
    if kind == "native":
        target = "x86_64-unknown-linux-gnu"
        flags = ["-C", "target-cpu=x86-64", "-C", f"profile-use={profile}", "-C",
                 "llvm-args=-pgo-warn-missing-function -enable-ext-tsp-block-placement=true "
                 "-ext-tsp-apply-without-profile=false"]
        selection = ["--bin", "rook2"]
        original, name = "rook2", "rook2"
    else:
        target = "wasm32-unknown-unknown"
        linker = shutil.which("wasm-ld-22", path=env["PATH"])
        if linker is None:
            raise SystemExit("wasm-ld-22 is required for WebAssembly")
        flags = ["-C", f"linker={linker}", "-C", "link-arg=-zstack-size=8388608",
                 "-C", "target-feature=+simd128,+bulk-memory", f"--remap-path-prefix={source}=/rook-build",
                 f"-Cprofile-use={profile}", "-Cllvm-args=--disable-vp",
                 "-Cllvm-args=--pgo-instr-memop=false", "-Cllvm-args=-pgo-warn-missing-function"]
        selection = ["--manifest-path", "crates/rook-wasm/Cargo.toml"]
        original, name = "rook_wasm.wasm", "rook.wasm"
    build_env = dict(env, CARGO_ENCODED_RUSTFLAGS="\x1f".join(flags))
    if kind == "wasm":
        build_env["CARGO_PROFILE_RELEASE_LTO"] = "fat"
    target_dir = work / kind
    result = subprocess.run(
        ["cargo", "build", "--offline", "--locked", "--release", "--target", target,
         "--target-dir", str(target_dir), *selection],
        cwd=source, env=build_env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
    )
    print(result.stdout, end="", flush=True)
    if result.returncode or any(word in result.stdout.lower() for word in (
        "mismatch", "no profile data available for function", "stale profile",
        "invalid profile", "control flow change",
    )):
        raise SystemExit(f"{kind} build failed or rejected its training profile")

    binary = target_dir / target / "release" / original
    digest = sha256(binary)
    if digest != IDENTITIES[name]:
        raise SystemExit(f"{name} differs from the benchmark binary: {digest}")
    print(f"{digest}  {name}", flush=True)
    return binary, name, dict(sha256=digest, bytes=binary.stat().st_size, target=target,
                             source_profile_sha256=PROFILE_HASHES[kind], flags=flags)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("/out"))
    args = parser.parse_args()
    out = args.output
    if not out.is_dir() or any(out.iterdir()):
        parser.error("output must be an existing empty directory")
    work = Path("/build/campaign")
    work.mkdir()
    env = dict(PATH="/usr/bin:/bin", HOME="/home/legolas", CARGO_HOME=str(work / "cargo"),
               LANG="C.UTF-8", LC_ALL="C.UTF-8", TZ="UTC", TMPDIR="/tmp")
    toolchain = os.environ.get("ROOK_CAMPAIGN_TOOLCHAIN")
    if toolchain:
        # An extracted copy of the same Debian packages can be mounted here
        # when testing the builder in a local mount namespace.
        env["PATH"] = f"{toolchain}/bin:" + env["PATH"]
        env["LD_LIBRARY_PATH"] = f"{toolchain}/lib/x86_64-linux-gnu"
    compiler = subprocess.check_output(["rustc", "-vV"], env=env, text=True)
    if not {"release: 1.99.1", "commit-hash: 58cf8f9c35b355199727627d07ae34a4e2846d67",
            "LLVM version: 22.1.8"}.issubset(compiler.splitlines()):
        raise SystemExit("use the pinned campaign Rust and LLVM toolchain")
    stage_sources()
    artifacts = [build("native", NATIVE_SOURCE, env, work), build("wasm", WASM_SOURCE, env, work)]
    worker = ROOT / "wasm/rook-worker.js"
    artifacts.append((worker, worker.name, dict(sha256=sha256(worker), bytes=worker.stat().st_size)))
    for binary, name, _ in artifacts:
        shutil.copy2(binary, out / name)
    receipt = dict(compiler=compiler, artifacts={name: record for _, name, record in artifacts})
    (out / "campaign-build.json").write_text(json.dumps(receipt, indent=2) + "\n")
    (out / "SHA256SUMS").write_text("".join(
        f"{sha256(path)}  {path.name}\n" for path in sorted(out.iterdir())
    ))


if __name__ == "__main__":
    main()
