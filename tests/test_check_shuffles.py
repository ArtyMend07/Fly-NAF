import numpy as np

from flynaf.scripts.check_shuffles import comparison

REFERENCE = (np.array([0, 2, 2, 1]), np.array([1, 1, 0, 2]), np.array([1.0, 2.0, 3.0, 4.0]))


def test_two_synapses_sent_to_one_target_merge_and_change_the_degrees_but_not_what_is_sent():
    merged = (np.array([2, 2, 1]), np.array([1, 0, 2]), np.array([3.0, 3.0, 4.0]))

    result = comparison(REFERENCE, merged, size=3, scale=1.0, inputs=[0], readouts=[1])

    assert result['merged into another synapse'] == 1
    assert result['neurons whose out-degree changed'] == 1
    assert result['neurons whose in-degree changed'] == 1
    assert result['largest change in what a neuron sends'] == 0.0
    assert result['share of boundary connections kept'] == 1.0


def test_a_synapse_moved_off_an_input_neuron_is_a_boundary_connection_lost():
    moved = (np.array([0, 2, 0, 1]), np.array([1, 1, 0, 2]), np.array([1.0, 2.0, 3.0, 4.0]))

    result = comparison(REFERENCE, moved, size=3, scale=1.0, inputs=[0], readouts=[1])

    assert result['share of boundary connections kept'] == 0.5
    assert result['self connections'] == 1


def test_a_scaled_copy_of_the_wiring_keeps_everything_once_its_scale_is_divided_out():
    reference = (np.array([0, 1, 2]), np.array([1, 2, 0]), np.array([1.0, 2.0, 3.0]))
    doubled = (reference[0], reference[1], reference[2] * 2.0)

    result = comparison(reference, doubled, size=3, scale=2.0, inputs=[0], readouts=[1])

    assert result['merged into another synapse'] == 0
    assert result['largest change in what a neuron sends'] == 0.0
    assert result['share of boundary connections kept'] == 1.0
