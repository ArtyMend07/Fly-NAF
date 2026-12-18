import json

import pytest

from flynaf.scripts.analyze_nights import analyse, played_nights, reading, summary

SHUFFLES = ['matched 0', 'matched 1']


def _night(brain: str, survived: float, won: bool, status: str = 'complete') -> dict:
    return {'requested_brain': brain, 'survived_sec': survived, 'won': won, 'status': status}


def _nights(flywire: list, shuffled: list, rule: list) -> list:
    rows = [_night('FlyWire', s, w) for s, w in flywire]
    rows += [_night(SHUFFLES[index % 2], s, w) for index, (s, w) in enumerate(shuffled)]
    return rows + [_night('rule', s, w) for s, w in rule]


@pytest.mark.parametrize('low, high, expected', [
    (0.5, 3.0, 'helps'),
    (-3.0, -0.5, 'worse'),
    (-1.0, 2.0, 'no difference'),
])
def test_a_difference_is_read_by_where_its_interval_falls(low, high, expected):
    assert reading({'difference': (low + high) / 2, 'ci_low': low, 'ci_high': high}) == expected


def test_a_brain_that_survives_much_longer_reads_helps_and_one_that_does_not_reads_no_difference():
    long_nights = [(500.0 + offset, True) for offset in range(-10, 10)]
    short_nights = [(150.0 + offset, False) for offset in range(-10, 10)]
    same_nights = [(500.0 - offset, offset % 2 == 0) for offset in range(-10, 10)]

    result = analyse(_nights(long_nights, short_nights, same_nights), SHUFFLES, 'rule')

    assert result['flywire_against_the_shuffles']['survived_sec']['reading'] == 'helps'
    assert result['flywire_against_the_shuffles']['won']['reading'] == 'helps'
    assert result['flywire_against_the_baseline']['survived_sec']['reading'] == 'no difference'


def test_a_summary_counts_wins_and_survival():
    rows = [_night('rule', 100.0, False), _night('rule', 530.0, True), _night('rule', 300.0, False)]

    assert summary(rows) == {'nights': 3, 'won': 1, 'win_rate': pytest.approx(1 / 3),
                             'survived_mean_sec': pytest.approx(310.0),
                             'survived_sd_sec': pytest.approx(215.17, abs=0.01)}


def test_only_complete_nights_are_analysed(tmp_path):
    path = tmp_path / 'nights.jsonl'
    rows = [_night('FlyWire', 300.0, False), _night('FlyWire', 10.0, False, status='incomplete'),
            _night('rule', 200.0, False, status='wrong brain')]
    path.write_text(''.join(json.dumps(row) + '\n' for row in rows), encoding='utf-8')

    assert [row['survived_sec'] for row in played_nights(str(path))] == [300.0]


def test_a_night_judged_again_replaces_its_first_verdict(tmp_path):
    path = tmp_path / 'nights.jsonl'
    rows = [{**_night('FlyWire', 532.0, False), 'slot': 4}, {**_night('rule', 450.0, False), 'slot': 5},
            {**_night('FlyWire', 532.0, True), 'slot': 4, 'rejudged': True}]
    path.write_text(''.join(json.dumps(row) + '\n' for row in rows), encoding='utf-8')

    nights = played_nights(str(path))

    assert len(nights) == 2
    assert [night['won'] for night in nights if night['slot'] == 4] == [True]


def test_the_analysis_refuses_to_run_without_every_arm():
    with pytest.raises(ValueError):
        analyse([_night('FlyWire', 300.0, False)], SHUFFLES, 'rule')
