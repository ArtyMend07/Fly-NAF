import random

import pytest

from flynaf import config
from flynaf.night.memory import quickened
from flynaf.night.scheduled_drive import (
    SCHEDULE,
    ScheduledExplore,
    ScheduledSearch,
    happens,
    positive_mean,
)
from flynaf.night.state import SensoryState

SPAN = 1
DT = 1.0 / config.SIMULATION_PARAMS.target_fps
REFRACTORY = config.FORAGING_PARAMS.camera_refractory_sec


@pytest.mark.parametrize('mean', [0.0, -1.0])
def test_a_schedule_refuses_an_interval_that_is_not_positive(mean):
    with pytest.raises(ValueError):
        positive_mean(mean)


@pytest.mark.parametrize('available', [0.0, -0.1])
def test_nothing_happens_in_no_available_time(available):
    assert not happens(random.Random(0), available, 1.0)


def _search(mean_sec: float = 3.0, seed: int = 0) -> ScheduledSearch:
    return ScheduledSearch(SPAN, mean_sec, random.Random(seed))


def _update(search: ScheduledSearch, now: float, can_act: bool = True, left: float = 0.0):
    return search.update(0.0, left, 0.0, DT, now, can_act)


def test_the_scheduled_search_looks_on_its_schedule_before_the_guard_is_needed():
    search, now = _search(mean_sec=0.5), 0.0
    side = _update(search, now)
    while side is None:
        now += DT
        side = _update(search, now)

    assert search.reason == SCHEDULE
    assert now < config.SEARCH_DYNAMICS.starvation_sec


def test_scheduled_looks_come_at_the_mean_rate_of_the_time_free_to_look():
    mean_sec, duration_sec = 3.0, 3000.0
    search, now, scheduled = _search(mean_sec=mean_sec, seed=2), 0.0, 0
    while now < duration_sec:
        now += DT
        if _update(search, now) is not None and search.reason == SCHEDULE:
            scheduled += 1

    assert scheduled == pytest.approx(duration_sec / mean_sec, rel=0.1)


def test_time_the_fly_cannot_look_does_not_count_towards_the_schedule():
    search, now, scheduled = _search(mean_sec=3.0, seed=4), 0.0, 0
    while now < 3000.0:
        now += DT
        free = int(now / 10.0) % 2 == 0
        if _update(search, now, can_act=free) is not None and search.reason == SCHEDULE:
            scheduled += 1

    assert scheduled == pytest.approx(1500.0 / 3.0, rel=0.1)


def test_the_scheduled_search_picks_both_sides_over_many_looks():
    search, now, sides = _search(mean_sec=1.0, seed=3), 0.0, []
    while len(sides) < 200:
        now += DT
        side = _update(search, now)
        if side is not None and search.reason == SCHEDULE:
            sides.append(side)

    assert 60 < sides.count('left') < 140


def test_what_the_eye_saw_still_pulls_the_scheduled_search():
    search, now, side = _search(mean_sec=1e9), 0.0, None
    while side is None and now < 5.0:
        now += DT
        side = _update(search, now, left=SPAN)

    assert side == 'left'
    assert search.reason == 'evidence'


class _Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


def _explore(state: SensoryState, clock: _Clock, mean_sec: float) -> ScheduledExplore:
    return ScheduledExplore(state, mean_sec, random.Random(0), now=clock)


def _tick(explore: ScheduledExplore, clock: _Clock, frames: int = 1, fired: bool = False):
    for _ in range(frames):
        clock.now += DT
        explore.update(0.0, fired)


def test_the_scheduled_tablet_keeps_wanting_the_monitor_until_it_is_up():
    state, clock = SensoryState(), _Clock()
    explore = _explore(state, clock, mean_sec=0.1)
    _tick(explore, clock, frames=5)
    assert explore.wants_monitor
    _tick(explore, clock, frames=20)
    assert explore.wants_monitor

    state.camera_open = True
    _tick(explore, clock, frames=30)
    assert explore.spent


def test_the_scheduled_tablet_waits_out_the_refractory_after_the_tablet_comes_down():
    state, clock = SensoryState(camera_open=True), _Clock()
    explore = _explore(state, clock, mean_sec=0.1)
    _tick(explore, clock)
    state.camera_open = False
    _tick(explore, clock)
    lowered_at = clock.now

    while not explore.wants_monitor:
        _tick(explore, clock)

    assert clock.now >= lowered_at + quickened(REFRACTORY, 0.0)


def test_a_figure_on_the_tablet_holds_the_scheduled_drive_up():
    state, clock = SensoryState(camera_open=True), _Clock()
    explore = _explore(state, clock, mean_sec=1e9)
    _tick(explore, clock, frames=30, fired=True)

    assert explore.wants_monitor
