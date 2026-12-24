import argparse
import json
import os
import statistics
import time
from dataclasses import dataclass

from flynaf import brains, config, provenance
from flynaf.night.controls import CONDITIONS, SIDES, readouts
from flynaf.night.search_drive import ExploreDrive
from flynaf.night.state import SensoryState
from flynaf.recording import nights
from flynaf.replay.playback import replay


def first_spikes(engine, fields: dict, frames: int) -> dict:
    engine.reset()
    state = SensoryState(**fields)
    watched = readouts(engine)
    first = dict.fromkeys(watched)
    for frame in range(1, frames + 1):
        spikes = engine.step(state, frame * engine.frame_dt)[0]
        for name, indices in watched.items():
            if first[name] is None and spikes[indices].any():
                first[name] = frame
    return first


def stimulus_table(engine, frames: int, trials: int) -> dict:
    table = {}
    for label, fields in CONDITIONS:
        runs = [first_spikes(engine, fields, frames) for _ in range(trials)]
        table[label] = {}
        for name in runs[0]:
            hits = [run[name] for run in runs if run[name] is not None]
            table[label][name] = [len(hits), statistics.median(hits) if hits else None]
    return table


class NightWatch:
    def __init__(self):
        self.drive = ExploreDrive()
        self.raises = 0
        self.answers = {'own side first': 0, 'other side first': 0, 'both at once': 0, 'unanswered': 0}
        self._wanted = False
        self._runs = {side: None for side in SIDES}

    def __call__(self, engine, recorded, spikes):
        fired = {'left': bool(spikes[0, engine.l_motor_idx].any()),
                 'right': bool(spikes[0, engine.r_motor_idx].any())}
        for side, other in (('left', 'right'), ('right', 'left')):
            self._follow_the_run(side, other, getattr(recorded, f'{side}_rate') > 0.0, fired)
        self._count_raises(engine, recorded, spikes)

    def _follow_the_run(self, side: str, other: str, driven: bool, fired: dict):
        run = self._runs[side]
        if not driven:
            if run == 'open':
                self.answers['unanswered'] += 1
            self._runs[side] = None
            return
        if run not in (None, 'open'):
            return
        if fired[side] and fired[other]:
            self.answers['both at once'] += 1
        elif fired[side]:
            self.answers['own side first'] += 1
        elif fired[other]:
            self.answers['other side first'] += 1
        else:
            self._runs[side] = 'open'
            return
        self._runs[side] = 'answered'

    def _count_raises(self, engine, recorded, spikes):
        if recorded.camera_open:
            self._wanted = False
            return
        self.drive.update(engine.explore_membrane, bool(spikes[0, engine.explore_idx].any()), recorded.arousal)
        wanted = self.drive.wants_monitor
        self.raises += wanted and not self._wanted
        self._wanted = wanted


NOT_SUMMED = ('median reflex latency (frames)',)


@dataclass(frozen=True)
class Replayed:
    name: str
    path: str
    until_sec: float | None = None


def night_replay(engine, trace: str, until_sec: float | None = None) -> dict:
    engine.reset()
    watch = NightWatch()
    result = replay(trace, watch=watch, engine=engine, until_sec=until_sec)
    latencies = result['reflex_latency_frames']
    return {
        **{f'hallway threats, {name}': count for name, count in watch.answers.items()},
        'median reflex latency (frames)': statistics.median(latencies) if latencies else None,
        'frames with a DNp01 spike': result['gf_left_spikes'] + result['gf_right_spikes'],
        'idle frames with a DNp01 spike': result['idle_false_alarms'],
        'tablet-feed frames DNp04 answered': result['tablet_escape_frames'],
        'tablet-feed frames DNp09 answered': result['tablet_explore_frames'],
        'tablet raises the DNp09 drive asked for': watch.raises,
        'idle frames': result['idle_frames'],
        'tablet-feed frames': result['tablet_frames'],
    }


def spread(runs: list) -> dict:
    summary = {}
    for key in runs[0]:
        values = [run[key] for run in runs if run[key] is not None]
        if not values:
            summary[key] = None
            continue
        deviation = statistics.stdev(values) if len(values) > 1 else None
        summary[key] = {'mean': statistics.mean(values), 'sd': deviation, 'runs': len(values)}
    return summary


def pooled(replays: dict, run: int) -> dict:
    counted = [key for key in next(iter(replays.values()))[run] if key not in NOT_SUMMED]
    return {key: sum(runs[run][key] for runs in replays.values()) for key in counted}


def measure(brain: brains.BrainProfile, args, replayed: list) -> dict:
    started = time.perf_counter()
    engine = brains.build_engine(brain, args.device)
    table = stimulus_table(engine, args.frames, args.trials) if args.trials else None
    replays = {night.name: [night_replay(engine, night.path, night.until_sec) for _ in range(args.repeats)]
               for night in replayed}
    print(f'{brain.name}: measured in {time.perf_counter() - started:.0f}s', flush=True)
    return {
        'brain': brain.name, 'profile': brains.describe(brain), 'stimuli': table, 'nights': replays,
        'night_spread': {name: spread(runs) for name, runs in replays.items()},
        'pooled': spread([pooled(replays, run) for run in range(args.repeats)]),
    }


