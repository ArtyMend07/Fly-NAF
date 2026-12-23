import math
import random

from flynaf import clock, config
from flynaf.night.memory import quickened
from flynaf.night.search_drive import ExploreDrive, SearchDrive

SIDES = ('left', 'right')
SCHEDULE = 'schedule'


def positive_mean(mean_available_sec: float) -> float:
    if mean_available_sec <= 0.0:
        raise ValueError('a schedule needs a positive mean interval, got %r' % mean_available_sec)
    return mean_available_sec


def happens(rng: random.Random, available_sec: float, mean_available_sec: float) -> bool:
    if available_sec <= 0.0:
        return False
    return rng.random() < 1.0 - math.exp(-available_sec / mean_available_sec)


class ScheduledSearch(SearchDrive):
    def __init__(self, sensory_span: int, mean_available_sec: float, rng: random.Random | None = None,
                 params=None):
        super().__init__(sensory_span, params)
        self._mean = positive_mean(mean_available_sec)
        self._rng = rng or random.Random()

    def update(self, membrane_diff: float, left_count: float, right_count: float, elapsed_sec: float,
               now: float, can_act: bool, recalled: float = 0.0, alert: float = 0.0,
               threat: float = 0.0, arousal: float = 0.0) -> str | None:
        chosen = super().update(0.0, left_count, right_count, elapsed_sec, now, can_act,
                                recalled, alert, threat, arousal)
        if chosen is not None or not can_act:
            return chosen
        if not happens(self._rng, elapsed_sec, self._mean):
            return None
        self.reason = SCHEDULE
        return self._commit(self._rng.choice(SIDES), now)


class ScheduledExplore(ExploreDrive):
    def __init__(self, state, mean_available_sec: float, rng: random.Random | None = None,
                 now=clock.now, params=None):
        super().__init__(params)
        self._state = state
        self._now = now
        self._mean = positive_mean(mean_available_sec)
        self._rng = rng or random.Random()
        self._refractory_sec = config.FORAGING_PARAMS.camera_refractory_sec
        self._last_update = None
        self._was_open = False
        self._ready_at = 0.0
        self._wanting = False

    def update(self, membrane: float, fired: bool, arousal: float = 0.0) -> float:
        now = self._now()
        elapsed = 0.0 if self._last_update is None else now - self._last_update
        self._last_update = now
        if self._state.camera_open:
            self._wanting = False
            self._was_open = True
        elif self._was_open:
            self._was_open = False
            self._ready_at = now + quickened(self._refractory_sec, arousal)
        available = not self._state.camera_open and now >= self._ready_at
        if available and not self._wanting and happens(self._rng, elapsed, self._mean):
            self._wanting = True
        return super().update(0.0, self._wanting or fired, arousal)
