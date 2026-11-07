import dataclasses
import hashlib
import os
import subprocess
from datetime import datetime

from flynaf import config

READ_CHUNK_BYTES = 1 << 20
RECORDED_SETTINGS = (
    'SIMULATION_PARAMS', 'NEURAL_PARAMS', 'FORAGING_PARAMS', 'SEARCH_DYNAMICS',
    'EXPLORE_DYNAMICS', 'MEMORY_DYNAMICS', 'DOOR_DYNAMICS',
)


def file_sha256(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, 'rb') as handle:
        for chunk in iter(lambda: handle.read(READ_CHUNK_BYTES), b''):
            digest.update(chunk)
    return digest.hexdigest()


def _git(*arguments: str) -> str | None:
    try:
        finished = subprocess.run(
            ['git', *arguments], cwd=config.PROJECT_ROOT, capture_output=True, text=True, check=True,
        )
    except (OSError, subprocess.CalledProcessError):
        return None
    return finished.stdout.strip()


def source_state() -> dict:
    changed = _git('status', '--porcelain', '--untracked-files=no')
    return {
        'commit': _git('rev-parse', 'HEAD'),
        'uncommitted_changes': None if changed is None else bool(changed),
    }


def described_file(path: str) -> dict:
    return {
        'path': os.path.relpath(os.path.abspath(path), config.PROJECT_ROOT).replace(os.sep, '/'),
        'sha256': file_sha256(path),
    }


def settings() -> dict:
    return {name: dataclasses.asdict(getattr(config, name)) for name in RECORDED_SETTINGS}


def stamp(arguments: dict, inputs: dict | None = None) -> dict:
    return {
        'measured_at': datetime.now().isoformat(timespec='seconds'),
        **source_state(),
        'arguments': arguments,
        'inputs': {name: described_file(path) for name, path in (inputs or {}).items()},
        'settings': settings(),
    }
