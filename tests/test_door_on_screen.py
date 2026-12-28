import asyncio

import numpy as np
import pytest

from flynaf import config
from flynaf.env import door_button
from flynaf.night import doors, lights
from flynaf.night.state import SensoryState
from flynaf.recording.telemetry import ConnectomeTelemetry

SIDE = 'left'
NOW = 100.0
MARGIN = config.VISION_DYNAMICS.door_button_colour_margin
DIM = 60.0


class Done:
    def wait(self, timeout=None):
        return True


class Door:
    def __init__(self, closed_on_screen, odd_reads=0):
        self.closed_on_screen = closed_on_screen
        self.odd_reads = odd_reads
        self.reads = 0
        self.presses = []

    def door_closed(self, side):
        self.reads += 1
        if self.closed_on_screen is None:
            return None
        if self.odd_reads:
            self.odd_reads -= 1
            return not self.closed_on_screen
        return self.closed_on_screen

    def press_left_door(self, state):
        self.presses.append(state)
        self.closed_on_screen = not self.closed_on_screen
        return Done()


@pytest.fixture(autouse=True)
def quick_reads(monkeypatch):
    async def no_wait(_seconds):
        return None
    monkeypatch.setattr(lights.asyncio, 'sleep', no_wait)


def looked_at(door, believed_closed, blind_until=0.0):
    state = SensoryState()
    state.door_closed[SIDE] = believed_closed
    state.blind_until[SIDE] = blind_until
    telemetry = ConnectomeTelemetry()
    matched = asyncio.run(doors.door_matches_belief(door, door, state, telemetry, SIDE, NOW))
    return matched, state, telemetry


@pytest.mark.parametrize('closed', [True, False])
def test_a_door_that_is_where_the_fly_believes_is_left_alone(closed):
    door = Door(closed_on_screen=closed)

    matched, _state, telemetry = looked_at(door, believed_closed=closed)

    assert matched is True
    assert door.presses == []
    assert telemetry.doors_found_wrong == 0


@pytest.mark.parametrize('believed', [True, False])
def test_a_door_found_the_other_way_on_screen_is_pressed_back_to_what_the_fly_believes(believed):
    door = Door(closed_on_screen=not believed)

    matched, state, telemetry = looked_at(door, believed_closed=believed)

    assert matched is False
    assert door.presses == [believed]
    assert door.closed_on_screen is believed
    assert state.door_closed[SIDE] is believed
    assert telemetry.doors_found_wrong == 1
    assert state.blind_until[SIDE] == NOW + config.DOOR_DYNAMICS.motion_settle_sec


def test_one_odd_reading_does_not_press_the_door():
    door = Door(closed_on_screen=True, odd_reads=1)

    matched, _state, _telemetry = looked_at(door, believed_closed=True)

    assert matched is True
    assert door.presses == []


def test_a_button_that_cannot_be_read_is_not_pressed():
    door = Door(closed_on_screen=None)

    matched, _state, _telemetry = looked_at(door, believed_closed=True)

    assert matched is True
    assert door.presses == []


def test_a_door_still_moving_is_not_read():
    door = Door(closed_on_screen=False)

    matched, _state, _telemetry = looked_at(door, believed_closed=True, blind_until=NOW + 1.0)

    assert matched is True
    assert door.reads == 0


@pytest.mark.parametrize('green, red, closed', [
    (DIM + MARGIN + 1.0, DIM, True),
    (DIM, DIM + MARGIN + 1.0, False),
    (DIM + MARGIN - 1.0, DIM, None),
    (DIM, DIM, None),
])
def test_the_button_is_closed_when_green_open_when_red_and_unknown_in_between(green, red, closed):
    pixels = np.zeros((4, 4, 4), dtype=np.uint8)
    pixels[..., 1] = green
    pixels[..., 2] = red

    assert door_button.reads_closed(pixels) is closed
