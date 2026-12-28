import argparse
import gzip
import hashlib
import json
import os
import sys

STATE_FIELDS = ('left_rate', 'right_rate', 'cam_inhib')
DRIVE_FIELDS = ('tablet_drive', 'hallway_drive')
CPU_THREADS = 1


def _opened(trace_path: str):
    if trace_path.endswith('.gz'):
        return gzip.open(trace_path, 'rt', encoding='utf-8')
    return open(trace_path, encoding='utf-8')


def recorded_inputs(trace_path: str, frames: int | None = None) -> list:
    inputs = []
    with _opened(trace_path) as handle:
        for line in handle:
            payload = json.loads(line)
            if payload.get('kind') != 'frame':
                continue
            inputs.append({
                **{name: float(payload.get(name) or 0.0) for name in STATE_FIELDS},
                **{name: dict(payload.get(name) or {}) for name in DRIVE_FIELDS},
            })
            if frames is not None and len(inputs) == frames:
                break
    if not inputs:
        raise ValueError(f'the trace has no frames in it: {trace_path}')
    return inputs


def _load_flywire(source: str):
    sys.path.insert(0, source)
    import flynaf

    loaded_from = os.path.dirname(os.path.dirname(os.path.abspath(flynaf.__file__)))
    if os.path.normcase(loaded_from) != os.path.normcase(os.path.abspath(source)):
        raise RuntimeError(f'flynaf was imported from {loaded_from}, not from {source}')
    try:
        from flynaf import brains
    except ImportError:
        from flynaf.night.engine import ConnectomeEngine
        return ConnectomeEngine('cpu'), 'ConnectomeEngine'
    return brains.build_engine(brains.profile(brains.FLYWIRE), 'cpu'), 'brains.build_engine'


def fingerprint(source: str, trace_path: str, seed: int, frames: int | None) -> dict:
    import torch

    inputs = recorded_inputs(trace_path, frames)
    torch.set_num_threads(CPU_THREADS)
    torch.manual_seed(seed)
    engine, built_with = _load_flywire(source)
    from flynaf.night.state import SensoryState

    weights = hashlib.sha256(engine.synapses.values().cpu().numpy().tobytes())
    settled = engine.settle()
    spikes_digest, membranes_digest = hashlib.sha256(), hashlib.sha256()
    total_spikes = 0
    state = SensoryState()
    for frame, recorded in enumerate(inputs):
        for name, value in recorded.items():
            setattr(state, name, value)
        spikes = engine.step(state, frame * engine.frame_dt)
        spikes_digest.update(spikes.to(torch.uint8).cpu().numpy().tobytes())
        membranes_digest.update(f'{engine.eye_membrane_diff!r},{engine.explore_membrane!r};'.encode())
        total_spikes += int(spikes.count_nonzero())
    return {
        'built_with': built_with,
        'seed': seed,
        'frames': len(inputs),
        'settled': settled,
        'settle_frames': len(engine.warmup_activity),
        'weights': weights.hexdigest(),
        'spikes': spikes_digest.hexdigest(),
        'membranes': membranes_digest.hexdigest(),
        'total_spikes': total_spikes,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description='Run the FlyWire network of one source tree on a recorded night and print a digest of it.',
    )
    parser.add_argument('source', help='the src folder whose flynaf is measured')
    parser.add_argument('--trace', required=True)
    parser.add_argument('--seed', type=int, default=0)
    parser.add_argument('--frames', type=int, default=None)
    args = parser.parse_args()
    print(json.dumps(fingerprint(args.source, args.trace, args.seed, args.frames)))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
