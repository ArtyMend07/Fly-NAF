import hashlib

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
