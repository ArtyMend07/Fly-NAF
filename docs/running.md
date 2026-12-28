# Running Fly-NAF

## The connectome data

The simulation needs roughly 140 MB of FlyWire data that is deliberately not committed here. It comes from [eonsystemspbc/fly-brain](https://github.com/eonsystemspbc/fly-brain), which is where the neural engine this project builds on lives, and from the FlyWire annotation supplement.

`src/flynaf/config.py` resolves the data path relative to the parent of this repository, so the layout on disk has to look like this. The folder this repository sits in can have any name.

```
<parent folder>/
├── fly-brain/                  git clone https://github.com/eonsystemspbc/fly-brain
│   └── data/
│       ├── 2025_Connectivity_783.parquet     97 MB, signed synaptic weights
│       ├── 2025_Completeness_783.csv          4 MB, the neuron index
│       ├── soma_coordinates_783.csv          15 MB, FlyWire Codex positions for the 3D panel
│       └── brain_mesh_flywire.ply             1 MB, brain outline for the 3D panel
├── flywire_annotations/        git clone https://github.com/flyconnectome/flywire_annotations
│   └── supplemental_files/
│       └── Supplemental_file1_neuron_annotations.tsv   31 MB, cell type, side and super_class per neuron
└── Fly-NAF/                    this repository
```

Only two of those files ship inside the `fly-brain` clone. `soma_coordinates_783.csv` is the FlyWire Codex release at `https://storage.googleapis.com/flywire-data/codex/data/fafb/783/coordinates.csv.gz`, decompressed and renamed, and the panel looks each neuron up in it by root id. A file in any other layout is replaced by `fetch_data.py`, because an earlier copy with the right ids and unrelated coordinates drew every neuron in the place of another one (experiment 12). `brain_mesh_flywire.ply` is the FlyWire brain surface published by navis-flybrains, fetched at a fixed commit and checked against its hash. Only the panel reads either of them, and the panel draws the neurons without an outline when the mesh is missing.

The annotations file is also found if you keep it under `fly-brain/data/flywire_annotations/` instead. Only the three data files and the annotation TSV are read. Everything else in the `fly-brain` clone is ignored.

## Then why are those files not in the repository?

Three reasons, and the first one settles it on its own.

FlyWire's [terms of service](https://flywire.ai/tos) (version 1.5) put the edits and annotations of its community under CC BY-NC 4.0, which allows sharing with attribution but forbids commercial use. The connectivity dump the FlyWire paper points to is under CC BY 4.0 ([Zenodo record 10676866](https://zenodo.org/records/10676866)), and the Codex download page states no licence for the soma coordinates. The files this project reads come from that release as a whole, and a non commercial clause is an extra restriction the GPL v3 does not allow on top of it, so shipping them here would put two incompatible licences in the same repository.

The `flywire_annotations` supplement carries no licence file at all, so redistributing that one would be worse still.

And `2025_Connectivity_783.parquet` is 97 MB against a hard limit of 100 MB per file on GitHub, so it would stop working on whichever release grows it past that line.

## Setup

Someone with the game and no programming background needs three steps. Download this repository as a zip file from GitHub, unpack it, and double click `Fly-NAF.bat`. The first run installs uv if it is missing, prints the data licences and asks once whether to download roughly 140 MB of FlyWire data, then opens the launcher. It takes several minutes, because the packages include PyTorch, and later runs start at once.

The data lands in the folder that holds this repository, as described above. When git is installed the two data repositories are cloned, which lets `git pull` update them later. Without git they are downloaded as zip files, with the same result on disk. `--no-git` forces the zip route even when git is present.

For a developer the same thing is done from a terminal.

```bash
git clone <this repository> Fly-NAF
cd Fly-NAF
uv sync
uv run python -m flynaf.scripts.fetch_data
```

`fetch_data.py` prints the licences first, then fetches the two repositories and
downloads `soma_coordinates_783.csv` and `brain_mesh_flywire.ply` into place. It fetches, it never
redistributes. `--check` reports what is present without downloading anything, and `--yes` skips the licence prompt.

## Four ways in

Not everything here needs the game, and three of the four need no purchase at all.

**Watch night 3 in the browser.** Nothing to install. The page plays back the
night in the clip of the README as the brain replayed it, every spike of the 138,639
neurons, at https://artymend07.github.io/Fly-NAF/. The same page runs on your
machine without the data:

```bash
uv run python run.py --page
```

**Check what is in the loop.** Needs the data and nothing else, on any operating
system.

```bash
uv run python run.py --verify
```

**Replay a recorded night through the brain.** Needs the data. The night 3 from
the README clip ships as `examples/night-3.jsonl`, and the replay uses it until you
record a night of your own. No game, no Windows, no screen. This is the honest
way to confirm that a hallway reading reaches DNp01 and closes a door.

```bash
uv run python run.py --replay
```

**Play a night.** Needs the game installed. The launcher opens it for you.

```bash
uv run python run.py
```

## Calibration

The screen targets follow the game window. Once the game is the window in
front, its client rectangle is measured and every coordinate in `src/flynaf/config.py`
is treated as a position inside a 1280x720 reference layout and scaled onto it.
A window of a different size or in a different corner works without any
measuring. The game draws at 1280x720 whatever the display, and in fullscreen
it switches the display to that mode, so the reference layout and the screen
are the same thing there.

A minimised window is never measured, because Windows reports it as a small
rectangle far off screen. If the game is not in front when the night starts,
the coordinates are used exactly as written, which assumes a 1280x720 window at
the top left. The scripts below stay for that case, and for inspecting what
each region actually reads. Each one runs as a module, for example
`uv run python -m flynaf.scripts.select_roi`.

- `src/flynaf/scripts/select_roi.py` takes a screenshot and lets you drag the two hallway capture boxes.
- `src/flynaf/scripts/vision_calibrator.py` writes the measured values into `logs/`.
- `src/flynaf/scripts/debug_vision.py` shows live what each eye region is reading, and `src/flynaf/scripts/debug_camera.py` prints how many camera buttons the map region holds and whether that counts as the tablet being up.
- `src/flynaf/scripts/debug_reflex.py` shows the live contrast of both hallways against the threshold, and says whether a door would slam. Run it with a light held on, because a reading taken with the light off means nothing.
- `src/flynaf/scripts/measure_door_window.py`, given `left` or `right`, closes that door, lights the window and prints how far it strays from the closed-door reference. Run it once with the hallway empty and once with Bonnie or Chica outside, and set `closed_door_mse_threshold` between the two readings.
- `src/flynaf/scripts/debug_tablet.py`, given `1C`, records the camera with nothing in view and then prints the live drive it would send into the brain. That is how the span in `TabletVision` is fitted.

The camera references are not cached. At the start of every night the fly raises the tablet once, records a few seconds of CAM 1C while the curtain is closed, and lowers it again, which also stalls Foxy while it happens.

The eye references are captured once and cached in `logs/vision_reference/`,
alongside a fingerprint of the layout they were taken on. They are re-measured
automatically whenever the capture size, the capture point or the game window
changes, so a stale reference cannot be loaded silently.

## Changing how the fly behaves

The first run writes `tuning.toml` in the root of the repository. It exposes eight settings,
each with the range a measurement supports, and it explains what each one does.
A value outside its range is clamped and the clamp is reported when the run
starts.

`arousal_multiplier` and `subliminal_noise_hz` stop where the sweep in ADR 0013
stopped. Ten is not a bold setting for arousal, it is the documented seizure.
The LIF constants and the FlyWire root ids are deliberately not reachable from
that file, because they are the claim rather than a setting. Delete the file to
go back to the defaults.

## Running a night

```bash
uv run python run.py
```

On Windows, double-clicking `Fly-NAF.bat` does the same. `run.py` is the only
entry point, `src/flynaf/main.py` wires a night together and `src/flynaf/night/` holds its
parts. The traces are written by `src/flynaf/recording/` and played back by
`src/flynaf/replay/` (ADR 0024).

A launcher window opens with the two choices the game's menu offers, New Game
and Continue, and the night the save file is on. Picking one opens the game
through Steam, loads the brain, brings the game to the front and clicks that
option in the menu, so the night starts only once the brain is ready to play
it. A copy outside Steam is opened through `GameLauncher.executable` in
`src/flynaf/config.py`. `--new` and `--continue` do the same without the window.

The night ends by itself. When the power meter leaves the screen, after a
jumpscare, at 6 AM or when the power runs out, the fly stops pressing anything.
A jumpscare is then shown to the brain as what it is to a fly, something growing
over both eyes, and the panel shows both Giant Fibers answering before the run
ends (ADR 0021).

The menu clicks need two points measured once, `new_game_x`, `new_game_y`,
`continue_x` and `continue_y` in `GameLauncher`, in the same 1280x720 layout as
every other target. Until they are set, the launcher still opens the game and
brings it to the front, and the menu choice is left to you during the ten
seconds before the fly starts. The launcher never clicks a game it did not open
itself, because a game that was already running may be in the middle of a
night.

`--brain NAME` plays the night with another brain from `src/flynaf/brains.py` or `src/flynaf/brain_profiles.json`, such as `"matched 0"` or `rule`, and the trace and the report name the brain that played. `uv run python -m flynaf.scripts.run_nights` plays a batch of nights this way, writing the night into the save and closing the game after each one.

`--manual`, or the button at the bottom of the launcher, keeps the old flow. The
brain loads, the activity panel opens over the office, and a ten second
countdown starts. Go to the game and start a night inside that window. In every
case the fly then makes sure the tablet is down and takes over. Before that,
while the game loads, the network steps on its own until its activity has
settled, so the night does not start inside the recruitment wave of a brain
that was just switched on (ADR 0021).

The first run after a calibration change performs live calibration, which turns each hallway light on in turn to record what an empty hallway looks like, then closes that door for a moment to record the empty window behind it. **Both hallways have to be empty at that moment**, otherwise an animatronic gets recorded as the normal state and the fly stays blind for the rest of the night.

Every run writes a report to `logs/session_telemetry_*.txt` covering who decided each look, what the eye measured against the threshold, how long the eye drove the cluster, and how much of the night the inhibitors were active. One real report is kept at `docs/example-session-report.txt` so the format and the numbers can be read without running anything.

## The live activity panel

When the game runs in a window, the panel sits beside it at the height of the game, so one screen recording holds both. A window centred on the screen with no room left beside it is moved to the left edge first. It shows all 138,639 somata in their real anatomical positions, lit as they fire, between two readouts of the same clock. Above the brain is what the fly receives, the patch of each hallway, how far it differs from the reference against the threshold, and whether that input is driving the eye cluster, greyed out while the light on that side is off. Below it is a 20 second timeline of the input, the eye cluster spikes, DNp01, the door and the tablet.

When DNp01 fires, the panel traces the spike backwards through the synapses whose presynaptic neuron fired just before it, and replays that trace over the real neurons 150 times slower than simulated time, with a caption giving its depth in frames and simulated milliseconds and whether it reaches the eye cluster. Nothing on the panel is triggered by the game. Each element is a variable the simulation already holds, and ADR 0022 explains what the trace does and does not show.

A game that fills the screen gets the smaller overlay pinned over the office instead, and the full page is always served at `http://127.0.0.1:8770/` for any browser.

## Verifying what is in the loop

The claim at the top of the README is checkable without installing the game.

```bash
uv run python -m flynaf.scripts.verify_connectome
```

It prints the neuron count, the edge count, the coverage against the FlyWire annotations, the super class of every neuron left out, the dimensions of the matrix handed to the engine, how many rows were dropped before it, and the gain in force. It needs the connectome data in place and nothing else.

```bash
uv run python -m flynaf.scripts.measure_tablet_pathways
uv run python -m flynaf.scripts.find_motor_pathway --source LC9 --target DNp09
```

The first drives each tablet channel into the running engine with the inhibitors on and prints which descending neuron answers and on which frame, the table ADR 0026 rests on. The second prints the cheapest excitatory path between any two FlyWire cell types.

```bash
uv run python -m flynaf.scripts.measure_controls --trace examples/night-3-2026-10-16.jsonl
```

This one asks whether the wiring plays or the code around it does. It runs the same stimuli and the recorded night given through the FlyWire brain and through three controls borrowed from other projects in the awesome-fly list: the connectome shuffled so that every neuron keeps its in-degree, its out-degree and the weights it sends while each connection goes to a random target, as [drosophila-brain-mlx](https://github.com/Kisame76/drosophila-brain-mlx#does-the-wiring-matter) does; the eyes swapped left for right, as [Doodle Fly](https://github.com/dtecx/doodle-fly#is-it-really-playing) does; and the camera inhibitors with their outgoing synapses cut. On the night 3 of 2026-10-16 the FlyWire brain answered 7 of 8 hallway threats on the side of the threat, three shuffles answered 0, 3 and 3 and fired the Giant Fiber on 161 to 394 idle frames against 11, the swapped eyes answered all 7 on the wrong side, and with the inhibitors cut the Giant Fiber fired through the raised tablet. It takes about 35 minutes, and experiment 17 has the tables.

Those shuffles ran with the gain and the memory constants measured on the FlyWire brain. `uv run python -m flynaf.scripts.calibrate_brains` gives each shuffle its own, a factor on every weight that brings its resting activity within 30 percent of FlyWire's and ring constants measured on its own ring neurons, and stores it as a brain called `matched N`. `measure_controls --brains` then takes any brain by name, the calibrated shuffles and `rule`, a player with no connectome that answers the same input with fixed reflexes. Five calibrated shuffles answered 3.1 of the 8 threats on average against FlyWire's 7, while the rule answered all 8, since the threat count is the vision's own output. Experiment 21 has the tables, and experiment 22 sets out the live nights that compare FlyWire, three of those shuffles and the rule on how long each one lasts.

Every run also writes a trace to `logs/traces/`, one line per engine frame,
carrying the input the eyes produced and what the descending neurons did with
it. `uv run python -m flynaf.replay <trace>` feeds that input back through a real
engine and reports whether the giant fiber answers, how long it took and whether
it stayed quiet on idle frames.

Replay does not reproduce a night frame for frame, and it is not meant to. The
Poisson generator and the background noise are unseeded on purpose, because the
fly behaves stochastically. What holds across runs is the shape, and the report
says which parts of it count as a failure. Set `FLYNAF_RECORD=0` to turn
recording off.

A trace holds what the fly read and decided. Played with `run.py --frames`, a night also keeps the game window two to three times a second in `logs/frames/`, and

```bash
uv run python -m flynaf.scripts.audit_night 3
```

reads those frames next to the trace, for the night given: the power spent by the office, the tablet, each door and the lights, read off the HUD and minute by minute, whether anyone was at the window of each shut door, every stretch in which a door on screen was not where the fly believed it was, how much of the battery went where the HUD does not show it when the power ran out, and what each look at CAM 1C read. Each audit is saved to `logs/audits/` so nights can be compared, and ADR 0019 has the rules it uses.

The browser page is built from the same replay. `uv run python -m flynaf.replay.page record`
runs the bundled night through the engine and keeps every spike in
`examples/night-3-page/`, and the `pages` workflow publishes the panel with a player
on top. The page holds numbers only, no frame of the game, and the neuron positions
load in the visitor's browser straight from `flywire_annotations` and navis-flybrains,
so no FlyWire data is redistributed here.

## Tests

The tests run under pytest, which `uv sync` installs with ruff as development
dependencies.

```bash
uv run pytest
uv run pytest -m "not connectome"
uv run ruff check src run.py tests
```

Most of them stub out the vision and motor layers and finish in under a second.
`test_search_loop_wiring.py` plays scripted nights in real time and takes about
two minutes. `test_inhibition.py`, `test_pathways.py` and one test in
`test_spike_propagation.py` carry the `connectome` marker because they run the
real engine on the full connectome. They need the FlyWire data in place, take several minutes each, and are skipped
when the data is missing. The second command leaves them out.

Every push to `main` and every pull request runs the lint and the tests on a
Windows runner and on an Ubuntu 24.04 runner, the second with the CPU build of
PyTorch (ADR 0027). The FlyWire data cannot be redistributed, so the connectome
tests are skipped there and run only on a machine that holds the data.

## Where each decision is recorded

ADR 0017 covers the platform layer
and why Wayland is out, ADR 0018 covers the move from absolute screen pixels to
targets that follow the game window, ADR 0019 covers the trace format and what
replay does and does not prove, ADR 0020 covers which settings are exposed
for tuning and where their ranges come from, ADR 0021 covers the launcher
and why the game is measured only once it is in front, and ADR 0022 covers the
panel and the rule that only simulation variables drive it. ADR 0025 covers how
populations are named by cell type rather than pasted as ids, and ADR 0026 and
experiment 13 cover the tablet, Foxy and why DNp04 rather than the Giant Fiber
answers through it. ADR 0027 covers the `flynaf` package and the test pipeline,
and ADR 0028 covers the single clock every time step of a night is read from.
ADR 0011 and experiment 14 cover why the fly once reopened the door into Bonnie
and how the window behind a closed door is read now. Experiment 16 covers Freddy
and CAM 4B, and experiment 17 covers the controls and why the defensive state
now holds the door instead of driving the eye. Experiment 18 replays every look at the cove of two
recorded nights to show why the last look at a camera fades over 30 seconds.
Experiment 19 runs the look loop with no game on the FlyWire brain, on shuffled
wiring and on a brain without synapses, to find which part of the choice of
hallway depends on the wiring, and experiment 20 reads every saved hallway again
with the looming eye. Experiment 21 calibrates the shuffles the way the FlyWire
brain was calibrated and repeats experiments 17 and 19 with them and with a
player that has no connectome, and experiment 22 fixed the hundred live nights
that compare them before any was played.

| Version | Description | Author(s) | Date | Reviewer(s) | Review Date |
|---|---|---|---|---|---|
| 1.0 | Moved setup, calibration, the panel, the checks and the tests out of the README | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-12-28 | Not reviewed yet | |
