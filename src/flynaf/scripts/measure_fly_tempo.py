import argparse
import glob
import os
import re
from dataclasses import dataclass
from datetime import datetime, timedelta

from flynaf import brains, config, provenance
from flynaf.night.memory import quickened
from flynaf.recording import recorder

LOG_TIME = '%Y-%m-%d %H:%M:%S'
LOOK = re.compile(r'^(\S+ \S+),(\d+) \[INFO\] (?:left|right) light check, (\w+)')
NOT_THE_BRAIN = ('guard',)
TRACE_AFTER_LOG_SEC = 120
RULE_RING = {'ring_resting_left': 0.0, 'ring_resting_right': 0.0,
             'ring_sighting_left': 1.0, 'ring_sighting_right': 1.0}


@dataclass(frozen=True)
class Look:
    at: float
    by_the_brain: bool


@dataclass(frozen=True)
class Frame:
    at: float
    tablet_up: bool
    arousal: float


def shortest_look_sec() -> float:
    foraging = config.FORAGING_PARAMS
    return foraging.light_activation_settle_sec + foraging.light_quiet_frames / config.SIMULATION_PARAMS.target_fps


def looks_in(log_path: str, night_start: datetime) -> list:
    looks = []
    with open(log_path, encoding='utf-8', errors='replace') as handle:
        for line in handle:
            look = LOOK.match(line)
            if look is None:
                continue
            moment = datetime.strptime(look.group(1), LOG_TIME) + timedelta(milliseconds=int(look.group(2)))
            looks.append(Look((moment - night_start).total_seconds(), look.group(3) not in NOT_THE_BRAIN))
    return looks


def frames_in(trace_path: str) -> tuple:
    header, payloads, _events = recorder.load_trace(trace_path)
    frames = [Frame(float(p['t']), bool(p.get('camera_open')), float(p.get('arousal') or 0.0)) for p in payloads]
    return datetime.fromisoformat(header['recorded_at']), frames


def trace_of(log_path: str, traces_folder: str) -> str:
    started = datetime.strptime(os.path.basename(log_path)[len('run_'):-len('.log')], '%Y%m%d_%H%M%S')
    for path in sorted(glob.glob(os.path.join(traces_folder, 'trace_[0-9]*.jsonl'))):
        stamp = datetime.strptime(os.path.basename(path)[len('trace_'):-len('.jsonl')], '%Y%m%d_%H%M%S')
        if timedelta(0) <= stamp - started <= timedelta(seconds=TRACE_AFTER_LOG_SEC):
            return path
    raise SystemExit(f'no trace under {traces_folder} started within {TRACE_AFTER_LOG_SEC}s of {log_path}')


def available_time(frames: list, looks: list) -> dict:
    foraging = config.FORAGING_PARAMS
    look_sec = shortest_look_sec()
    pending = sorted(looks, key=lambda look: look.at)
    busy_until = look_ready_at = raise_ready_at = float('-inf')
    for_looks = for_raises = 0.0
    raises = 0
    for frame, following in zip(frames, frames[1:]):
        while pending and pending[0].at <= frame.at:
            started = pending.pop(0).at
            busy_until = started + look_sec
            look_ready_at = busy_until + quickened(foraging.saccade_refractory_sec, frame.arousal)
        if following.tablet_up and not frame.tablet_up:
            raises += 1
        if frame.tablet_up and not following.tablet_up:
            raise_ready_at = following.at + quickened(foraging.camera_refractory_sec, following.arousal)
        span = following.at - frame.at
        free_of_the_tablet = not frame.tablet_up
        if free_of_the_tablet and frame.at >= look_ready_at:
            for_looks += span
        if free_of_the_tablet and frame.at >= raise_ready_at and frame.at >= busy_until:
            for_raises += span
    return {'look_available_sec': for_looks, 'raise_available_sec': for_raises, 'raises': raises}


def night_tempo(log_path: str, traces_folder: str) -> dict:
    trace_path = trace_of(log_path, traces_folder)
    night_start, frames = frames_in(trace_path)
    looks = looks_in(log_path, night_start)
    return {
        'log': os.path.basename(log_path), 'trace': os.path.basename(trace_path),
        'seconds': frames[-1].at - frames[0].at if frames else 0.0,
        'frames': len(frames),
        'brain_looks': sum(look.by_the_brain for look in looks),
        'guard_looks': sum(not look.by_the_brain for look in looks),
        **available_time(frames, looks),
    }


def pooled(nights: list) -> dict:
    total = {key: sum(night[key] for night in nights)
             for key in ('seconds', 'frames', 'brain_looks', 'raises', 'look_available_sec',
                         'raise_available_sec')}
    if not total['brain_looks'] or not total['raises']:
        raise SystemExit('the nights hold no brain-driven looks or raises to time a schedule by')
    return {**total,
            'look_interval_sec': round(total['look_available_sec'] / total['brain_looks'], 3),
            'raise_interval_sec': round(total['raise_available_sec'] / total['raises'], 3),
            'frame_sec': round(total['seconds'] / max(total['frames'], 1), 4)}


def main() -> int:
    parser = argparse.ArgumentParser(
        description='Time the FlyWire brain\'s own looks and tablet raises on recorded live nights, per '
                    'second in which it was free to make them, and store the rule brain that makes them '
                    'at the same rate on a random schedule with no connectome.',
    )
    parser.add_argument('logs', nargs='+', help='run logs of live FlyWire nights, logs/run_*.log')
    parser.add_argument('--traces', default=recorder.TRACES_FOLDER)
    parser.add_argument('--name', default=brains.RULE)
    parser.add_argument('--profiles', default=brains.PROFILES_PATH)
    args = parser.parse_args()

    nights = [night_tempo(path, args.traces) for path in args.logs]
    for night in nights:
        print(f'{night["log"]} with {night["trace"]}: {night["seconds"]:.0f}s, {night["brain_looks"]} looks '
              f'the brain chose in {night["look_available_sec"]:.0f}s free to look, {night["guard_looks"]} by '
              f'the guard, {night["raises"]} raises in {night["raise_available_sec"]:.0f}s free to raise')
    tempo = pooled(nights)
    print(f'pooled: a look per {tempo["look_interval_sec"]:.2f}s free to look and a raise per '
          f'{tempo["raise_interval_sec"]:.2f}s free to raise, a frame every {tempo["frame_sec"]:.3f}s')

    inputs = {}
    for index, night in enumerate(nights):
        inputs[f'log {index}'] = args.logs[index]
        inputs[f'trace {index}'] = os.path.join(args.traces, night['trace'])
    brains.store_profile({
        'name': args.name, 'wiring': 'rule', **RULE_RING,
        'look_interval_sec': tempo['look_interval_sec'], 'raise_interval_sec': tempo['raise_interval_sec'],
        'frame_sec': tempo['frame_sec'],
        'calibration': {'method': 'fly tempo per second free to act', 'shortest_look_sec': shortest_look_sec(),
                        'pooled': tempo, 'nights': nights,
                        'provenance': provenance.stamp({'name': args.name}, inputs)},
    }, args.profiles)
    print(f'stored {args.name!r} in {args.profiles}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
