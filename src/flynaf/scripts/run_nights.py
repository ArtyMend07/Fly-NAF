import argparse
import json
import os
import random
import shutil
import subprocess
import sys
import time
from datetime import datetime

import cv2

from flynaf import brains, config, launcher, provenance
from flynaf.env import desktop, frame_recorder, reference_store
from flynaf.env.night_end import shows_the_clock
from flynaf.env.overlay import find_game_window
from flynaf.recording import recorder

NIGHT_OVER = 'night over'
RUN_TIMEOUT_SEC = 25 * 60
GAME_CLOSE_WAIT_SEC = 15.0
BETWEEN_NIGHTS_SEC = 5.0
POLL_SEC = 0.5


def balanced_plan(names: list, nights_per_brain: int, seed: int) -> list:
    rng = random.Random(seed)
    order = []
    for _ in range(nights_per_brain):
        block = list(names)
        rng.shuffle(block)
        order.extend(block)
    return order


def six_am_on_screen(trace_path: str, night_over_at: float) -> bool | None:
    folder = frame_recorder.frames_folder(trace_path)
    if not os.path.isdir(folder):
        return None
    for name in sorted(os.listdir(folder)):
        if not name.endswith(frame_recorder.FRAME_SUFFIX) or frame_recorder.frame_time(name) < night_over_at:
            continue
        frame = cv2.imread(os.path.join(folder, name))
        if frame is not None and shows_the_clock(frame):
            return True
    return False


def judged_win(save_advanced: bool | None, six_am: bool | None) -> bool | None:
    evidence = [seen for seen in (save_advanced, six_am) if seen is not None]
    return any(evidence) if evidence else None


def outcome(trace_path: str, save_advanced: bool | None = None) -> dict:
    header, frames, events = recorder.load_trace(trace_path)
    endings = [event for event in events if event.get('label') == NIGHT_OVER]
    played = {'trace': os.path.basename(trace_path), 'brain': (header.get('brain') or {}).get('name'),
              'frames': len(frames), 'settings': header.get('settings')}
    if not frames or not endings:
        return {**played, 'status': 'incomplete', 'won': None, 'survived_sec': None}
    six_am = six_am_on_screen(trace_path, endings[0]['t'])
    survived = endings[0]['t'] - frames[0]['t']
    hour_sec = config.NIGHT_AUDIT.night_length_sec / 6.0
    return {**played, 'status': 'complete', 'ending': endings[-1].get('detail'),
            'save_advanced': save_advanced, 'six_am_on_screen': six_am,
            'won': judged_win(save_advanced, six_am), 'survived_sec': round(survived, 1),
            'hours_survived': round(survived / hour_sec, 2),
            'engine_fps': round(len(frames) / max(frames[-1]['t'] - frames[0]['t'], 1e-6), 2)}


def rejudged(results_path: str, traces_folder: str = recorder.TRACES_FOLDER) -> list:
    rows = []
    for slot, played in sorted(finished_slots(results_path).items()):
        trace = os.path.join(traces_folder, played['trace'])
        if os.path.isfile(trace):
            fresh = outcome(trace, played.get('save_advanced'))
            rows.append({**played, **fresh, 'slot': slot, 'rejudged': True})
    return rows


def finished_slots(results_path: str) -> dict:
    if not os.path.isfile(results_path):
        return {}
    finished = {}
    with open(results_path, encoding='utf-8') as handle:
        for line in handle:
            result = json.loads(line)
            if result.get('status') == 'complete':
                finished[result['slot']] = result
    return finished


def back_up_the_eye_references() -> str | None:
    if not os.path.isdir(reference_store.ROOT):
        return None
    copy = f'{reference_store.ROOT}_backup_{datetime.now().strftime("%Y%m%d_%H%M%S")}'
    shutil.copytree(reference_store.ROOT, copy)
    return copy


def close_the_game() -> bool:
    handle = find_game_window()
    if not handle:
        return True
    desktop.end_window_process(handle)
    deadline = time.monotonic() + GAME_CLOSE_WAIT_SEC
    while time.monotonic() < deadline:
        if not find_game_window():
            return True
        time.sleep(POLL_SEC)
    return False


def newest_trace_since(started: float) -> str | None:
    newest = recorder.latest_trace()
    if newest is None or os.path.getmtime(newest) < started:
        return None
    return newest


