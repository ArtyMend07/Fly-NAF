import argparse
import json
import os
import statistics
import time

from flynaf import brains, config, overrides, provenance
from flynaf.night.controls import SIDES
from flynaf.night.memory import OrientationMemory
from flynaf.night.search_drive import SearchDrive
from flynaf.night.state import SensoryState
from flynaf.night.tasks import read_spikes, recall_the_hallway

REASONS = ('drift', 'evidence', 'memory', 'habituation', 'guard', 'schedule')
LONG_WAIT_SEC = 30.0


class LookLoop:
    def __init__(self, engine, memory_dynamics=None, search=None):
        self.engine = engine
        self.search = search or SearchDrive(engine.sensory_span)
        self.orientation = OrientationMemory(memory_dynamics)
        self.state = SensoryState()
        self.frame = 0
        self.ready_at = 0.0

    @property
    def now(self) -> float:
        return self.frame * self.engine.frame_dt

    def step(self, can_look: bool):
        engine, state = self.engine, self.state
        spikes = engine.step(state, self.now)
        read_spikes(engine, spikes, state)
        recall_the_hallway(self.orientation, state, self.now)
        wants = self.search.update(
            engine.eye_membrane_diff, state.l_sensory_count, state.r_sensory_count,
            engine.frame_dt, self.now, can_look and self.now >= self.ready_at, state.recalled,
        )
        self.frame += 1
        return wants, spikes

    def look(self, side: str, sighted: bool) -> bool:
        foraging = config.FORAGING_PARAMS
        fps = config.SIMULATION_PARAMS.target_fps
        for _ in range(round(foraging.light_activation_settle_sec * fps)):
            self.step(False)
        motor = self.engine.l_motor_idx if side == 'left' else self.engine.r_motor_idx
        fired = False
        setattr(self.state, f'{side}_rate', 1.0 if sighted else 0.0)
        for _ in range(foraging.light_inspection_frames if sighted else foraging.light_quiet_frames):
            _, spikes = self.step(False)
            if sighted and bool(spikes[0, motor].any()):
                fired = True
                break
        setattr(self.state, f'{side}_rate', 0.0)
        self.ready_at = self.now + foraging.saccade_refractory_sec
        return fired

    def next_look(self, limit_frames: int) -> tuple:
        started = self.now
        for _ in range(limit_frames):
            wants, _ = self.step(True)
            if wants is not None:
                return wants, self.search.reason, self.now - started
        return None, None, self.now - started


def idle_looks(loop: LookLoop, frames: int) -> list:
    looks, end = [], loop.frame + frames
    while loop.frame < end:
        side, reason, waited = loop.next_look(end - loop.frame)
        if side is None:
            break
        looks.append({'side': side, 'reason': reason, 'waited_sec': round(waited, 2)})
        loop.look(side, sighted=False)
    return looks


def looks_after_a_sighting(loop: LookLoop, trials: int, limit_frames: int) -> list:
    answers = []
    for trial in range(trials):
        sighted = SIDES[trial % 2]
        while loop.now < loop.ready_at:
            loop.step(False)
        fired = loop.look(sighted, sighted=True)
        side, reason, waited = loop.next_look(limit_frames)
        answers.append({'sighted': sighted, 'giant_fiber': fired, 'next': side, 'reason': reason,
                        'waited_sec': round(waited, 2)})
        if side is not None:
            loop.look(side, sighted=False)
    return answers


def _of(count: int, total: int) -> str:
    return f'{count} of {total}'


def _median(values: list):
    return statistics.median(values) if values else None


