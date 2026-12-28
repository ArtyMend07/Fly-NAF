import argparse
import gc
import json
import math
import statistics
import time

from flynaf import brains, config, provenance
from flynaf.neural.rewiring import scaled
from flynaf.night.state import SensoryState
from flynaf.scripts.measure_orientation_pathway import SIDES, resting, sighting

ACTIVITY_BAND = 0.30
CLOSE_ENOUGH = 0.05
MAX_PROBES = 10
SMALLEST_SCALE = 1.0 / 64.0
LARGEST_SCALE = 8.0
SIGHTING_FLOOR = 1.0


def resting_activity(engine, frames: int) -> float:
    engine.reset()
    engine.settle()
    quiet = SensoryState()
    return statistics.mean(int(engine.step(quiet, 0.0).count_nonzero()) for _ in range(frames))


def next_scale(scale: float, ratio: float, below: float | None, above: float | None) -> float:
    if below is not None and above is not None:
        return math.sqrt(below * above)
    stepped = scale / 2.0 if ratio > 1.0 else scale * 2.0
    return min(LARGEST_SCALE, max(SMALLEST_SCALE, stepped))


def match_activity(engine, target: float, frames: int) -> dict:
    probes, scale, current, below, above = [], 1.0, 1.0, None, None
    for _ in range(MAX_PROBES):
        if scale != current:
            engine.rebuild(scaled(engine.synapses, scale / current))
            current = scale
        activity = resting_activity(engine, frames)
        ratio = activity / target
        probes.append({'weight_scale': scale, 'activity': activity, 'ratio': ratio})
        print(f'  scale {scale:.4f}: {activity:.0f} neurons a frame, {ratio:.2f} of FlyWire', flush=True)
        if abs(ratio - 1.0) <= CLOSE_ENOUGH:
            break
        if ratio > 1.0:
            above = scale
        else:
            below = scale
        following = next_scale(scale, ratio, below, above)
        if following == scale:
            break
        scale = following
    best = min(probes, key=lambda probe: abs(probe['ratio'] - 1.0))
    if best['weight_scale'] != current:
        engine.rebuild(scaled(engine.synapses, best['weight_scale'] / current))
    return {'probes': probes, 'chosen': best, 'within_band': abs(best['ratio'] - 1.0) <= ACTIVITY_BAND}


def ring_constants(engine, rest_frames: int, trials: int) -> dict:
    at_rest = resting(engine, SensoryState(), rest_frames)
    measured = {}
    for side in SIDES:
        totals = [sighting(engine, side)[0][side] for _ in range(trials)]
        measured[f'ring_resting_{side}'] = statistics.mean(at_rest[side])
        measured[f'ring_sighting_{side}'] = max(SIGHTING_FLOOR, statistics.mean(totals))
        measured[f'ring_sighting_{side}_sd'] = statistics.pstdev(totals)
    return measured


def calibrate_flywire(args) -> dict:
    engine = brains.build_engine(brains.profile(brains.FLYWIRE), args.device)
    activity = statistics.mean(resting_activity(engine, args.activity_frames) for _ in range(args.reference_runs))
    print(f'FlyWire: {activity:.0f} neurons a frame at rest', flush=True)
    ring = ring_constants(engine, args.rest_frames, args.trials)
    print(f'FlyWire ring, remeasured: {ring}', flush=True)
    return {'activity': activity, 'ring_remeasured': ring,
            'ring_in_config': {name: getattr(config.MEMORY_DYNAMICS, name) for name in brains.RING_FIELDS}}


def calibrated_name(kind: str, seed: int) -> str:
    return f'matched {seed}' if kind == 'shuffle' else f'matched {kind} {seed}'


def calibrate_shuffle(seed: int, reference: dict, args) -> dict:
    started = time.perf_counter()
    print(f'{args.kind} {seed}', flush=True)
    engine = brains.build_engine(brains.profile(f'{args.kind} {seed}'), args.device)
    matched = match_activity(engine, reference['activity'], args.activity_frames)
    ring = ring_constants(engine, args.rest_frames, args.trials)
    entry = {
        'name': calibrated_name(args.kind, seed), 'wiring': brains.SHUFFLES[args.kind], 'seed': seed,
        'weight_scale': matched['chosen']['weight_scale'],
        **{name: ring[name] for name in brains.RING_FIELDS},
        'calibration': {
            'method': 'resting activity matched to FlyWire, ring constants measured as in ADR 0012',
            'activity_band': ACTIVITY_BAND, 'flywire_activity': reference['activity'],
            **matched, 'ring': ring, 'seconds': round(time.perf_counter() - started),
        },
    }
    print(f'{entry["name"]}: scale {entry["weight_scale"]:.4f}, ratio {matched["chosen"]["ratio"]:.2f}, '
          f'within the band: {matched["within_band"]}', flush=True)
    return entry


def main() -> int:
    parser = argparse.ArgumentParser(
        description='Give each shuffled brain the calibration the FlyWire brain got: a weight scale that '
                    'brings its resting activity to the FlyWire level, and ring constants measured on it.',
    )
    parser.add_argument('--seeds', type=int, nargs='+', default=[0, 1, 2, 3, 4])
    parser.add_argument('--kind', choices=tuple(brains.SHUFFLES), default='shuffle',
                        help='shuffle sends every connection to a random target, interior keeps the '
                             'connections out of the input neurons and into the readouts')
    parser.add_argument('--activity-frames', type=int, default=300)
    parser.add_argument('--reference-runs', type=int, default=3)
    parser.add_argument('--rest-frames', type=int, default=800)
    parser.add_argument('--trials', type=int, default=16)
    parser.add_argument('--device', default='cpu', choices=('cpu', 'cuda'))
    parser.add_argument('--profiles', default=brains.PROFILES_PATH)
    parser.add_argument('--out', default=None, help='also write every probe and measurement to this JSON')
    args = parser.parse_args()

    record = provenance.stamp(vars(args))
    reference = calibrate_flywire(args)
    gc.collect()
    entries = []
    for seed in args.seeds:
        entry = calibrate_shuffle(seed, reference, args)
        entry['calibration']['provenance'] = record
        brains.store_profile(entry, args.profiles)
        entries.append(entry)
        gc.collect()
    if args.out:
        with open(args.out, 'w', encoding='utf-8') as handle:
            json.dump({'provenance': record, 'flywire': reference, 'shuffles': entries}, handle, indent=1)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
