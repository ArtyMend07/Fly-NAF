import pytest
import torch

from flynaf.scripts.calibrate_brains import (
    ACTIVITY_BAND,
    CLOSE_ENOUGH,
    match_activity,
    next_scale,
)

NEURONS = 20_000


class ScaledActivityEngine:
    def __init__(self, active_at_unit_scale: float, exponent: float = 1.0):
        self._at_unit = active_at_unit_scale
        self._exponent = exponent
        self.synapses = torch.sparse_csr_tensor(
            torch.tensor([0, 1, 1]), torch.tensor([1]), torch.tensor([1.0]), (2, 2),
        )
        self.rebuilds = 0

    @property
    def scale(self) -> float:
        return float(self.synapses.values()[0])

    def rebuild(self, weights):
        self.synapses = weights
        self.rebuilds += 1

    def reset(self):
        return None

    def settle(self) -> bool:
        return True

    def step(self, _state, _now):
        active = min(NEURONS, round(self._at_unit * self.scale ** self._exponent))
        spikes = torch.zeros(1, NEURONS)
        spikes[0, :active] = 1.0
        return spikes


@pytest.mark.parametrize('at_unit_scale, exponent', [(9000.0, 1.0), (500.0, 1.0), (16000.0, 2.0), (3000.0, 1.0)])
def test_the_gain_search_brings_the_activity_to_the_target(at_unit_scale, exponent):
    engine = ScaledActivityEngine(at_unit_scale, exponent)

    matched = match_activity(engine, target=3000.0, frames=5)

    assert matched['within_band']
    assert abs(matched['chosen']['ratio'] - 1.0) <= max(CLOSE_ENOUGH, 0.1)
    assert engine.scale == pytest.approx(matched['chosen']['weight_scale'])


def test_a_brain_that_never_reaches_the_target_is_reported_outside_the_band():
    engine = ScaledActivityEngine(1.0)

    matched = match_activity(engine, target=3000.0, frames=5)

    assert not matched['within_band']
    assert abs(matched['chosen']['ratio'] - 1.0) > ACTIVITY_BAND


@pytest.mark.parametrize('scale, ratio, below, above, expected', [
    (1.0, 2.0, None, None, 0.5),
    (1.0, 0.5, None, None, 2.0),
    (0.5, 0.8, 0.5, 1.0, 0.5 ** 0.5),
])
def test_the_next_scale_halves_doubles_or_bisects(scale, ratio, below, above, expected):
    assert next_scale(scale, ratio, below, above) == pytest.approx(expected)
