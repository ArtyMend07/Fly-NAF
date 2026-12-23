import gzip
import json

import pytest

from flynaf.recording import nights, recorder
from flynaf.replay.playback import frames_until
from flynaf.scripts.collect_nights import collected, compressed_copy
from flynaf.scripts.measure_controls import pooled


def _write_trace(path, frames: list, events: list = ()):
    rows = [{'kind': 'header', 'trace_version': 5}]
    rows += [{'kind': 'frame', 't': t, 'left_rate': 0.0} for t in frames]
    rows += [{'kind': 'event', 't': t, 'label': label, 'detail': detail} for t, label, detail in events]
    path.write_text(''.join(json.dumps(row) + '\n' for row in rows), encoding='utf-8')


def test_a_night_ends_at_its_first_night_over_event():
    events = [{'t': 12.0, 'label': 'game in front'}, {'t': 300.5, 'label': nights.NIGHT_OVER},
              {'t': 301.0, 'label': nights.NIGHT_OVER}]

    assert nights.ended_at(events) == 300.5


@pytest.mark.parametrize('events, audit, expected', [
    ([{'t': 90.0, 'label': nights.NIGHT_OVER}], {'hud_to': 95.0}, (90.0, nights.FROM_EVENT)),
    ([], {'hud_to': 95.0}, (95.0, nights.FROM_AUDIT)),
    ([], None, (None, None)),
    ([], {'hud_to': None}, (None, None)),
])
def test_the_end_comes_from_the_trace_before_the_frames(events, audit, expected):
    assert nights.end_of(events, audit) == expected


def test_the_stamp_is_the_same_for_a_trace_and_its_compressed_copy():
    assert nights.stamp_of('trace_20261021_221530.jsonl') == '20261021_221530'
    assert nights.stamp_of('logs/traces/trace_20261021_221530.jsonl.gz') == '20261021_221530'


def test_a_compressed_trace_reads_back_the_same_and_its_bytes_do_not_depend_on_when_it_was_made(tmp_path):
    trace = tmp_path / 'trace_20261021_221530.jsonl'
    _write_trace(trace, [1.0, 2.0])
    first, second = tmp_path / 'one', tmp_path / 'two'
    first.mkdir()
    second.mkdir()

    name = compressed_copy(str(trace), str(first))
    compressed_copy(str(trace), str(second))

    assert (first / name).read_bytes() == (second / name).read_bytes()
    assert recorder.load_trace(str(first / name)) == recorder.load_trace(str(trace))
    assert gzip.decompress((first / name).read_bytes()) == trace.read_bytes()


def test_a_collected_night_takes_its_end_and_number_from_the_audit_when_the_trace_has_no_event(tmp_path):
    trace = tmp_path / 'trace_20261021_221530.jsonl'
    _write_trace(trace, [1.0, 2.0, 3.0])
    audits = tmp_path / 'audits'
    audits.mkdir()
    (audits / 'audit_20261021_221530.json').write_text(json.dumps({'night': 4, 'hud_to': 2.5}), encoding='utf-8')
    out = tmp_path / 'nights'
    out.mkdir()

    night = collected(str(trace), str(audits), str(out))

    assert night == nights.RecordedNight('trace_20261021_221530.jsonl.gz', 4, 3, 2.5, nights.FROM_AUDIT)
    assert (out / 'audit_20261021_221530.json').is_file()


def test_the_catalogue_reads_back_what_was_written(tmp_path):
    listed = [nights.RecordedNight('trace_a.jsonl.gz', 4, 10, 2.5, nights.FROM_AUDIT),
              nights.RecordedNight('trace_b.jsonl.gz', None, 7, None, None)]

    nights.write_catalogue(listed, {'commit': 'abc'}, str(tmp_path))

    assert nights.catalogue(str(tmp_path)) == listed
    assert [night.ends_known for night in listed] == [True, False]


def test_a_replay_stops_at_the_end_of_the_night():
    frames = [{'t': 1.0}, {'t': 2.0}, {'t': 2.5}, {'t': 9.0}]

    assert frames_until(frames, 2.5) == frames[:3]
    assert frames_until(frames, None) == frames


def test_the_nights_are_summed_run_by_run_and_a_median_is_not():
    replays = {
        'a': [{'hallway threats, own side first': 3, 'median reflex latency (frames)': 4}] * 2,
        'b': [{'hallway threats, own side first': 5, 'median reflex latency (frames)': 6},
              {'hallway threats, own side first': 1, 'median reflex latency (frames)': 2}],
    }

    assert pooled(replays, 0) == {'hallway threats, own side first': 8}
    assert pooled(replays, 1) == {'hallway threats, own side first': 4}
