# ADR 0024: The Night Is A Package And Main Only Wires It

## Status
Accepted.

## Context
`src/main.py` had grown to 871 lines and held five unrelated things. It carried
the sensory state and the connectome engine, the calibration flow, the tablet
control, the three asynchronous loops that run a night, and the lifecycle of the
browser window that draws the panel. Every one of them was reached through
`main`, so the tests patched names inside it, and two pieces of process wide
state lived there as module globals, the hook that starts the night and the
session recorder. Reading the file to change one behaviour meant reading all of
them, and a change to the panel window could not be reviewed apart from a change
to the fly's decisions.

## Decision
The parts move into a package, `src/night/`, one module for each responsibility,
and `main.py` keeps only the wiring of a run and its entry function.

| Module | Holds |
|---|---|
| `night/state.py` | `SensoryState`, `MotorRefrac`, `SaccadeRequest` |
| `night/engine.py` | `ConnectomeEngine` |
| `night/motor.py` | `await_motor`, the wait on a motor command |
| `night/calibration.py` | the countdown, the game in front check, the eye reference capture and `calibrate` |
| `night/monitor.py` | `MonitorControl` and the tablet gesture confirmed on screen |
| `night/tasks.py` | the vision, saccade and engine loops and `observe_hallway` |
| `night/panel.py` | the browser window of the panel, its pinning, its focus handback and its shutdown |

The code moved unchanged. Names that other modules now import lost their leading
underscore, since an underscore promises that nothing outside the module uses
the name.

The two globals became arguments. `calibrate` and `saccade_task` receive the
hook that starts the night, and `engine_task` receives the session recorder, so
a test states what it feeds a loop instead of patching a variable in another
module. Both default to nothing, which keeps the loops usable without a
launcher and without a recording.

`ConnectomeEngine.num_neurons` replaces a reach into the engine's private
adapter.

## Consequences
`main.py` is 74 lines. A change to the fly's decisions touches `tasks.py` or
`monitor.py`, and a change to the window touches `panel.py`, so a reviewer sees
the one that matters.

The earlier records name the old places. `_engine_task`, `_saccade_task` and the
observation of a hallway are now in `night/tasks.py`, `MonitorControl` and its
recovery are in `night/monitor.py`, `_calibrate` is `calibrate` in
`night/calibration.py`, and `_launch_brain_view_window` and its shutdown are in
`night/panel.py`. ADR 0012, ADR 0015 and experiments 08 and 09 keep the names
they were written with.

`engine_task` is still a single long function. Splitting it needs its own
decision, because the door state it keeps in local variables is shared by the
release and the panic paths, and moving it without changing behaviour was the
constraint of this change.

The logger name of each message changed with its module. The log format does not
print it, so nothing visible changed.

### Amendment, 2026-11-05: the brain a night runs is chosen by name

Experiment 17 compared the FlyWire brain with shuffled copies only on a replayed night, because a live night could not run anything but `ConnectomeEngine`. The scripts built their controls by hand and the night built its engine, its ring memory and its two accumulators directly, so a control could not reach the game and the constants measured on FlyWire went with every brain.

[`flynaf/brains.py`](../../src/flynaf/brains.py) now resolves a brain by name into a `BrainProfile`, and `main.py` builds everything that depends on the brain from it. `FlyWire`, `unwired`, `inhibitors cut`, `eyes swapped` and `shuffle <seed>` are built in. A `matched <seed>` shuffle carries its own weight scale and ring constants, written by `flynaf.scripts.calibrate_brains`, and `rule` stands for a player with no connectome, written by `flynaf.scripts.measure_fly_tempo`. Both live in [`flynaf/brain_profiles.json`](../../src/flynaf/brain_profiles.json) with the measurement that produced them. `run.py --brain NAME` plays a night with any of them, and `flynaf.scripts.run_nights` plays many in a balanced random order.

`ConnectomeEngine` and the new `RuleBrain` in `night/rule_brain.py` share the readout indices through `NamedPopulations` in `night/neurons.py`, so the loops read both the same way. The rule fires the Giant Fiber of a side while that side's hallway is over the threshold and the tablet is down, DNp04 on a loom and DNp09 on a figure the tablet shows, and nothing else. Where the fly's choices come from its own fluctuations, the rule uses `ScheduledSearch` and `ScheduledExplore` in `scheduled_drive.py`, which look or raise the tablet at random, at the rate the FlyWire brain did per second it was free to, and keep the guard, the evidence and the refractory periods of the accumulators they replace. Live, the rule takes as long per frame as the fly took on the recorded nights.

`engine_task` takes the two accumulators as arguments, and the brain view stays off for the rule, which has no neurons to draw. The trace header and the session report name the brain.

### Amendment, 2026-12-23: the loose modules join packages

Eighteen modules sat directly under `src/flynaf/`, beside the packages. The night was split out of `main.py` module by module, and what already lay outside `main.py` stayed where it was. The move to `src/flynaf/` (ADR 0027) kept that layout, and the modules added since then were placed beside the ones they resembled. Ten of them have a clear owner and move there, with no change to what they do.

| Package | Modules |
|---|---|
| `flynaf/recording/` | `recorder.py`, `nights.py`, `telemetry.py` |
| `flynaf/replay/` | `playback.py`, which was `replay.py`, and `page.py`, which was `replay_page.py` |
| `flynaf/night/` | `search_drive.py`, `scheduled_drive.py`, `controls.py` |
| `flynaf/neural/` | `brain_adapter.py`, `graph_search.py` |

Recording and replay are two packages because the night writes through the first and the second runs the night's engine, so a single package would import the night and be imported by it.

`main.py`, `launcher.py`, `brains.py`, `config.py`, `tuning.py`, `overrides.py`, `provenance.py` and `clock.py` stay at the root. The first three assemble a run out of the packages, and the others serve all of them. `python -m flynaf.replay` still works, and the page is now built with `python -m flynaf.replay.page`. Records written before this date name the old paths.

`audit/hud.py` moves to `env/hud.py`. It reads the power meter, the buttons and the tablet off a frame of the game, and `env/night_end.py` needed it live, so `env` imported `audit` while `audit` imported `env`. Now `audit` depends on `env` and nothing in `env` depends on `audit`.

| Version | Description | Author(s) | Date | Reviewer(s) | Review Date |
|---|---|---|---|---|---|
| 1.0 | Recorded the split of main into the night package | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-09-30 | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-09-30 |
| 1.1 | Updated the monitor row after the office reference was retired | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-10-01 | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-10-01 |
| 1.2 | Let a night run any brain by name, calibrated shuffles and a rule with no connectome included | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-11-05 | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-11-05 |
| 1.3 | Moved ten loose modules into the recording, replay, night and neural packages | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-12-23 | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-12-23 |
| 1.4 | Moved the reading of the HUD into the env package, which ended the import cycle between env and audit | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-12-23 | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-12-23 |
