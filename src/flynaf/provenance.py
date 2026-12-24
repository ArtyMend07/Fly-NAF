import dataclasses
import hashlib
import os
import subprocess
from datetime import datetime

from flynaf import config

READ_CHUNK_BYTES = 1 << 20
RECORDED_SETTINGS = (
    'SIMULATION_PARAMS', 'NEURAL_PARAMS', 'FORAGING_PARAMS', 'SEARCH_DYNAMICS',
    'EXPLORE_DYNAMICS', 'MEMORY_DYNAMICS', 'DOOR_DYNAMICS', 'HALLWAY_VISION',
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


def portable(value):
    if isinstance(value, (list, tuple)):
        return [portable(item) for item in value]
    if not isinstance(value, str) or not os.path.isabs(value):
        return value
    try:
        inside = os.path.relpath(value, config.PROJECT_ROOT)
    except ValueError:
        return os.path.basename(value)
    if inside == os.pardir or inside.startswith(os.pardir + os.sep):
        return os.path.basename(value)
    return inside.replace(os.sep, '/')


def described_file(path: str) -> dict:
    return {'path': portable(os.path.abspath(path)), 'sha256': file_sha256(path)}


def settings() -> dict:
    return {name: dataclasses.asdict(getattr(config, name)) for name in RECORDED_SETTINGS}


def stamp(arguments: dict, inputs: dict | None = None) -> dict:
    return {
        'measured_at': datetime.now().isoformat(timespec='seconds'),
        **source_state(),
        'arguments': {name: portable(value) for name, value in arguments.items()},
        'inputs': {name: described_file(path) for name, path in (inputs or {}).items()},
        'settings': settings(),
    }
