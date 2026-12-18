import hashlib
import os

from flynaf import config, provenance


def test_a_file_hash_matches_the_hash_of_its_bytes(tmp_path):
    path = tmp_path / 'trace.jsonl'
    content = b'{"kind":"header"}\n' * 70_000
    path.write_bytes(content)

    assert provenance.file_sha256(str(path)) == hashlib.sha256(content).hexdigest()


def test_a_stamp_names_the_source_the_arguments_the_inputs_and_the_settings(tmp_path):
    trace = tmp_path / 'night.jsonl'
    trace.write_text('{}\n', encoding='utf-8')

    stamp = provenance.stamp({'seeds': [0, 1]}, {'trace': str(trace)})

    assert stamp['arguments'] == {'seeds': [0, 1]}
    assert stamp['inputs']['trace']['sha256'] == provenance.file_sha256(str(trace))
    assert set(stamp) >= {'measured_at', 'commit', 'uncommitted_changes', 'settings'}
    assert stamp['settings']['SIMULATION_PARAMS']['arousal_multiplier'] == \
        config.SIMULATION_PARAMS.arousal_multiplier


def test_a_stamp_names_how_the_hallway_eye_reads():
    stamp = provenance.stamp({})

    assert stamp['settings']['HALLWAY_VISION']['looming'] == config.HALLWAY_VISION.looming


def test_a_path_inside_the_project_is_recorded_relative_to_it():
    inside = os.path.join(config.PROJECT_ROOT, 'docs', 'experiments', 'data', 'x.json')

    assert provenance.portable(inside) == 'docs/experiments/data/x.json'


def test_a_path_outside_the_project_keeps_only_its_file_name(tmp_path):
    outside = str(tmp_path / 'scratch' / 'controls.json')

    assert provenance.portable(outside) == 'controls.json'
    assert provenance.portable([outside, 'shuffle 0', 3]) == ['controls.json', 'shuffle 0', 3]


def test_the_stamped_arguments_carry_no_absolute_path(tmp_path):
    stamp = provenance.stamp({'profiles': str(tmp_path / 'brain_profiles.json'), 'repeats': 3})

    assert stamp['arguments'] == {'profiles': 'brain_profiles.json', 'repeats': 3}
