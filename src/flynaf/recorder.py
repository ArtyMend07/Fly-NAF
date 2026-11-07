import glob
import gzip
import json
import logging
import os
import threading
from datetime import datetime

from flynaf import config

_log = logging.getLogger(__name__)

TRACE_VERSION = 5


TRACES_FOLDER = os.path.join(config.PROJECT_ROOT, 'logs', 'traces')


def default_path() -> str:
    os.makedirs(TRACES_FOLDER, exist_ok=True)
    stamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    return os.path.join(TRACES_FOLDER, 'trace_%s.jsonl' % stamp)


def latest_trace(folder: str = TRACES_FOLDER) -> str | None:
    dated = glob.glob(os.path.join(folder, 'trace_[0-9]*.jsonl'))
    traces = sorted(path for path in dated if os.path.getsize(path) > 0)
    return traces[-1] if traces else None


def _settings() -> dict:
    simulation = config.SIMULATION_PARAMS
    foraging = config.FORAGING_PARAMS
    search = config.SEARCH_DYNAMICS
    return {
        'arousal_multiplier': simulation.arousal_multiplier,
        'base_sensory_rate_hz': simulation.base_sensory_rate_hz,
        'steps_per_frame': simulation.steps_per_frame,
        'target_fps': simulation.target_fps,
        'subliminal_noise_hz': foraging.subliminal_noise_hz,
        'mse_threshold': foraging.mse_threshold,
        'starvation_sec': search.starvation_sec,
    }


def _rounded(drive: dict) -> dict:
    return {name: round(float(level), 4) for name, level in drive.items()}


class SessionRecorder:
    def __init__(self, path: str | None = None, enabled: bool = True, brain: dict | None = None):
        self.enabled = enabled
        self.path = path or default_path()
        self.frames = 0
        self._lock = threading.Lock()
        self._handle = None
        if not self.enabled:
            return
        self._handle = open(self.path, 'w', encoding='utf-8')
        self._write({
            'kind': 'header',
            'trace_version': TRACE_VERSION,
            'recorded_at': datetime.now().isoformat(timespec='seconds'),
            'connectome': os.path.basename(config.CONNECTIVITY_PARQUET),
            'settings': _settings(),
            'brain': brain or {'name': 'FlyWire', 'wiring': 'flywire'},
        })

    def _write(self, payload: dict):
        if self._handle is None:
            return
        self._handle.write(json.dumps(payload, separators=(',', ':')) + '\n')

    def frame(self, elapsed: float, state, engine, spikes_left: bool, spikes_right: bool,
              left_mse: float, right_mse: float, camera_open: bool):
        if not self.enabled:
            return
        with self._lock:
            self.frames += 1
            self._write({
                'kind': 'frame',
                't': round(elapsed, 4),
                'left_rate': round(float(state.left_rate), 4),
                'right_rate': round(float(state.right_rate), 4),
                'cam_inhib': round(float(state.cam_inhib), 2),
                'left_mse': round(float(left_mse), 1),
                'right_mse': round(float(right_mse), 1),
                'camera_open': bool(camera_open),
                'gf_left': bool(spikes_left),
                'gf_right': bool(spikes_right),
                'escape_left': bool(state.l_escape),
                'escape_right': bool(state.r_escape),
                'explore_spike': bool(state.explore_spike),
                'door_left': bool(state.door_closed['left']),
                'door_right': bool(state.door_closed['right']),
                'tablet_camera': state.tablet_camera,
                'tablet_drive': _rounded(state.tablet_drive),
                'hallway_drive': _rounded(state.hallway_drive),
                'arousal': round(float(state.arousal), 3),
                'eye_membrane_diff': round(float(engine.eye_membrane_diff), 4),
                'explore_membrane': round(float(engine.explore_membrane), 4),
            })

    def event(self, elapsed: float, label: str, detail: str = ''):
        if not self.enabled:
            return
        with self._lock:
            self._write({
                'kind': 'event',
                't': round(elapsed, 4),
                'label': label,
                'detail': detail,
            })

    def close(self):
        if self._handle is None:
            return
        with self._lock:
            self._handle.close()
            self._handle = None
        _log.info('trace written to %s (%d frames)', self.path, self.frames)


def open_trace(path: str):
    if path.endswith('.gz'):
        return gzip.open(path, 'rt', encoding='utf-8')
    return open(path, 'r', encoding='utf-8')


def load_trace(path: str) -> tuple:
    header, frames, events = {}, [], []
    with open_trace(path) as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            payload = json.loads(line)
            kind = payload.get('kind')
            if kind == 'header':
                header = payload
            elif kind == 'frame':
                frames.append(payload)
            elif kind == 'event':
                events.append(payload)
    return header, frames, events
