import time

import torch

from flynaf import config
from flynaf.night.neurons import NamedPopulations, NeuronMap
from flynaf.night.state import SensoryState

SIDES = ('left', 'right')
OUTPUT_UNITS = (
    'giant_fiber_left', 'giant_fiber_right', 'looming_escape_left', 'looming_escape_right',
    'explore_left', 'explore_right', 'orientation_left', 'orientation_right',
)
INPUT_UNITS = ('eye_left', 'eye_right')


def unit_map() -> NeuronMap:
    outputs = {name: [index] for index, name in enumerate(OUTPUT_UNITS)}
    outputs['explore'] = outputs['explore_left'] + outputs['explore_right']
    inputs = {name: [len(OUTPUT_UNITS) + index] for index, name in enumerate(INPUT_UNITS)}
    return NeuronMap(inputs, outputs)


def answers(state: SensoryState, side: str) -> dict:
    seen = getattr(state, f'{side}_rate') > 0.0
    tablet_down = state.cam_inhib <= 0.0
    return {
        f'eye_{side}': seen,
        f'giant_fiber_{side}': seen and tablet_down,
        f'looming_escape_{side}': state.tablet_drive.get(f'loom_size_{side}', 0.0) > 0.0,
        f'explore_{side}': state.tablet_drive.get(f'figure_{side}', 0.0) > 0.0,
    }


class RuleBrain(NamedPopulations):
    def __init__(self, frame_sec: float = 0.0):
        self.neurons = unit_map()
        self._frame_sec = frame_sec
        self._unit = {name: indices[0] for name, indices in {**self.neurons.inputs, **self.neurons.outputs}.items()
                      if len(indices) == 1}
        self.num_neurons = len(OUTPUT_UNITS) + len(INPUT_UNITS)
        self.synapses = None
        self.frame_dt = 1.0 / config.SIMULATION_PARAMS.target_fps
        self.eye_membrane_diff = 0.0
        self.explore_membrane = 0.0
        self.frames = 0
        self.driven_frames = dict.fromkeys(SIDES, 0)
        self.warmup_activity = []

    @property
    def sensory_span(self) -> int:
        return 1

    def step(self, state: SensoryState, current_time: float) -> torch.Tensor:
        started = time.perf_counter()
        self.frames += 1
        units = torch.zeros(1, self.num_neurons)
        for side in SIDES:
            fired = answers(state, side)
            if fired[f'eye_{side}']:
                self.driven_frames[side] += 1
            for name, on in fired.items():
                if on:
                    units[0, self._unit[name]] = 1.0
        time.sleep(max(0.0, self._frame_sec - (time.perf_counter() - started)))
        return units

    def reset(self):
        return None

    def settle(self) -> bool:
        self.warmup_activity = [0]
        return True
