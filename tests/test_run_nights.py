import json

import cv2
import numpy as np
import pytest

from flynaf import config
from flynaf.env import frame_recorder
from flynaf.env.night_end import DARK, STATIC
from flynaf.scripts import run_nights
from flynaf.scripts.run_nights import (
    NIGHT_OVER,
    balanced_plan,
    finished_slots,
    judged_win,
    outcome,
    rejudged,
)

BRAINS = ['FlyWire', 'matched 0', 'rule']


def test_every_block_of_the_plan_holds_each_brain_once():
    order = balanced_plan(BRAINS, nights_per_brain=6, seed=11)

    assert len(order) == 18
    for start in range(0, len(order), len(BRAINS)):
        assert sorted(order[start:start + len(BRAINS)]) == sorted(BRAINS)


def test_the_same_seed_gives_the_same_order_and_another_seed_another():
    assert balanced_plan(BRAINS, 6, seed=1) == balanced_plan(BRAINS, 6, seed=1)
    assert balanced_plan(BRAINS, 6, seed=1) != balanced_plan(BRAINS, 6, seed=2)


PLAYED_WITH = {'looming_eye': 1, 'target_fps': 10}


def _trace(path, *endings: str, brain: str = 'rule', seconds: float = 120.0):
    lines = [{'kind': 'header', 'brain': {'name': brain}, 'settings': PLAYED_WITH}]
    lines += [{'kind': 'frame', 't': 10.0 + step * 0.1} for step in range(int(seconds * 10) + 1)]
    lines += [{'kind': 'event', 't': 10.0 + seconds, 'label': NIGHT_OVER, 'detail': ending} for ending in endings]
    path.write_text(''.join(json.dumps(line) + '\n' for line in lines), encoding='utf-8')
    return str(path)


@pytest.fixture
def frames(tmp_path, monkeypatch):
    folder = tmp_path / 'frames'
    folder.mkdir()
    monkeypatch.setattr(run_nights.frame_recorder, 'frames_folder', lambda _trace: str(folder))
    return folder


def _save_frame(folder, elapsed: float, clock: bool):
    params = config.NIGHT_END
    frame = np.full((720, 1280, 3), 4, dtype=np.uint8)
    if clock:
        frame[:] = 0
        top, bottom = params.clock_text_rows
        left, right = params.clock_text_columns
        frame[top + 40:bottom - 40, left + 60:right - 60] = 255
    cv2.imwrite(str(folder / frame_recorder.frame_name(elapsed)), frame)


@pytest.mark.parametrize('save_advanced, six_am, won', [
    (True, None, True),
    (None, True, True),
    (False, True, True),
    (True, False, True),
    (False, False, False),
    (None, None, None),
])
def test_a_win_needs_the_save_or_the_screen_to_show_six_am(save_advanced, six_am, won):
    assert judged_win(save_advanced, six_am) is won


def test_a_night_that_reached_six_am_is_won_even_when_it_ended_in_a_white_flash(frames, tmp_path):
    _save_frame(frames, 135.0, clock=True)

    played = outcome(_trace(tmp_path / 'trace.jsonl', DARK, STATIC))

    assert played['status'] == 'complete'
    assert played['six_am_on_screen'] is True
    assert played['won'] is True
    assert played['survived_sec'] == pytest.approx(120.0, abs=0.2)
    assert played['hours_survived'] == pytest.approx(120.0 / (config.NIGHT_AUDIT.night_length_sec / 6), abs=0.01)
    assert played['brain'] == 'rule'


def test_the_card_that_opens_the_night_is_not_taken_for_six_am(frames, tmp_path):
    _save_frame(frames, 2.0, clock=True)
    _save_frame(frames, 135.0, clock=False)

    played = outcome(_trace(tmp_path / 'trace.jsonl', DARK, STATIC))

    assert played['six_am_on_screen'] is False
    assert played['won'] is False


def test_a_save_moved_to_the_next_night_counts_as_a_win(tmp_path):
    assert outcome(_trace(tmp_path / 'trace.jsonl', DARK, STATIC), save_advanced=True)['won'] is True


def test_nights_already_played_are_judged_again_from_their_frames(frames, tmp_path):
    _trace(tmp_path / 'trace.jsonl', DARK, STATIC)
    _save_frame(frames, 135.0, clock=True)
    results = tmp_path / 'results.jsonl'
    results.write_text(json.dumps({'slot': 4, 'status': 'complete', 'won': False, 'trace': 'trace.jsonl'}) + '\n',
                       encoding='utf-8')

    rows = rejudged(str(results), str(tmp_path))

    assert [(row['slot'], row['won'], row['rejudged']) for row in rows] == [(4, True, True)]


def test_a_night_keeps_the_settings_it_was_played_with(tmp_path):
    assert outcome(_trace(tmp_path / 'trace.jsonl', DARK))['settings'] == PLAYED_WITH


def test_a_night_with_no_ending_is_incomplete(tmp_path):
    played = outcome(_trace(tmp_path / 'trace.jsonl'))

    assert played['status'] == 'incomplete'
    assert played['won'] is None


def test_only_complete_nights_count_as_played(tmp_path):
    results = tmp_path / 'results.jsonl'
    rows = [{'slot': 0, 'status': 'complete'}, {'slot': 1, 'status': 'incomplete'},
            {'slot': 1, 'status': 'complete'}, {'slot': 2, 'status': 'wrong brain'}]
    results.write_text(''.join(json.dumps(row) + '\n' for row in rows), encoding='utf-8')

    assert sorted(finished_slots(str(results))) == [0, 1]
    assert finished_slots(str(tmp_path / 'none.jsonl')) == {}
