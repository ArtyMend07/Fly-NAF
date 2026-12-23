import json
import os
from dataclasses import asdict, dataclass

from flynaf import config

NIGHTS_FOLDER = os.path.join(config.PROJECT_ROOT, 'docs', 'experiments', 'data', 'nights')
CATALOGUE_NAME = 'nights.json'
NIGHT_OVER = 'night over'
FROM_EVENT = 'night over event'
FROM_AUDIT = 'power meter left the screen in the frames'


@dataclass(frozen=True)
class RecordedNight:
    trace: str
    night: int | None
    frames: int
    ends_at_sec: float | None
    end_from: str | None

    @property
    def ends_known(self) -> bool:
        return self.ends_at_sec is not None


def ended_at(events: list) -> float | None:
    times = [float(event['t']) for event in events if event.get('label') == NIGHT_OVER]
    return min(times) if times else None


def end_of(events: list, audit: dict | None) -> tuple:
    from_events = ended_at(events)
    if from_events is not None:
        return from_events, FROM_EVENT
    if audit is not None and audit.get('hud_to') is not None:
        return float(audit['hud_to']), FROM_AUDIT
    return None, None


def stamp_of(trace_name: str) -> str:
    name = os.path.basename(trace_name)
    for suffix in ('.gz', '.jsonl'):
        if name.endswith(suffix):
            name = name[:-len(suffix)]
    return name[len('trace_'):]


def write_catalogue(nights: list, record: dict, folder: str = NIGHTS_FOLDER) -> str:
    path = os.path.join(folder, CATALOGUE_NAME)
    with open(path, 'w', encoding='utf-8') as handle:
        json.dump({'provenance': record, 'nights': [asdict(night) for night in nights]}, handle, indent=1)
        handle.write('\n')
    return path


def catalogue(folder: str = NIGHTS_FOLDER) -> list:
    with open(os.path.join(folder, CATALOGUE_NAME), encoding='utf-8') as handle:
        entries = json.load(handle)['nights']
    return [RecordedNight(**entry) for entry in entries]


def trace_path(night: RecordedNight, folder: str = NIGHTS_FOLDER) -> str:
    return os.path.join(folder, night.trace)
