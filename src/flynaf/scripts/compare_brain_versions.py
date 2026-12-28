import argparse
import json
import os
import subprocess
import sys
import uuid
from contextlib import contextmanager

from flynaf import config, provenance
from flynaf.scripts import brain_fingerprint

COMPARED = ('weights', 'settle_frames', 'spikes', 'membranes', 'total_spikes')
STDERR_TAIL_CHARS = 2000


def differences(first: dict, second: dict) -> list:
    return [name for name in COMPARED if first[name] != second[name]]


def verdict(this: dict, reference: dict, another_seed: dict) -> dict:
    changed = differences(this, reference)
    noticed = differences(this, another_seed)
    return {
        'identical_to_reference': not changed,
        'differs_in': changed,
        'another_seed_differs_in': noticed,
        'conclusive': bool(noticed),
    }


def _git(*arguments: str) -> str:
    finished = subprocess.run(
        ['git', *arguments], cwd=config.PROJECT_ROOT, capture_output=True, text=True, check=True,
    )
    return finished.stdout.strip()


@contextmanager
def checkout_beside_this_one(commit: str):
    folder = os.path.join(os.path.dirname(config.PROJECT_ROOT), f'.flynaf-{commit[:12]}-{uuid.uuid4().hex[:6]}')
    _git('worktree', 'add', '--detach', folder, commit)
    try:
        yield folder
    finally:
        _git('worktree', 'remove', '--force', folder)


def measured(source: str, trace: str, seed: int, frames: int | None) -> dict:
    command = [sys.executable, '-I', brain_fingerprint.__file__, source, '--trace', trace, '--seed', str(seed)]
    if frames is not None:
        command += ['--frames', str(frames)]
    finished = subprocess.run(command, capture_output=True, text=True)
    if finished.returncode != 0:
        raise RuntimeError(f'the fingerprint of {source} failed:\n{finished.stderr[-STDERR_TAIL_CHARS:]}')
    return json.loads(finished.stdout.strip().splitlines()[-1])


def summary(result: dict) -> str:
    reference = result['reference']
    lines = [
        f"this checkout against {reference['ref']} ({reference['commit'][:7]}), seed {result['seed']}, "
        f"{result['this_checkout']['frames']} recorded frames",
        f"  built with {result['this_checkout']['built_with']} and {reference['built_with']}",
        f"  spikes {result['this_checkout']['total_spikes']} and {reference['total_spikes']}",
        f"  differs in: {', '.join(result['differs_in']) or 'nothing'}",
        f"  seed {result['seed'] + 1} differs in: {', '.join(result['another_seed_differs_in']) or 'nothing'}",
    ]
    if not result['conclusive']:
        lines.append('  inconclusive, another seed gave the same digests')
    return '\n'.join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(
        description='Check that the FlyWire network of this checkout spikes as the one of another commit does.',
    )
    parser.add_argument('--against', default='main', help='the git commit, branch or tag to compare with')
    parser.add_argument('--trace', required=True, help='a recorded night whose input both networks get')
    parser.add_argument('--seed', type=int, default=0)
    parser.add_argument('--frames', type=int, default=None, help='only the first frames of the night')
    parser.add_argument('--out', default=os.path.join(config.PROJECT_ROOT, 'logs', 'same_brain.json'))
    args = parser.parse_args()

    trace = os.path.abspath(args.trace)
    commit = _git('rev-parse', '--verify', f'{args.against}^{{commit}}')
    this_source = os.path.join(config.PROJECT_ROOT, 'src')
    this = measured(this_source, trace, args.seed, args.frames)
    with checkout_beside_this_one(commit) as folder:
        reference = measured(os.path.join(folder, 'src'), trace, args.seed, args.frames)
    another_seed = measured(this_source, trace, args.seed + 1, args.frames)

    result = {
        'seed': args.seed,
        'this_checkout': this,
        'reference': {'ref': args.against, 'commit': commit, **reference},
        'another_seed': another_seed,
        **verdict(this, reference, another_seed),
        'provenance': provenance.stamp(vars(args), {'trace': trace}),
    }
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, 'w', encoding='utf-8') as handle:
        json.dump(result, handle, indent=1)
    print(summary(result))
    print(f'\nsaved to {args.out}')
    return 0 if result['conclusive'] and result['identical_to_reference'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
