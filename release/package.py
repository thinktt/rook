#!/usr/bin/env python3
"""Verify locally qualified bytes, then prepare assets for a version tag."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def wasm_assets(directory):
    names = {'rook.wasm', 'rook-diag.wasm', 'rook.js', 'rook-worker.js', 'rook-test.html'}
    receipt = directory/'wasm-build.json'
    records = json.loads(receipt.read_text())['artifacts']
    if {record['file'] for record in records} != names or len(records) != len(names):
        raise ValueError('WASM receipt does not cover the complete browser distribution')
    for record in records:
        asset = directory/record['file']
        if asset.stat().st_size != record['bytes'] or sha(asset) != record['sha256']:
            raise ValueError('WASM asset mismatch: '+asset.name)
    return [(directory/name, name) for name in sorted(names | {receipt.name})]


def validate_version(version):
    if not re.fullmatch(r'v[0-9]+\.[0-9]+\.[0-9]+(?:-[0-9A-Za-z.-]+)?', version):
        raise ValueError('release tag must be vMAJOR.MINOR.PATCH with optional prerelease')


def read_qualification(manifest_path):
    manifest = json.loads(manifest_path.read_text())
    if manifest['schema'] != 'rook-artifact-qualification-v1' or manifest['status'] != 'qualified-locally':
        raise ValueError('manifest is not locally qualified')
    recipe = json.loads((ROOT/'build/release.json').read_text())
    expected = {v+'/'+p for v in recipe['variants'] for p in ['rook', 'rook-diag']}
    declared = [item['path'] for item in manifest['artifacts']]
    if set(declared) != expected or len(declared) != len(expected):
        raise ValueError('qualification manifest does not cover the complete build')
    return manifest


def prepare(build, manifest_path, version, output, require_wasm=False):
    if version is not None:
        validate_version(version)
    manifest = read_qualification(manifest_path)
    checked, receipts = [], {}
    for item in manifest['artifacts']:
        relative = Path(item['path'])
        if relative.is_absolute() or '..' in relative.parts or len(relative.parts) != 2:
            raise ValueError('invalid artifact path')
        path = build/relative
        variant, program = relative.parts
        if variant not in receipts:
            receipts[variant] = json.loads((build/variant/'build.json').read_text())
        record = receipts[variant]
        if record['mode'] != 'release' or record['sourceGraphSha256'] != manifest['sourceGraphSha256']:
            raise ValueError('build provenance does not match qualification')
        if sha(path) != item['sha256'] or path.stat().st_size != item['bytes']:
            raise ValueError('qualified artifact mismatch: '+str(relative))
        if record['artifacts'][program]['sha256'] != item['sha256']:
            raise ValueError('build receipt mismatch: '+str(relative))
        if record['artifacts'][program]['debugInformationRetained'] is not True:
            raise ValueError('debug information was not retained')
        checked.append((path, native_name(item, version)))
    if require_wasm:
        checked.extend(wasm_assets(build/'wasm'))
    source_commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    source_dirty = bool(subprocess.check_output(['git', 'status', '--porcelain'], cwd=ROOT, text=True).strip())
    record = dict(sourceCommit=source_commit, sourceDirty=source_dirty,
        nativeSourceCommit=manifest.get('nativeSourceCommit') if require_wasm else source_commit,
        qualificationManifest=manifest, buildReceipts=receipts)
    if version is not None:
        record['version'] = version
    return write_assets(checked, output, record)


def native_name(item, version):
    template = item['releaseName']
    name = (template.replace('-{version}', '') if version is None
            else template.format(version=version[1:]))
    if Path(name).name != name or not name or name.startswith('.') or '{' in name or '}' in name:
        raise ValueError('invalid native asset name')
    return name


def checksums(paths):
    return ''.join(sha(p)+'  '+p.name+'\n' for p in sorted(paths))


def write_assets(checked, output, record):
    if not checked or len({n for _, n in checked}) != len(checked):
        raise ValueError('empty or duplicate assets')
    if output.exists():
        raise ValueError('asset output must be fresh')
    output.mkdir(parents=True)
    for source, name in checked:
        shutil.copyfile(source, output/name)
        if source.name in ('rook', 'rook-diag') or source.stat().st_mode & 0o111:
            (output/name).chmod(0o755)
    receipt = 'release.json' if 'version' in record else 'distribution.json'
    (output/receipt).write_text(json.dumps(record, indent=2, sort_keys=True)+'\n')
    paths = sorted(p for p in output.iterdir() if p.is_file())
    (output/'SHA256SUMS').write_text(checksums(paths))
    return [p.name for p in paths]+['SHA256SUMS']


def stage(dist, manifest_path, version, output):
    validate_version(version)
    manifest = read_qualification(manifest_path)
    receipt = dist/'distribution.json'
    record = json.loads(receipt.read_text())
    if record['qualificationManifest'] != manifest or record['nativeSourceCommit'] != manifest['nativeSourceCommit']:
        raise ValueError('distribution qualification does not match release manifest')
    checked = wasm_assets(dist)
    for item in manifest['artifacts']:
        source = dist/native_name(item, None)
        if source.stat().st_size != item['bytes'] or sha(source) != item['sha256']:
            raise ValueError('qualified artifact mismatch: '+source.name)
        checked.append((source, native_name(item, version)))
    if (dist/'SHA256SUMS').read_text() != checksums([receipt, *(source for source, _ in checked)]):
        raise ValueError('distribution checksum mismatch')
    return write_assets(checked, output, dict(record, version=version))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sources = p.add_mutually_exclusive_group(required=True)
    sources.add_argument('--build-output', type=Path)
    sources.add_argument('--dist', type=Path, help='checked distribution to stage for a release')
    p.add_argument('--manifest', type=Path, default=ROOT/'release/qualification.json')
    p.add_argument('--version', help='version tag for the staged asset filenames')
    p.add_argument('--output', required=True, type=Path)
    p.add_argument('--require-wasm', action='store_true')
    a = p.parse_args()
    if a.dist:
        if not a.version:
            p.error('--dist requires --version')
        names = stage(a.dist, a.manifest, a.version, a.output)
    else:
        names = prepare(a.build_output, a.manifest, a.version, a.output, a.require_wasm)
    print(json.dumps(names))


if __name__ == '__main__':
    main()
