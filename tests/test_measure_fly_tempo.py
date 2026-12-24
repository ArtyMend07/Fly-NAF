from dataclasses import replace
from datetime import datetime
from unittest.mock import patch

import pytest

from flynaf import config
from flynaf.scripts.measure_fly_tempo import (
    Frame,
    Look,
    available_time,
    looks_in,
    pooled,
    trace_of,
)

FORAGING = replace(config.FORAGING_PARAMS, light_activation_settle_sec=0.5, light_quiet_frames=5,
                   saccade_refractory_sec=2.0, camera_refractory_sec=4.0)
SIMULATION = replace(config.SIMULATION_PARAMS, target_fps=10)


def _night(seconds: int, tablet_up: set) -> list:
    return [Frame(float(t), t in tablet_up, 0.0) for t in range(seconds + 1)]


def test_only_the_time_the_fly_was_free_to_act_is_counted():
    with patch.object(config, 'FORAGING_PARAMS', FORAGING), patch.object(config, 'SIMULATION_PARAMS', SIMULATION):
        free = available_time(_night(10, tablet_up={3, 4}), [Look(0.0, True)])

    assert free == {'look_available_sec': 5.0, 'raise_available_sec': 3.0, 'raises': 1}


def test_a_look_the_guard_forced_is_not_the_brains(tmp_path):
    log = tmp_path / 'run_20261021_173233.log'
    log.write_text(
        '2026-10-21 17:33:00,500 [INFO] left light check, drift (search drive +1.03)\n'
        '2026-10-21 17:33:05,000 [INFO] right light check, guard (search drive -0.50)\n'
        '2026-10-21 17:33:06,000 [INFO] left hallway read 0 against a 40 threshold\n',
        encoding='utf-8',
    )

    looks = looks_in(str(log), datetime(2026, 10, 21, 17, 32, 50))

    assert looks == [Look(10.5, True), Look(15.0, False)]


def test_the_tempo_pools_every_night_before_dividing():
    nights = [
        {'seconds': 100.0, 'frames': 1000, 'brain_looks': 10, 'raises': 4,
         'look_available_sec': 40.0, 'raise_available_sec': 30.0},
        {'seconds': 300.0, 'frames': 3000, 'brain_looks': 30, 'raises': 6,
         'look_available_sec': 160.0, 'raise_available_sec': 70.0},
    ]

    tempo = pooled(nights)

    assert tempo['look_interval_sec'] == pytest.approx(5.0)
    assert tempo['raise_interval_sec'] == pytest.approx(10.0)
    assert tempo['frame_sec'] == pytest.approx(0.1)


def test_nights_without_a_raise_cannot_set_a_schedule():
    with pytest.raises(SystemExit):
        pooled([{'seconds': 60.0, 'frames': 540, 'brain_looks': 5, 'raises': 0,
                 'look_available_sec': 20.0, 'raise_available_sec': 30.0}])


def test_a_log_is_paired_with_the_trace_that_started_right_after_it(tmp_path):
    for name in ('trace_20261021_173100.jsonl', 'trace_20261021_173244.jsonl', 'trace_20261021_180000.jsonl'):
        (tmp_path / name).write_text('', encoding='utf-8')

    assert trace_of('logs/run_20261021_173233.log', str(tmp_path)).endswith('trace_20261021_173244.jsonl')
    with pytest.raises(SystemExit):
        trace_of('logs/run_20261021_190000.log', str(tmp_path))