def summary(runs: list) -> dict:
    idle = [look for run in runs for look in run['idle']]
    sightings = [answer for run in runs for answer in run['sightings']]
    sides_by_run = [[look['side'] for look in run['idle']] for run in runs]
    switches = sum(a != b for sides in sides_by_run for a, b in zip(sides, sides[1:]))
    chances = sum(max(0, len(sides) - 1) for sides in sides_by_run)
    waits = [look['waited_sec'] for look in idle]
    looked = [answer for answer in sightings if answer['next'] is not None]
    returned = sum(answer['next'] == answer['sighted'] for answer in looked)
    by_side = {side: [answer for answer in looked if answer['sighted'] == side] for side in SIDES}
    return {
        'runs': len(runs),
        'idle looks': len(idle),
        'idle looks to the left': sum(look['side'] == 'left' for look in idle),
        'idle side switches': _of(switches, chances),
        'idle median wait (s)': _median(waits),
        'idle longest wait (s)': max(waits, default=None),
        f'idle waits over {LONG_WAIT_SEC:g} s': sum(wait > LONG_WAIT_SEC for wait in waits),
        **{f'idle looks by {reason}': sum(look['reason'] == reason for look in idle) for reason in REASONS},
        'sightings answered by the giant fiber': sum(answer['giant_fiber'] for answer in sightings),
        'next look back to the sighted side': _of(returned, len(looked)),
        **{f'back after a {side} sighting': _of(sum(a['next'] == side for a in by_side[side]), len(by_side[side]))
           for side in SIDES},
        'next looks to the left after any sighting': _of(sum(a['next'] == 'left' for a in looked), len(looked)),
        'next looks that never came': len(sightings) - len(looked),
        **{f'next looks by {reason}': sum(answer['reason'] == reason for answer in looked) for reason in REASONS},
        'next look median wait (s)': _median([answer['waited_sec'] for answer in looked]),
    }


def one_run(engine, brain: brains.BrainProfile, args) -> dict:
    engine.reset()
    engine.settle()
    loop = LookLoop(engine, brains.memory_dynamics(brain), brains.search_drive(brain, engine.sensory_span))
    return {'idle': idle_looks(loop, args.idle_frames),
            'sightings': looks_after_a_sighting(loop, args.sightings, args.limit_frames)}


def measure(brain: brains.BrainProfile, args) -> dict:
    started = time.perf_counter()
    engine = brains.build_engine(brain, args.device)
    runs = [one_run(engine, brain, args) for _ in range(args.repeats)]
    print(f'{brain.name}: measured in {time.perf_counter() - started:.0f}s', flush=True)
    return {'brain': brain.name, 'profile': brains.describe(brain), 'summary': summary(runs),
            'run_summaries': [summary([run]) for run in runs], 'runs': runs}


def print_table(results: list):
    print(f'\n{"":<44}' + ''.join(f'{result["brain"]:>16}' for result in results))
    for key in results[0]['summary']:
        print(f'{key:<44}' + ''.join(f'{str(result["summary"][key]):>16}' for result in results))


def main() -> int:
    parser = argparse.ArgumentParser(
        description='Where the search drive sends the light when nothing is in either hallway, and where it '
                    'sends it after a sighting, on the FlyWire brain, on shuffled wiring, on a brain with every '
                    'synapse removed and on the rule with no connectome.',
    )
    parser.add_argument('--seeds', type=int, nargs='+', default=[0],
                        help='uncalibrated shuffles to add when --brains is not given')
    parser.add_argument('--brains', nargs='+', default=None, metavar='NAME',
                        help='brains by name, as flynaf.brains resolves them, in place of the default set')
    parser.add_argument('--repeats', type=int, default=1, help='independent runs per brain, each from a reset network')
    parser.add_argument('--idle-frames', type=int, default=3000)
    parser.add_argument('--sightings', type=int, default=24)
    parser.add_argument('--limit-frames', type=int, default=600)
    parser.add_argument('--set', dest='assignments', action='append', default=[], metavar='SECTION.field=VALUE',
                        help='change one setting of config.py for this run, recorded with the result')
    parser.add_argument('--device', default='cpu', choices=('cpu', 'cuda'))
    parser.add_argument('--out', default=os.path.join(config.PROJECT_ROOT, 'logs', 'look_choice.json'))
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error('--repeats has to be at least 1')
    try:
        changed = overrides.apply(args.assignments)
        names = args.brains or [brains.FLYWIRE, *(f'shuffle {seed}' for seed in args.seeds), 'unwired']
        chosen = [brains.profile(name) for name in names]
    except ValueError as exc:
        parser.error(str(exc))

    record = provenance.stamp(vars(args))
    results = [measure(brain, args) for brain in chosen]
    print_table(results)
    with open(args.out, 'w', encoding='utf-8') as handle:
        json.dump({'idle_frames': args.idle_frames, 'sightings': args.sightings, 'repeats': args.repeats,
                   'changed_settings': changed, 'provenance': record, 'results': results}, handle, indent=1)
    print(f'\nsaved to {args.out}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
