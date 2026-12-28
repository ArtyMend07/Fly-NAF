import json

import pytest

from flynaf.scripts.brain_fingerprint import recorded_inputs
from flynaf.scripts.compare_brain_versions import COMPARED, verdict


def _digest(**changed) -> dict:
    return {**dict.fromkeys(COMPARED, 'same'), **changed}


def _trace(tmp_path, frames: list) -> str:
    path = tmp_path / 'trace.jsonl'
    rows = [{'kind': 'header', 'trace_version': 3}] + [{'kind': 'frame', **frame} for frame in frames]
    rows.append({'kind': 'event', 'name': 'night over'})
    path.write_text(''.join(json.dumps(row) + '\n' for row in rows), encoding='utf-8')
    return str(path)


@pytest.mark.parametrize('reference, another_seed, identical, conclusive', [
    (_digest(), _digest(spikes='other'), True, True),
    (_digest(membranes='other'), _digest(spikes='other'), False, True),
    (_digest(), _digest(), True, False),
])
def test_a_match_counts_only_when_another_seed_changes_the_digests(reference, another_seed, identical, conclusive):
    result = verdict(_digest(), reference, another_seed)

    assert result['identical_to_reference'] is identical
    assert result['conclusive'] is conclusive


def test_the_verdict_names_what_differs():
    result = verdict(_digest(), _digest(weights='scaled', total_spikes=1), _digest(spikes='other'))

    assert result['differs_in'] == ['weights', 'total_spikes']
    assert result['another_seed_differs_in'] == ['spikes']


def test_the_input_is_the_recorded_frames_with_missing_fields_read_as_nothing(tmp_path):
    trace = _trace(tmp_path, [
        {'left_rate': 50.0, 'cam_inhib': 1.0, 'tablet_drive': {'loom_size_left': 2.0}},
        {'right_rate': None, 'gf_left': True},
    ])

    assert recorded_inputs(trace) == [
        {'left_rate': 50.0, 'right_rate': 0.0, 'cam_inhib': 1.0,
         'tablet_drive': {'loom_size_left': 2.0}, 'hallway_drive': {}},
        {'left_rate': 0.0, 'right_rate': 0.0, 'cam_inhib': 0.0, 'tablet_drive': {}, 'hallway_drive': {}},
    ]


def test_the_input_stops_at_the_frames_asked_for(tmp_path):
    trace = _trace(tmp_path, [{'left_rate': float(rate)} for rate in range(5)])

    assert [frame['left_rate'] for frame in recorded_inputs(trace, frames=2)] == [0.0, 1.0]


def test_a_trace_without_frames_is_refused(tmp_path):
    with pytest.raises(ValueError):
        recorded_inputs(_trace(tmp_path, []))
