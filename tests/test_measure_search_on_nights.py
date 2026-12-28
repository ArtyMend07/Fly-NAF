from flynaf import config
from flynaf.night.search_drive import SearchDrive
from flynaf.scripts.measure_search_on_nights import LONG_WAIT_SEC, described, looks_on

FRAME_SEC = 1.0 / config.SIMULATION_PARAMS.target_fps
TABLET_UP_UNTIL_SEC = config.SEARCH_DYNAMICS.starvation_sec + 10.0


def _night(seconds: float) -> list:
    return [{'t': step * FRAME_SEC, 'eye_membrane_diff': 0.0,
             'camera_open': step * FRAME_SEC < TABLET_UP_UNTIL_SEC, 'arousal': 0.0}
            for step in range(int(seconds / FRAME_SEC))]


def test_no_look_starts_while_the_tablet_is_up_and_the_guard_takes_the_first_one_after():
    reasons, waits = looks_on(_night(TABLET_UP_UNTIL_SEC + 5.0), SearchDrive(100))

    assert reasons['guard'] >= 1
    assert max(waits) >= TABLET_UP_UNTIL_SEC


def test_the_summary_counts_the_long_waits_and_the_share_of_the_guard():
    result = described({'drift': 3, 'guard': 1}, [5.0, 12.0, LONG_WAIT_SEC + 2.0], minutes=1.0)

    assert result['looks'] == 4
    assert result['guard share'] == 0.25
    assert result[f'waits over {LONG_WAIT_SEC:g} s'] == 1
    assert result['longest wait (s)'] == LONG_WAIT_SEC + 2.0
