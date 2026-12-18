import json

import pytest

from flynaf import config
from flynaf.env.night_end import DARK, STATIC
from flynaf.scripts.run_nights import NIGHT_OVER, balanced_plan, finished_slots, outcome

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


@pytest.mark.parametrize('endings, won', [
    ((DARK,), True),
    ((DARK, STATIC), False),
    ((STATIC,), False),
])
def test_a_night_is_won_only_when_it_ends_dark_without_a_jumpscare(endings, won, tmp_path):
    played = outcome(_trace(tmp_path / 'trace.jsonl', *endings))

    assert played['status'] == 'complete'
    assert played['won'] is won
    assert played['survived_sec'] == pytest.approx(120.0, abs=0.2)
    assert played['hours_survived'] == pytest.approx(120.0 / (config.NIGHT_AUDIT.night_length_sec / 6), abs=0.01)
    assert played['brain'] == 'rule'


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
