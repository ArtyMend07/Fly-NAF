import time

import pytest

from flynaf import brains, config
from flynaf.night.rule_brain import RuleBrain
from flynaf.night.state import SensoryState
from flynaf.replay.playback import FrameInput
from flynaf.scripts.measure_controls import NightWatch

TABLET_UP = config.SIMULATION_PARAMS.base_sensory_rate_hz


def _fired(brain: RuleBrain, state: SensoryState) -> set:
    spikes = brain.step(state, 0.0)[0]
    populations = {**brain.neurons.inputs, **brain.neurons.outputs}
    return {name for name, indices in populations.items() if name != 'explore' and spikes[indices].any()}


@pytest.mark.parametrize('state, expected', [
    (SensoryState(), set()),
    (SensoryState(left_rate=1.0), {'eye_left', 'giant_fiber_left'}),
    (SensoryState(right_rate=0.4), {'eye_right', 'giant_fiber_right'}),
    (SensoryState(left_rate=1.0, cam_inhib=TABLET_UP), {'eye_left'}),
    (SensoryState(cam_inhib=TABLET_UP, tablet_drive={'loom_size_left': 0.5}), {'looming_escape_left'}),
    (SensoryState(cam_inhib=TABLET_UP, tablet_drive={'figure_right': 0.5}), {'explore_right'}),
    (SensoryState(cam_inhib=TABLET_UP, tablet_drive={'figure_left': 0.0}), set()),
])
def test_the_rule_answers_only_what_its_own_input_shows(state, expected):
    assert _fired(RuleBrain(), state) == expected


def test_the_rule_counts_the_frames_each_eye_was_driven():
    brain = RuleBrain()
    for state in (SensoryState(left_rate=1.0), SensoryState(left_rate=1.0), SensoryState(right_rate=1.0)):
        brain.step(state, 0.0)

    assert brain.frames == 3
    assert brain.driven_frames == {'left': 2, 'right': 1}


def test_the_rule_has_no_drift_and_settles_at_once():
    brain = RuleBrain()

    assert brain.settle()
    brain.step(SensoryState(left_rate=1.0), 0.0)
    assert brain.eye_membrane_diff == 0.0
    assert brain.explore_membrane == 0.0


def _night(*threats: str) -> list:
    frames = []
    for side in threats:
        frames += [FrameInput({})] * 3
        frames += [FrameInput({f'{side}_rate': 1.0})] * 4
    return frames + [FrameInput({})]


def test_the_rule_answers_every_hallway_threat_of_a_replayed_night_on_its_own_side():
    brain, watch = RuleBrain(), NightWatch()
    for recorded in _night('left', 'right', 'left', 'right', 'left'):
        state = SensoryState(left_rate=recorded.left_rate, right_rate=recorded.right_rate)
        watch(brain, recorded, brain.step(state, recorded.t))

    assert watch.answers == {'own side first': 5, 'other side first': 0, 'both at once': 0, 'unanswered': 0}


def test_a_paced_rule_takes_as_long_per_frame_as_the_fly_it_stands_in_for():
    brain = RuleBrain(frame_sec=0.05)
    started = time.perf_counter()
    for _ in range(4):
        brain.step(SensoryState(), 0.0)

    assert time.perf_counter() - started >= 0.2


@pytest.mark.parametrize('paced, frame_sec', [(True, 0.108), (False, 0.0)])
def test_only_a_live_rule_is_paced(paced, frame_sec):
    rule = brains.BrainProfile('rule', 'rule', frame_sec=0.108)

    assert brains.build_engine(rule, paced=paced)._frame_sec == frame_sec
