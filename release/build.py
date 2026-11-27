#!/usr/bin/env python3
"""Run the same pinned builder locally and in GitHub Actions."""
import argparse
import json
import os
import re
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
    subprocess.run(['python3', str(ROOT/'release/package.py'), '--build-output', str(a.output.resolve()),
                    '--version', a.version, '--output', str(a.dist.resolve()), '--require-wasm'],
                   check=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', required=True, type=Path)
    p.add_argument('--docker', default='docker')
    p.add_argument('--image', default='rook-release-builder:local')
    p.add_argument('--skip-image-build', action='store_true')
    p.add_argument('--variant', choices=['all', 'glibc', 'glibc-static'], default='all')
    p.add_argument('--mode', choices=['release', 'generate', 'plain'], default='release')
    p.add_argument('--profiles-out', type=Path)
    p.add_argument('--version', help='build the complete distribution for this vMAJOR.MINOR.PATCH tag')
    p.add_argument('--dist', type=Path, default=ROOT/'dist', help='fresh release asset directory')
    p.add_argument('--cidfile', type=Path, help='optional container ID file for external supervision')
    a = p.parse_args()
    out = a.output.resolve()
    if out.exists():
        p.error('output must be a fresh external directory')
    if a.version:
        if a.variant != 'all' or a.mode != 'release':
            p.error('--version requires both qualified native variants')
        if not re.fullmatch(r'v[0-9]+\.[0-9]+\.[0-9]+(?:-[0-9A-Za-z.-]+)?', a.version):
            p.error('release tag must be vMAJOR.MINOR.PATCH with optional prerelease')
        if a.dist.exists() or a.dist.resolve() == out:
            p.error('release asset output must be a separate fresh directory')
    if not a.skip_image_build:
        subprocess.run([a.docker, 'build', '--platform', 'linux/amd64', '-t', a.image,
                        str(ROOT/'build/linux-builder')], check=True)
    out.mkdir(parents=True)
    command = [a.docker, 'run', '--rm', '--platform', 'linux/amd64', '--network', 'none',
               '--read-only', '--user', f'{os.getuid()}:{os.getgid()}',
               '--tmpfs', '/home:exec,mode=1777', '--tmpfs', '/build:exec,mode=1777',
               '--tmpfs', '/tmp:exec,mode=1777',
               '--mount', f'type=bind,src={ROOT},dst=/source,readonly',
               '--mount', f'type=bind,src={out},dst=/out']
    if a.cidfile:
        command += ['--cidfile', str(a.cidfile.resolve())]
    if a.version:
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
