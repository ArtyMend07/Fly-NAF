import json

import pytest
import torch

from flynaf import brains, config
from flynaf.neural.rewiring import scaled
from flynaf.night.neurons import NeuronMap
from flynaf.night.scheduled_drive import ScheduledExplore, ScheduledSearch
from flynaf.night.search_drive import ExploreDrive, SearchDrive


def _matched(name: str = 'matched 0', **fields) -> dict:
    return {'name': name, 'wiring': 'shuffled', 'seed': 0, 'weight_scale': 0.5,
            'ring_resting_left': 1.0, 'ring_resting_right': 2.0,
            'ring_sighting_left': 10.0, 'ring_sighting_right': 20.0, **fields}


@pytest.mark.parametrize('name, wiring', [
    ('FlyWire', 'flywire'),
    ('unwired', 'unwired'),
    ('inhibitors cut', 'inhibitors_cut'),
    ('eyes swapped', 'eyes_swapped'),
])
def test_the_built_in_brains_resolve_by_name(name, wiring, tmp_path):
    assert brains.profile(name, str(tmp_path / 'none.json')).wiring == wiring


def test_an_uncalibrated_shuffle_keeps_the_flywire_scale_and_its_seed(tmp_path):
    brain = brains.profile('shuffle 7', str(tmp_path / 'none.json'))

    assert (brain.wiring, brain.seed, brain.weight_scale) == ('shuffled', 7, 1.0)
    assert brains.memory_dynamics(brain) == config.MEMORY_DYNAMICS


def test_an_unknown_brain_names_what_is_available(tmp_path):
    with pytest.raises(ValueError, match='FlyWire'):
        brains.profile('a fly I never calibrated', str(tmp_path / 'none.json'))


def test_a_stored_profile_round_trips_and_replaces_its_older_entry(tmp_path):
    path = str(tmp_path / 'profiles.json')
    brains.store_profile(_matched(weight_scale=0.9), path)
    brains.store_profile(_matched(calibration={'activity_ratio': 1.02}), path)

    stored = json.loads(open(path, encoding='utf-8').read())['profiles']
    assert len(stored) == 1
    assert stored[0]['calibration'] == {'activity_ratio': 1.02}
    assert brains.profile('matched 0', path).weight_scale == 0.5


@pytest.mark.parametrize('entry', [
    _matched(wiring='a wiring nobody wrote'),
    _matched(seed=None),
    _matched(weight_scale=0.0),
])
def test_a_profile_that_could_not_be_built_is_refused_before_it_is_stored(entry, tmp_path):
    path = tmp_path / 'profiles.json'
    with pytest.raises(ValueError):
        brains.store_profile(entry, str(path))
    assert not path.exists()


def test_a_calibrated_brain_reads_its_own_ring_constants(tmp_path):
    path = str(tmp_path / 'profiles.json')
    brains.store_profile(_matched(), path)
    memory = brains.memory_dynamics(brains.profile('matched 0', path))

    assert (memory.ring_resting_left, memory.ring_sighting_right) == (1.0, 20.0)
    assert memory.orientation_sec == config.MEMORY_DYNAMICS.orientation_sec


def test_scaling_multiplies_every_weight_and_keeps_the_wiring():
    dense = torch.tensor([[0.0, 2.0], [-1.0, 0.0]])
    weights = dense.to_sparse_csr()

    rescaled = scaled(weights, 0.25)

    assert torch.equal(rescaled.to_dense(), dense * 0.25)
    assert torch.equal(rescaled.col_indices(), weights.col_indices())
    assert scaled(weights, 1.0) is weights


def test_only_a_brain_with_a_schedule_gets_the_scheduled_drives():
    state = object()
    flywire = brains.BUILT_IN[brains.FLYWIRE]
    rule = brains.BrainProfile('rule', 'rule', look_interval_sec=4.0, raise_interval_sec=20.0)

    assert type(brains.search_drive(flywire, 10)) is SearchDrive
    assert type(brains.explore_drive(flywire, state)) is ExploreDrive
    assert isinstance(brains.search_drive(rule, 1), ScheduledSearch)
    assert isinstance(brains.explore_drive(rule, state), ScheduledExplore)


def test_the_rule_brain_is_built_without_the_connectome():
    engine = brains.build_engine(brains.BrainProfile('rule', 'rule'))

    assert engine.synapses is None
    assert not brains.BrainProfile('rule', 'rule').is_connectome


def test_an_interior_shuffle_is_named_by_its_seed():
    brain = brains.profile('interior 3')

    assert (brain.wiring, brain.seed) == ('shuffled_interior', 3)
    assert brains.rewiring_for(brain) is not None


def test_the_boundary_holds_every_input_and_every_readout_neuron():
    neurons = NeuronMap(inputs={'eye_left': [3, 1], 'inhibitors_left': [7]},
                        outputs={'giant_fiber_left': [9], 'explore': [9, 12]})

    assert brains.boundary(neurons) == ([1, 3, 7], [9, 12])
