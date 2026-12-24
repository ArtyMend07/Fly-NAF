from flynaf.scripts.measure_look_choice import LONG_WAIT_SEC, summary


def _look(side: str, reason: str = 'drift', waited: float = 2.0) -> dict:
    return {'side': side, 'reason': reason, 'waited_sec': waited}


def _answer(sighted: str, next_side, reason='memory') -> dict:
    return {'sighted': sighted, 'giant_fiber': True, 'next': next_side, 'reason': reason, 'waited_sec': 2.6}


def test_side_switches_are_counted_inside_each_run_and_never_across_two():
    runs = [
        {'idle': [_look('left'), _look('right')], 'sightings': []},
        {'idle': [_look('right'), _look('right'), _look('left', 'guard', LONG_WAIT_SEC + 1.0)], 'sightings': []},
    ]

    result = summary(runs)

    assert result['idle side switches'] == '2 of 3'
    assert result['idle looks by guard'] == 1
    assert result[f'idle waits over {LONG_WAIT_SEC:g} s'] == 1
    assert result['idle longest wait (s)'] == LONG_WAIT_SEC + 1.0


def test_a_sighting_with_no_next_look_is_counted_apart_from_the_returns():
    runs = [{'idle': [], 'sightings': [_answer('left', 'left'), _answer('right', 'left'), _answer('right', None, None)]}]

    result = summary(runs)

    assert result['next look back to the sighted side'] == '1 of 2'
    assert result['next looks that never came'] == 1
    assert result['back after a left sighting'] == '1 of 1'
    assert result['back after a right sighting'] == '0 of 1'
