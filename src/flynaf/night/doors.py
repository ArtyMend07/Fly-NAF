import logging

from flynaf import config
from flynaf.night.lights import keeps_disagreeing
from flynaf.night.memory import DefensiveState
from flynaf.night.motor import await_motor
from flynaf.night.state import MotorRefrac, SensoryState

_log = logging.getLogger(__name__)

SIDES = ('left', 'right')


async def door_matches_belief(vision, controller, state: SensoryState, telemetry, side: str, now: float) -> bool:
    believed = state.door_closed[side]
    if now < state.blind_until[side]:
        return True
    if not await keeps_disagreeing(lambda: vision.door_closed(side), believed):
        return True
    if state.door_closed[side] != believed:
        return True
    _log.warning('the %s door button reads %s on screen while the fly believes it %s, pressing it again',
                 side, 'open' if believed else 'closed', 'closed' if believed else 'open')
    telemetry.record_door_found_wrong(side, believed)
    await await_motor(getattr(controller, f'press_{side}_door')(believed))
    state.blind_until[side] = max(state.blind_until[side], now + config.DOOR_DYNAMICS.motion_settle_sec)
    return False


class DoorControl:
    def __init__(self, controller, telemetry, state: SensoryState, defence: DefensiveState | None = None):
        dynamics = config.DOOR_DYNAMICS
        self._controller = controller
        self._telemetry = telemetry
        self._state = state
        self._defence = defence or DefensiveState()
        self._hold_leak = dynamics.hold_leak_per_frame
        self._release_threshold = dynamics.release_threshold
        self._motion_settle = dynamics.motion_settle_sec
        self._nominal_fps = config.SIMULATION_PARAMS.target_fps
        self._motor_sec = config.FORAGING_PARAMS.motor_refractory_sec
        self._refrac = MotorRefrac()
        self.closed = {side: False for side in SIDES}
        self._closed_at = {side: 0.0 for side in SIDES}
        self._renewed_at = {side: 0.0 for side in SIDES}
        self._alarm_camera = {side: None for side in SIDES}
        self._alarm_at = {side: 0.0 for side in SIDES}
        self._calm_at = {side: None for side in SIDES}
        self._hold = {side: 0.0 for side in SIDES}
        self._moving = {side: None for side in SIDES}

    def refractory(self, side: str, now: float) -> bool:
        return now <= getattr(self._refrac, side)

    def on_giant_fiber(self, side: str, now: float) -> bool:
        if self._tablet_in_the_way():
            return False
        moved = self.slam(side, now, 'giant fiber') is not None
        setattr(self._refrac, side, now + self._motor_sec)
        return moved

    def slam(self, side: str, now: float, cause: str, camera: str | None = None):
        self._hold[side] = 1.0
        self._renewed_at[side] = now
        self._calm_at[side] = None
        if camera is not None:
            self._alarm_camera[side] = camera
            self._alarm_at[side] = now
        if self.closed[side]:
            _log.info('%s %s fired behind the closed door, hold renewed', side, cause)
            self._telemetry.record_door_hold_renewed(side, cause)
            return None
        _log.warning('%s %s fired, door closed', side, cause)
        self._telemetry.record_door_panic(side, cause)
        self.closed[side] = True
        self._state.door_closed[side] = True
        self._closed_at[side] = now
        return self._press(side, close=True, now=now)

    def update(self, now: float, frame_elapsed: float):
        decay = self._hold_leak ** (frame_elapsed * self._nominal_fps)
        for side in SIDES:
            self._shade_moving_door(side, now)
            if not self.closed[side]:
                continue
            self._hold[side] *= decay
            if self._held(side, now):
                continue
            if self._calm_at[side] is None:
                self._calm_at[side] = now
            if self._tablet_in_the_way() or not self._verified_clear(side):
                continue
            self._release(side, now)

    def _held(self, side: str, now: float) -> bool:
        return max(self._hold[side], self._defence.level(now, side)) >= self._release_threshold

    def _tablet_in_the_way(self) -> bool:
        return self._state.camera_open or self._state.tablet_seen

    def _verified_clear(self, side: str) -> bool:
        if self._state.cleared_at[side] <= self._renewed_at[side]:
            return False
        camera = self._alarm_camera[side]
        return camera is None or self._state.view_cleared_at.get(camera, 0.0) > self._alarm_at[side]

    def _release(self, side: str, now: float):
        held = now - self._closed_at[side]
        waited = now - self._calm_at[side]
        camera = self._alarm_camera[side]
        seen = f'the hallway and camera {camera}' if camera else 'the hallway'
        _log.info('%s escape drive and defensive state decayed and the last looks found %s empty, '
                  'door released after %.1fs', side, seen, held)
        self._telemetry.record_door_release(side, held, waited)
        self._alarm_camera[side] = None
        self.closed[side] = False
        self._state.door_closed[side] = False
        self._calm_at[side] = None
        self._press(side, close=False, now=now)

    def _shade_moving_door(self, side: str, now: float):
        moving = self._moving[side]
        if moving is None:
            return
        self._state.blind_until[side] = now + self._motion_settle
        if moving.is_set():
            self._moving[side] = None

    def _press(self, side: str, close: bool, now: float):
        action = f'trigger_{side}_door' if close else f'open_{side}_door'
        done = getattr(self._controller, action)()
        self._moving[side] = done
        self._state.blind_until[side] = now + self._motion_settle
        return done
