import dataclasses
import json
import math
import os
import re

from flynaf import config
from flynaf.neural.rewiring import scaled, shuffled_interior_targets, shuffled_targets
from flynaf.night.controls import eyes_swapped, inhibitors_cut, unwired
from flynaf.night.scheduled_drive import ScheduledExplore, ScheduledSearch
from flynaf.night.search_drive import ExploreDrive, SearchDrive

PROFILES_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'brain_profiles.json')
FLYWIRE = 'FlyWire'
RULE = 'rule'
WIRINGS = ('flywire', 'shuffled', 'shuffled_interior', 'unwired', 'inhibitors_cut', 'eyes_swapped', 'rule')
SHUFFLES = {'shuffle': 'shuffled', 'interior': 'shuffled_interior'}
CONNECTOMES = tuple(wiring for wiring in WIRINGS if wiring != 'rule')
RING_FIELDS = ('ring_resting_left', 'ring_resting_right', 'ring_sighting_left', 'ring_sighting_right')
_UNCALIBRATED_SHUFFLE = re.compile(r'(shuffle|interior) (\d+)$')


@dataclasses.dataclass(frozen=True)
class BrainProfile:
    name: str
    wiring: str
    seed: int | None = None
    weight_scale: float = 1.0
    ring_resting_left: float | None = None
    ring_resting_right: float | None = None
    ring_sighting_left: float | None = None
    ring_sighting_right: float | None = None
    look_interval_sec: float | None = None
    raise_interval_sec: float | None = None
    frame_sec: float | None = None

    def __post_init__(self):
        if self.wiring not in WIRINGS:
            raise ValueError(f'{self.name}: unknown wiring {self.wiring!r}, expected one of {WIRINGS}')
        if self.wiring in SHUFFLES.values() and self.seed is None:
            raise ValueError(f'{self.name}: a shuffled brain needs a seed')
        if self.weight_scale <= 0.0:
            raise ValueError(f'{self.name}: the weight scale has to be positive, got {self.weight_scale}')

    @property
    def is_connectome(self) -> bool:
        return self.wiring in CONNECTOMES


PROFILE_FIELDS = tuple(field.name for field in dataclasses.fields(BrainProfile))
BUILT_IN = {
    FLYWIRE: BrainProfile(FLYWIRE, 'flywire'),
    'unwired': BrainProfile('unwired', 'unwired'),
    'inhibitors cut': BrainProfile('inhibitors cut', 'inhibitors_cut'),
    'eyes swapped': BrainProfile('eyes swapped', 'eyes_swapped'),
}


def stored_payload(path: str = PROFILES_PATH) -> dict:
    if not os.path.isfile(path):
        return {'profiles': []}
    with open(path, encoding='utf-8') as handle:
        return json.load(handle)


def stored_profiles(path: str = PROFILES_PATH) -> dict:
    return {
        entry['name']: BrainProfile(**{name: entry[name] for name in PROFILE_FIELDS if name in entry})
        for entry in stored_payload(path)['profiles']
    }


def profile(name: str, path: str = PROFILES_PATH) -> BrainProfile:
    if name in BUILT_IN:
        return BUILT_IN[name]
    uncalibrated = _UNCALIBRATED_SHUFFLE.match(name)
    if uncalibrated:
        return BrainProfile(name, SHUFFLES[uncalibrated.group(1)], seed=int(uncalibrated.group(2)))
    stored = stored_profiles(path)
    if name in stored:
        return stored[name]
    known = sorted([*BUILT_IN, 'shuffle <seed>', 'interior <seed>', *stored])
    raise ValueError(f'no brain called {name!r}. Known: {", ".join(known)}. '
                     f'Calibrated brains are written to {path} by flynaf.scripts.calibrate_brains '
                     f'and flynaf.scripts.measure_fly_tempo.')


def store_profile(entry: dict, path: str = PROFILES_PATH):
    BrainProfile(**{name: entry[name] for name in PROFILE_FIELDS if name in entry})
    payload = stored_payload(path)
    others = [stored for stored in payload['profiles'] if stored['name'] != entry['name']]
    payload['profiles'] = sorted([*others, entry], key=lambda stored: stored['name'])
    with open(path, 'w', encoding='utf-8') as handle:
        json.dump(payload, handle, indent=1)
        handle.write('\n')


def rewiring_for(brain: BrainProfile):
    if brain.wiring == 'shuffled':
        return lambda weights, _neurons: scaled(shuffled_targets(weights, brain.seed), brain.weight_scale)
    if brain.wiring == 'shuffled_interior':
        return lambda weights, neurons: scaled(
            shuffled_interior_targets(weights, brain.seed, *boundary(neurons)), brain.weight_scale,
        )
    if brain.wiring == 'unwired':
        return unwired
    if brain.wiring == 'inhibitors_cut':
        return inhibitors_cut
    if not math.isclose(brain.weight_scale, 1.0):
        return lambda weights, _neurons: scaled(weights, brain.weight_scale)
    return None


def boundary(neurons) -> tuple:
    inputs = {index for indices in neurons.inputs.values() for index in indices}
    readouts = {index for indices in neurons.outputs.values() for index in indices}
    return sorted(inputs), sorted(readouts)


def build_engine(brain: BrainProfile, device: str = 'cpu', paced: bool = False):
    if brain.wiring == 'rule':
        from flynaf.night.rule_brain import RuleBrain
        frame_sec = brain.frame_sec if paced and brain.frame_sec else 0.0
        return RuleBrain(frame_sec)
    from flynaf.night.engine import ConnectomeEngine
    engine = ConnectomeEngine(device, rewire=rewiring_for(brain))
    if brain.wiring == 'eyes_swapped':
        engine.neurons = eyes_swapped(engine.neurons)
    return engine


def memory_dynamics(brain: BrainProfile):
    measured = {name: getattr(brain, name) for name in RING_FIELDS if getattr(brain, name) is not None}
    return dataclasses.replace(config.MEMORY_DYNAMICS, **measured)


def search_drive(brain: BrainProfile, sensory_span: int, rng=None):
    if brain.look_interval_sec is None:
        return SearchDrive(sensory_span)
    return ScheduledSearch(sensory_span, brain.look_interval_sec, rng)


def explore_drive(brain: BrainProfile, state, rng=None):
    if brain.raise_interval_sec is None:
        return ExploreDrive()
    return ScheduledExplore(state, brain.raise_interval_sec, rng)


def describe(brain: BrainProfile) -> dict:
    return dataclasses.asdict(brain)