def shown(value) -> str:
    if not isinstance(value, dict):
        return str(value)
    deviation = '' if value['sd'] is None else f' sd {value["sd"]:.1f}'
    return f'{value["mean"]:.1f}{deviation}'


def cell(hits: int, latency) -> str:
    return f'{hits} @ {"-" if latency is None else f"{latency:g}"}'


def print_stimuli(results: list, trials: int):
    names = list(results[0]['stimuli'][CONDITIONS[0][0]])
    for result in results:
        print(f'\n{result["brain"]}, trials out of {trials} in which each readout fired, '
              f'@ the median first-spike frame')
        print(f'{"condition":<26}' + ''.join(f'{name:>10}' for name in names))
        for label, row in result['stimuli'].items():
            print(f'{label:<26}' + ''.join(f'{cell(*row[name]):>10}' for name in names))


def print_replays(results: list, repeats: int):
    replayed = list(results[0]['nights'])
    title = replayed[0] if len(replayed) == 1 else f'{len(replayed)} recorded nights summed'
    print(f'\n{title}, mean and sd over {repeats} runs')
    print(f'{"":<42}' + ''.join(f'{result["brain"]:>18}' for result in results))
    for key in results[0]['pooled']:
        print(f'{key:<42}' + ''.join(f'{shown(result["pooled"][key]):>18}' for result in results))
    if len(replayed) == 1:
        return
    key = 'hallway threats, own side first'
    print(f'\n{key}, per night')
    for name in replayed:
        print(f'{name:<42}' + ''.join(f'{shown(result["night_spread"][name][key]):>18}' for result in results))


def replayed_nights(args) -> list:
    if args.trace:
        return [Replayed(os.path.basename(args.trace), args.trace)]
    listed = nights.catalogue(args.nights)
    for night in listed:
        if not night.ends_known:
            print(f'{night.trace} is left out, where the night ended is not known', flush=True)
    return [Replayed(night.trace, nights.trace_path(night, args.nights), night.ends_at_sec)
            for night in listed if night.ends_known]


def main() -> int:
    parser = argparse.ArgumentParser(
        description='The same stimuli and the same recorded nights run through the FlyWire brain and through '
                    'controls: shuffles that keep every neuron\'s in-degree, out-degree and outgoing weights '
                    'but send each connection to a random target, the eyes swapped left for right, and the '
                    'camera inhibitors with their outgoing synapses cut.',
    )
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--trace', help='one recorded night to replay, named so the result can be reproduced')
    source.add_argument('--nights', metavar='FOLDER',
                        help=f'replay every night listed in FOLDER/{nights.CATALOGUE_NAME} up to where it ended')
    parser.add_argument('--seeds', type=int, nargs='+', default=[0, 1, 2],
                        help='uncalibrated shuffles to add when --brains is not given')
    parser.add_argument('--brains', nargs='+', default=None, metavar='NAME',
                        help='brains by name, as flynaf.brains resolves them, in place of the default set')
    parser.add_argument('--repeats', type=int, default=1,
                        help='how many times the night is replayed through each brain')
    parser.add_argument('--frames', type=int, default=40)
    parser.add_argument('--trials', type=int, default=8, help='stimulus trials per condition, 0 to skip them')
    parser.add_argument('--device', default='cpu', choices=('cpu', 'cuda'))
    parser.add_argument('--out', default=os.path.join(config.PROJECT_ROOT, 'logs', 'controls.json'))
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error('--repeats has to be at least 1')
    names = args.brains or [brains.FLYWIRE, *(f'shuffle {seed}' for seed in args.seeds),
                            'eyes swapped', 'inhibitors cut']
    try:
        chosen = [brains.profile(name) for name in names]
    except ValueError as exc:
        parser.error(str(exc))
    replayed = replayed_nights(args)
    if not replayed:
        parser.error('none of the listed nights has a known end to replay up to')
    print(f'replaying {", ".join(night.name for night in replayed)}', flush=True)

    record = provenance.stamp(vars(args), {f'night {night.name}': night.path for night in replayed})
    results = [measure(brain, args, replayed) for brain in chosen]
    if args.trials:
        print_stimuli(results, args.trials)
    print_replays(results, args.repeats)
    with open(args.out, 'w', encoding='utf-8') as handle:
        json.dump({'nights': [{'trace': night.name, 'until_sec': night.until_sec} for night in replayed],
                   'trials': args.trials, 'frames': args.frames, 'provenance': record, 'results': results},
                  handle, indent=1)
    print(f'\nsaved to {args.out}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
