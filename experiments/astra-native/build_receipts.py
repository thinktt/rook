#!/usr/bin/python3
"""Check CPU and PGO flags in the archived release compiler invocations."""
from pathlib import Path
import json
import shlex
import sys


def require(value, detail):
    if not value:
        raise ValueError(detail)


def check_log(text, cpu, profile, binary):
    observed = []
    for line in text.splitlines():
        command = line.strip()
        if not command.startswith('Running `rustc --crate-name '):
            continue
        require(command.endswith('`'), command)
        argv = shlex.split(command[len('Running `'):-1])
        crate = argv[2]
        if crate not in ('rook2', 'rook2_diag'):
            continue
        observed.append((crate, argv[argv.index('--crate-type') + 1]))
        require(argv.count('--target') == 1 and
                argv[argv.index('--target') + 1] == 'x86_64-unknown-linux-gnu', command)
        args = [argv[i + 1] for i, arg in enumerate(argv) if arg == '-C']
        require(not any(arg.startswith('-C') and arg != '-C' for arg in argv), command)
        require([x for x in args if x.startswith('target-')] == ['target-cpu=' + cpu], command)
        require([x for x in args if x.startswith('profile-')] == profile, command)
        require('opt-level=3' in args and 'codegen-units=1' in args, command)
        expected = []
        if profile and profile[0].startswith('profile-use='):
            expected = ['llvm-args=-pgo-warn-missing-function -enable-ext-tsp-block-placement=true'
                        ' -ext-tsp-apply-without-profile=false']
        require([x for x in args if x.startswith('llvm-args=')] == expected, command)
    require(observed == [('rook2', 'lib'), (binary, 'bin')], observed)


def check(native, training, mandatory, original_training):
    plan = json.loads((mandatory / 'plan.json').read_bytes())
    flags = plan['environment']['CARGO_ENCODED_RUSTFLAGS']
    cpu = flags.split('=')[-1]
    require(cpu in ('x86-64', 'x86-64-v3') and flags == '-C\x1ftarget-cpu=' + cpu, flags)
    require((native / 'compiler').read_bytes() == (training / 'compiler').read_bytes()
            == (mandatory / 'compiler.stdout').read_bytes(), 'compiler versions differ')
    check_log((training / 'log').read_text(), cpu,
              ['profile-generate=' + str(original_training / 'raw')], 'rook2')
    check_log((native / 'log').read_text(), cpu,
              ['profile-use=' + str(original_training / 'train.profdata')], 'rook2')
    check_log((mandatory / 'build.stderr').read_text(), cpu, [], 'rook2_diag')
    return cpu


if __name__ == '__main__':
    root = Path(sys.argv[1])
    manifest = json.loads((root / 'manifest.json').read_bytes())
    label = manifest['label']
    require(label.startswith('p'), label)
    original = Path(manifest['raw_root']) / ('gen' + label[1:])
    cpu = check(root / 'native', root / 'training', root / 'mandatory', original)
    require(cpu == manifest.get('minimum_cpu', 'x86-64'), 'manifest CPU mismatch')
    print(f'Checked six {cpu} rustc invocations for {label}')
