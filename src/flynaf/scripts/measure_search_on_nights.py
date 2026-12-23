import argparse
import json
import os
import statistics
from collections import Counter

from flynaf import config, overrides, provenance
from flynaf.night.memory import quickened
from flynaf.night.search_drive import SearchDrive
from flynaf.recording import nights, recorder
from flynaf.replay.playback import frames_until
from flynaf.scripts.measure_fly_tempo import shortest_look_sec

SIDES = ('left', 'right')
SENSORY_SPAN = 100
LONG_WAIT_SEC = 30.0
FIRST_FRAME_SEC = 0.1


def _eyes_busy(frame: dict) -> bool:
    return bool(frame.get('camera_open')) or float(frame.get('cam_inhib') or 0.0) > 0.0


def looks_on(frames: list, drive: SearchDrive) -> tuple:
    reasons, waits = Counter(), []
    start = float(frames[0]['t'])
    last = dict.fromkeys(SIDES, start)
    busy_until, previous = float('-inf'), None
    for frame in frames:
        now = float(frame['t'])
        elapsed = FIRST_FRAME_SEC if previous is None else now - previous
        previous = now
        arousal = float(frame.get('arousal') or 0.0)
        can_act = not _eyes_busy(frame) and now >= busy_until
        side = drive.update(float(frame['eye_membrane_diff']), 0.0, 0.0, elapsed, now, can_act, arousal=arousal)
        if side is None:
            continue
        reasons[drive.reason] += 1
        waits.append(now - last[side])
        last[side] = now
        busy_until = now + shortest_look_sec() + quickened(config.FORAGING_PARAMS.saccade_refractory_sec, arousal)
    end = float(frames[-1]['t'])
    waits += [end - at for at in last.values()]
    return reasons, waits


def described(reasons: Counter, waits: list, minutes: float) -> dict:
    ordered = sorted(waits)
    looks = sum(reasons.values())
    return {
        'minutes': round(minutes, 1),
        'looks': looks,
        **{f'by {reason}': reasons.get(reason, 0) for reason in ('drift', 'habituation', 'guard')},
        'guard share': round(reasons.get('guard', 0) / looks, 3) if looks else None,
        'median wait of a side (s)': round(statistics.median(ordered), 1) if ordered else None,
        '90th percentile wait (s)': round(ordered[int(0.9 * len(ordered))], 1) if ordered else None,
        'longest wait (s)': round(ordered[-1], 1) if ordered else None,
        f'waits over {LONG_WAIT_SEC:g} s': sum(wait > LONG_WAIT_SEC for wait in ordered),
        'waits': len(ordered),
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description='Run the search drive on the eye signal recorded on every night with a known end, with the '
                    'tablet and the looks keeping the fly busy as they did, and count who started each look and '
                    'how long each door went unchecked. Open loop: a look does not change what the eye recorded.',
    )
    parser.add_argument('--nights', default=nights.NIGHTS_FOLDER, metavar='FOLDER')
    parser.add_argument('--set', dest='assignments', action='append', default=[], metavar='SECTION.field=VALUE')
    parser.add_argument('--out', default=os.path.join(config.PROJECT_ROOT, 'logs', 'search_on_nights.json'))
    args = parser.parse_args()
    try:
        changed = overrides.apply(args.assignments)
    except ValueError as exc:
        parser.error(str(exc))

    listed = [night for night in nights.catalogue(args.nights) if night.ends_known]
    record = provenance.stamp(vars(args), {night.trace: nights.trace_path(night, args.nights) for night in listed})
    per_night, all_reasons, all_waits, all_minutes = {}, Counter(), [], 0.0
    for night in listed:
        _header, frames, _events = recorder.load_trace(nights.trace_path(night, args.nights))
        frames = frames_until(frames, night.ends_at_sec)
        minutes = (float(frames[-1]['t']) - float(frames[0]['t'])) / 60.0
        reasons, waits = looks_on(frames, SearchDrive(SENSORY_SPAN))
        per_night[night.trace] = described(reasons, waits, minutes)
        all_reasons += reasons
        all_waits += waits
        all_minutes += minutes
    pooled = described(all_reasons, all_waits, all_minutes)

    print(f'{len(listed)} nights, {pooled["minutes"]} minutes, settings changed: {changed or "none"}')
    for key, value in pooled.items():
        print(f'  {key:<28} {value}')
    with open(args.out, 'w', encoding='utf-8') as handle:
        json.dump({'changed_settings': changed, 'provenance': record, 'pooled': pooled, 'nights': per_night},
                  handle, indent=1)
    print(f'\nsaved to {args.out}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
