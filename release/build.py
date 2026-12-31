#!/usr/bin/env python3
"""Run the same pinned builder locally and in GitHub Actions."""
import argparse
import json
import os
import re
import shutil
from pathlib import Path
import subprocess
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def build_distribution(a, command):
    qualification = json.loads((ROOT/'release/qualification.json').read_text())
    commit = qualification['nativeSourceCommit']
    if not re.fullmatch(r'[0-9a-f]{40}', commit):
        raise ValueError('nativeSourceCommit must be a full Git commit ID')
    paths = ['Cargo.toml', 'Cargo.lock', 'src', 'diagnostic',
             'build/release.json', 'build/profiles']
    with tempfile.TemporaryDirectory(prefix='rook-qualified-native-') as directory:
        workspace = Path(directory)
        source = workspace/'source'
        source.mkdir()
        archive = workspace/'native.tar'
        with archive.open('wb') as stream:
            subprocess.run(['git', 'archive', commit, '--', *paths], cwd=ROOT,
                           stdout=stream, check=True)
        with tarfile.open(archive) as stream:
            stream.extractall(source, filter='data')
        subprocess.run([*command, '--mount', f'type=bind,src={source},dst=/native-source,readonly',
                        a.image, '--source', '/native-source', '--wasm-source', '/source'],
                       check=True)
    dist = a.dist.absolute()
    dist.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.rook-dist-', dir=dist.parent) as directory:
        staged = Path(directory)/'dist'
        subprocess.run(['python3', str(ROOT/'release/package.py'), '--build-output', str(a.output.resolve()),
                        '--output', str(staged), '--require-wasm'], check=True)
        if dist.exists():
            shutil.rmtree(dist)
        staged.rename(dist)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', required=True, type=Path)
    p.add_argument('--docker', default='docker')
    p.add_argument('--image', help='override the builder image tag')
    p.add_argument('--skip-image-build', action='store_true')
    p.add_argument('--campaign', action='store_true',
                   help='build and verify the optimized native and Wasm campaign artifacts')
    p.add_argument('--variant', choices=['all', 'glibc', 'glibc-static'], default='all')
    p.add_argument('--mode', choices=['release', 'generate', 'plain'], default='release')
    p.add_argument('--profiles-out', type=Path)
    p.add_argument('--distribution', action='store_true', help='build the checked native and browser distribution')
    p.add_argument('--dist', type=Path, default=ROOT/'dist', help='distribution directory (root dist is replaced after verification)')
    p.add_argument('--cidfile', type=Path, help='optional container ID file for external supervision')
    a = p.parse_args()
    out = a.output.resolve()
    if out.exists():
        p.error('output must be a fresh external directory')
    if a.campaign and (a.distribution or a.mode != 'release' or a.variant != 'all' or a.profiles_out):
        p.error('--campaign builds the optimized pair for qualification and cannot use legacy build options')
    if a.distribution:
        if a.variant != 'all' or a.mode != 'release':
            p.error('--distribution requires both qualified native variants')
        if (a.dist.is_symlink() or out.is_relative_to(a.dist.resolve())
                or (a.dist.exists() and (a.dist.absolute() != ROOT/'dist' or not a.dist.is_dir()))):
            p.error('use a fresh --dist directory or the repository root dist')
    builder = 'campaign-builder' if a.campaign else 'linux-builder'
    if a.image is None:
        a.image = 'rook-campaign-builder:local' if a.campaign else 'rook-release-builder:local'
    if not a.skip_image_build:
        subprocess.run([a.docker, 'build', '--platform', 'linux/amd64', '-t', a.image,
                        str(ROOT/'build'/builder)], check=True)
    out.mkdir(parents=True)
    command = [a.docker, 'run', '--rm', '--platform', 'linux/amd64', '--network', 'none',
               '--read-only', '--user', f'{os.getuid()}:{os.getgid()}',
               '--tmpfs', '/home:exec,mode=1777', '--tmpfs', '/build:exec,mode=1777',
               '--tmpfs', '/tmp:exec,mode=1777',
               '--mount', f'type=bind,src={ROOT},dst=/source,readonly',
               '--mount', f'type=bind,src={out},dst=/out']
    if a.cidfile:
        command += ['--cidfile', str(a.cidfile.resolve())]
    if a.campaign:
        subprocess.run([*command, a.image], check=True)
        return
    if a.distribution:
        build_distribution(a, command)
        return
    if a.mode == 'generate':
        if not a.profiles_out or a.profiles_out.exists():
            p.error('generate requires a fresh --profiles-out directory')
        raw = a.profiles_out.resolve()
        raw.mkdir(parents=True)
        command += ['--mount', f'type=bind,src={raw},dst=/profiles-out']
    command += [a.image, '--variant', a.variant, '--mode', a.mode]
    subprocess.run(command, check=True)


if __name__ == '__main__':
    main()
