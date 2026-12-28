import json

import numpy as np
import pytest

from flynaf import config
from flynaf.audit import trace_panel

PARAMS = config.NIGHT_CLIP
ESCAPE = PARAMS.lanes[0]
AROUSAL = next(lane for lane in PARAMS.lanes if lane.style == 'level')


def _row(second, **values):
    return {'kind': 'frame', 't': second, **values}


def test_only_frame_lines_are_read_from_a_trace(tmp_path):
    path = tmp_path / 'trace.jsonl'
    lines = [{'kind': 'header'}, _row(1.0), {'kind': 'event', 't': 2.0}, _row(3.0)]
    path.write_text('\n'.join(json.dumps(line) for line in lines) + '\n', encoding='utf-8')
    assert [row['t'] for row in trace_panel.recorded_frames(str(path))] == [1.0, 3.0]


@pytest.mark.parametrize('row, lane, expected', [
    (_row(0, escape_left=False, escape_right=True), ESCAPE, 1.0),
    (_row(0, escape_left=False, escape_right=False), ESCAPE, 0.0),
    (_row(0), ESCAPE, 0.0),
    (_row(0, arousal=0.4), AROUSAL, 0.4),
    (_row(0, arousal=3.0), AROUSAL, 1.0),
    (_row(0, arousal=None), AROUSAL, 0.0),
])
def test_a_lane_reads_its_keys_from_a_recorded_frame(row, lane, expected):
    assert trace_panel.lane_value(row, lane) == pytest.approx(expected)


def test_the_panel_fills_the_height_of_the_game_beside_it():
    assert trace_panel.panel([], 10.0, 400).shape == (400, PARAMS.panel_width, 3)


def test_a_spike_is_drawn_in_its_lane_colour_and_an_old_one_is_not():
    recent = trace_panel.panel([_row(9.0, escape_left=True)], 10.0, 400)
    stale = trace_panel.panel([_row(10.0 - PARAMS.panel_window_sec - 1, escape_left=True)], 10.0, 400)
    colour = np.array(ESCAPE.colour, dtype=np.uint8)
    assert (recent == colour).all(axis=2).any()
    assert not (stale == colour).all(axis=2).any()