def play_one_night(slot: int, name: str, args) -> dict:
    launcher.write_saved_night(args.night)
    started = time.time()
    command = [sys.executable, os.path.join(config.PROJECT_ROOT, 'run.py'), '--continue', '--brain', name]
    if args.frames:
        command.append('--frames')
    print(f'[{slot + 1}] {name} on night {args.night}', flush=True)
    process = subprocess.Popen(command, cwd=config.PROJECT_ROOT)
    try:
        exit_code = process.wait(timeout=args.timeout)
    except subprocess.TimeoutExpired:
        process.terminate()
        exit_code = 'timeout'
    closed = close_the_game()
    saved = launcher.saved_night()
    save_advanced = None if saved is None else saved > args.night
    trace = newest_trace_since(started)
    played = outcome(trace, save_advanced) if trace else {'status': 'incomplete', 'won': None, 'survived_sec': None}
    if played.get('brain') not in (None, name):
        played['status'] = 'wrong brain'
    return {'slot': slot, 'requested_brain': name, 'night': args.night,
            'started_at': datetime.fromtimestamp(started).isoformat(timespec='seconds'),
            'exit_code': exit_code, 'game_closed': closed, **played}


def preflight() -> str | None:
    if find_game_window():
        return ('the game is already open. Close it first: every night has to start from a game this '
                'runner opened, so the fly calibrates at the start of the night with both doors open')
    if desktop.name == 'headless':
        return 'playing needs a desktop session, there is no display here'
    if launcher.save_file_path() is None:
        return 'APPDATA is not set, so the night to play cannot be written to the save'
    return None


def main() -> int:
    parser = argparse.ArgumentParser(
        description='Play whole nights one after another, each brain in turn in a balanced random order, '
                    'from a freshly opened game set to the same night, and log how each night ended.',
    )
    parser.add_argument('--brains', nargs='+', required=True, metavar='NAME')
    parser.add_argument('--nights-per-brain', type=int, required=True)
    parser.add_argument('--night', type=int, required=True, help='the night of the game every run plays')
    parser.add_argument('--seed', type=int, required=True, help='seeds the order of the brains')
    parser.add_argument('--results', required=True, help='JSON lines file, one line per night played')
    parser.add_argument('--attempts', type=int, default=2, help='tries per slot when a night does not finish')
    parser.add_argument('--timeout', type=float, default=RUN_TIMEOUT_SEC)
    parser.add_argument('--frames', action='store_true', help='record the game window for audit_night')
    parser.add_argument('--dry-run', action='store_true', help='print the order and stop')
    parser.add_argument('--rejudge', action='store_true',
                        help='judge the nights already played again and append the new verdicts, then stop')
    args = parser.parse_args()

    if args.rejudge:
        rows = rejudged(args.results)
        with open(args.results, 'a', encoding='utf-8') as handle:
            handle.writelines(json.dumps(row) + '\n' for row in rows)
        print(f'{len(rows)} nights judged again, {sum(bool(row["won"]) for row in rows)} won', flush=True)
        return 0

    try:
        for name in args.brains:
            brains.profile(name)
    except ValueError as exc:
        parser.error(str(exc))
    order = balanced_plan(args.brains, args.nights_per_brain, args.seed)
    finished = finished_slots(args.results)
    print(f'{len(order)} nights, {len(finished)} already played: ' + ', '.join(order), flush=True)
    if args.dry_run:
        return 0
    problem = preflight()
    if problem:
        print(problem, file=sys.stderr)
        return 1
    backup = back_up_the_eye_references()
    if backup:
        print(f'eye references copied to {backup}', flush=True)

    record = provenance.stamp(vars(args))
    for slot, name in enumerate(order):
        if slot in finished:
            continue
        for attempt in range(1, args.attempts + 1):
            result = {**play_one_night(slot, name, args), 'attempt': attempt, 'commit': record['commit'],
                      'uncommitted_changes': record['uncommitted_changes']}
            with open(args.results, 'a', encoding='utf-8') as handle:
                handle.write(json.dumps(result) + '\n')
            print(f'[{slot + 1}] {name}: {result["status"]}, won {result.get("won")}, '
                  f'{result.get("survived_sec")}s', flush=True)
            time.sleep(BETWEEN_NIGHTS_SEC)
            if result['status'] == 'complete':
                break
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
