# Fly-NAF

[![tests](https://github.com/ArtyMend07/Fly-NAF/actions/workflows/tests.yml/badge.svg)](https://github.com/ArtyMend07/Fly-NAF/actions/workflows/tests.yml)

A whole-brain *Drosophila melanogaster* connectome simulation that plays Five Nights at Freddy's 1.

![A night 3 played by the fly, the game on the left and its brain on the right](docs/media/night-3.gif)

Night 3 from midnight to 5 AM, sped up. The game is on the left and the fly's brain is on the right, every dot a neuron lit as it fires.

138,639 of the 139,255 proofread neurons in the FlyWire 783 connectome run as leaky integrate-and-fire units, wired by the measured synaptic weights. That is 99.56% of the brain, and the ones left out are almost all sensory afferents rather than interneurons. Nothing else is subset. The screen is fed into the fly's visual clusters, and the mouse is driven by reading its descending neurons.

## Best run so far

The fly reached 5 AM on night 3 with 9% of the power left, and Foxy got in
before 6. That is the night in the clip above, and the video is at
https://www.youtube.com/watch?v=R4Ogbf33Gfo.

## What the fly actually does

Four behaviours come out of the network, and each one is a different pathway.

**Slamming a door.** The hallway is captured while the light is on, which the fly confirms by reading the light button on screen, and compared against the views of that hallway recorded empty at midnight, lit, flickering and dark. A frame that is far from all of them drives the corresponding eye cluster at full rate, every LPLC2 and LC4 neuron on that side, that excitation propagates through the real connectivity, and when DNp01, the Giant Fiber, crosses its own firing threshold the door closes. Measured on this machine, the neuron needs seven to nine engine frames of sustained input to answer, which is why a driven eye gets twelve frames of light. With `looming_eye = 1` in `tuning.toml` the hallway is read the way the tablet reads a camera instead. The share of the window that differs from the empty views drives LPLC2 in proportion to its size and LC4 for the frame in which it appeared, the two features the Giant Fiber sums in flies, where LPLC2 supplies the whole size component and LC4 the velocity ([Ache et al. 2019](https://doi.org/10.1016/j.cub.2019.01.079)). A change across most of the window, the tablet's static or another window over the game, drives only the MeTu4 wide-field neurons, since LPLC2 ignores wide-field motion and a plain change of brightness ([Klapoetke et al. 2017](https://pmc.ncbi.nlm.nih.gov/articles/PMC7457385/)). The network then decides how much is enough. Bonnie in the doorway is answered about a third of a second later than at full rate, every saved detection of an animatronic at a door still reaches LPLC2, and of the 70 saved detections that were static, another window, a camera view or the office panned, 66 no longer do (experiment 20). An eye that stays quiet for four frames ends the look, since no recorded threat ever left it quiet that long before DNp01 answered (ADR 0012). The door stays shut while the fly can still see the threat. With the door closed the light still reaches the window, where Bonnie casts a shadow and Chica stands, and the eye reads that window on its own against the lit view of the empty window behind a closed door, so a dark window never passes for an empty one. A threat still there fires DNp01 again and renews the hold, and the door only reopens once the hold and any defensive state on that side have decayed and the latest look at that side, taken with the light confirmed on, came back empty (ADR 0011, experiment 14). A door shut from the tablet also waits for a view of that camera in which DNp04 stayed silent, because Foxy never shows in the hallway light.

![Chica at the right window, DNp01 fires and the right door closes](docs/media/door-on-chica.gif)

Chica is at the right window. The panel reports DNp01 on the right firing, traces the spike back to the eye cluster, and the door comes down.

**Checking a hallway.** The difference in membrane potential between the left and right eye populations is a slow spontaneous signal the network produces on its own, with a lag-1 autocorrelation of 0.97. It is accumulated to a bound together with what the last look revealed and a per-side habituation term, and whichever side wins gets looked at. A fourth term is a memory of where a figure was last seen. A lit figure in a hallway also drives MeTu4 on that side, which reaches the ER3d and ER3p ring neurons of the ellipsoid body through the bulb (MeTu4 to TuBu03, TuBu04 and TuBu05 to ER3, all on the same side). Flies keep the position of a vanished object for a few seconds and need these ring neurons to do it (Neuser et al. 2008, Kuntz et al. 2012), and the trace is a cGMP signal in their output branches (Kuntz et al. 2017). Here the ring spikes of each side, above their resting rate, write a trace that fades over four seconds, and the left trace minus the right one pulls the next look toward the side where the figure was. The resting rate and the burst a sighting produces were measured on the engine with `measure_orientation_pathway.py`. There is one starvation guard, a clock that forces a look at a hallway left unwatched for thirty seconds, and every look it causes is counted separately in the session report so its share stays visible.

**Raising the monitor.** DNp09's own subthreshold membrane potential is accumulated the same way. A real spike raises the tablet outright, and the tablet comes down when that drive fades rather than when a timer expires.

Raising the tablet also drives the GABAergic inhibitor clusters at full rate, which silences the Giant Fiber, so no door reflex can fire through the tablet, exactly as no door button can be pressed in the game. Whether the tablet is up is read off the screen, by counting the eleven camera buttons of the map, and the fly believes a raise or a lowering only once the map has appeared or gone (ADR 0015).

**Watching the cameras.** The tablet opens on Pirate Cove, CAM 1C, or on the corner of the east hall, CAM 4B, whichever side the search drive leans to. What differs from that camera as it looked at the start of the night is routed by how much of the view changed, the size tuning the lobula already has. A small change, Foxy peeking or Freddy in the corner, drives LC9 and LC31a, the lobula columns that feed DNp09 and are used by flies to pursue a moving object, and leaves the fly vigilant for about half a minute, raising the tablet sooner and coming back to that camera more often. The same arousal shortens how long either door can go without a look, and a door overdue for one goes before the tablet. A large change on CAM 1C that is also new since the last look at it, a look the eye forgets over about half a minute, Foxy coming out of the curtain or the cove left empty, also drives LPLC2 and LC4, and DNp04, a looming escape neuron the inhibitors barely reach, fires on it. A Foxy who stays out of the curtain is still seen and keeps the fly vigilant, but on the following looks he is no longer new and stops driving the escape. The fly drops the tablet and closes the left door, and the escape leaves a defensive state that holds that door for about twenty seconds, close to the time flies take to settle after a looming shadow, each escape adding the same amount as each shadow does in their model (Gibson et al. 2015), and after that until a look at the cove in which DNp04 stays silent. While that state holds the door it also draws the camera choice to its side, so the cove is watched more, and the tablet always goes down on the camera it was raised on, since the game reopens it on the last one and CAM 2A shown with Foxy out of the cove sends him running. A camera knocked out by an animatronic on the move drives the MeTu4 wide-field neurons instead and turns the next look towards that side's door. The west hall, CAM 2A, is only ever shown from behind a left door that is already shut. Foxy reaches the door 1.7 seconds after CAM 2A shows him, which no escape can beat, but while the defensive state from an escape on the cove still holds the door shut, a DNp09 spike on the cove follows him there, the game sends him at once, and he bangs on the door and goes back behind the curtain instead of the door waiting up to 25 seconds for him. Measured on the engine, each channel wakes its own descending neuron and never the other, and the Giant Fiber stays silent while the tablet is up (ADR 0026, experiments 13 and 16).

![Foxy peeking out of Pirate Cove, the tablet drops and the left door closes](docs/media/foxy-from-the-cove.gif)

Foxy is peeking out of the curtain on CAM 1C. The fly drops the tablet and the left door is shut before he runs. The clip predates the routing by size, and a peek like this one now leaves the fly vigilant without closing the door.

## What this is not

There is no policy, no reward, no training and no learning whatsoever. The connectome is fixed at what FlyWire measured. Every constant in `src/flynaf/config.py` was fitted against measurements of the simulated network rather than chosen by feel.

One thing is not a measurement. `arousal_multiplier` in `src/flynaf/config.py` multiplies every weight in the matrix by 3, standing in for the neuromodulatory tone a brain in a body would have. The sign and the topology are untouched, the gain is uniform, and no edge is treated differently from any other, but the magnitude is not what FlyWire recorded.

FlyWire maps the brain and stops at the neck. There is no ventral nerve cord here, so the descending neurons are read where they leave the brain rather than driving a simulated body.

## Requirements

- Windows, or Linux on an X11 session. Wayland cannot work, because screen capture, synthetic pointer input and a click-through window are all unavailable to a Wayland client. On Linux the game itself would run under Wine or Proton, but that path has only been exercised against a live X11 server without the game present, as ADR 0017 describes; a full night through Wine or Proton has not been run yet.
- Nothing but Python is needed for the two inspection paths below. Those run on macOS too.
- Nothing to install by hand on Windows. `Fly-NAF.bat` installs [uv](https://docs.astral.sh/uv/) if it is missing, and uv then fetches Python 3.11 and the packages.
- Five Nights at Freddy's 1, running windowed at 1280x720.
- A CUDA GPU is optional. On CPU the engine settles around 3.6 frames per second, which the timing constants account for.

## The connectome data is not in this repository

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

The data lands in the folder that holds this repository, as described below. When git is installed the two data repositories are cloned, which lets `git pull` update them later. Without git they are downloaded as zip files, with the same result on disk. `--no-git` forces the zip route even when git is present.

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
night in the clip above as the brain replayed it, every spike of the 138,639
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
the clip ships as `examples/night-3.jsonl`, and the replay uses it until you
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

The first run writes `tuning.toml` next to this file. It exposes eight settings,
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

The claim at the top of this file is checkable without installing the game.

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

A trace holds what the fly read and decided. Played with `run.py --frames`, a night also keeps the game window about three times a second in `logs/frames/`, and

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
two minutes. Two of them, `test_inhibition.py` and `test_pathways.py`, carry the
`connectome` marker because they run the real engine on the full connectome.
They need the FlyWire data in place, take several minutes each, and are skipped
when the data is missing. The second command leaves them out.

Every push to `main` and every pull request runs the lint and the tests on a
Windows runner and on an Ubuntu 24.04 runner, the second with the CPU build of
PyTorch (ADR 0027). The FlyWire data cannot be redistributed, so the connectome
tests are skipped there and run only on a machine that holds the data.

## Documentation

`docs/adr/` holds the architecture decisions in Michael Nygard's format, each one carrying the measurement that drove it, and `docs/experiments/` holds the investigations, including the failures. ADR 0006 explains why inhibition is done with GABAergic clusters rather than a boolean flag, and experiment 03 covers the LPLC2 to DNp01 escape pathway the door reflex rides on.

For the parts of this README that are new, ADR 0017 covers the platform layer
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

## Licensing and credits

This project is licensed under the GNU General Public License version 3 or any later version, in `LICENSE`.

It has to be. Two files under `src/flynaf/neural/` are adapted from `code/run_pytorch.py` in [eonsystemspbc/fly-brain](https://github.com/eonsystemspbc/fly-brain). `models.py` carries the LIF neuron with alpha synapses, the delay buffer and the surrogate gradient, and `data_loader.py` carries the connectome loading. That repository is licensed under GPL version 2 or any later version, so this one inherits it, and version 3 is taken under the "or later" clause. The data files also come from its `data` folder.

Everything else here is original. An audit of all twenty source files against the upstream project found no meaningful overlap outside those two.

The fly in the launcher is the NeuroMechFly body model from [NeLy-EPFL/flygym](https://github.com/NeLy-EPFL/flygym), built from a micro-CT scan of an adult female fly and licensed under Apache 2.0, which the GPL v3 can include. `src/flynaf/scripts/build_fly_model.py` downloads its simplified meshes at a fixed commit, poses them in the neutral stance and writes `src/flynaf/env/assets/neuromechfly.bin.gz`, and the Apache licence travels with it as `src/flynaf/env/assets/LICENSE-neuromechfly.txt`. The brain outline in the panel comes from [navis-flybrains](https://github.com/navis-org/navis-flybrains), GPL v3, made from the FAFB tissue mask, and is downloaded rather than committed. `src/flynaf/env/assets/CHANGES-neuromechfly.txt` states what was changed from the original meshes, as the Apache licence asks of a derived file. The model is Lobato-Rios et al., *NeuroMechFly, a neuromechanical model of adult Drosophila melanogaster*, Nature Methods 2022, and Wang-Chen et al., *NeuroMechFly v2*, Nature Methods 2024, and both ask to be cited by anyone using the model, which this note does on their behalf.

The connectome is FlyWire 783, from the [FlyWire consortium](https://flywire.ai/). None of that data is redistributed here. The connectivity dump is under CC BY 4.0, the community's edits and annotations under CC BY-NC 4.0, and all of it stays subject to FlyWire's own terms and citation requirements, so anyone using this project has to obtain it from the sources listed above.

Five Nights at Freddy's is by Scott Cawthon and is not affiliated with this project. The three clips in `docs/media/` show 4.5 to 15.5 seconds of the game beside the panel, to show what the fly saw and what it did. They are short quotations for study, the use article 46 of the Brazilian copyright law allows with the author and the source named ([Lei 9.610/1998](https://www.planalto.gov.br/ccivil_03/leis/l9610.htm)), and the GPL does not cover them. No other image, sound or file of the game is in this repository or on the replay page, and playing a night needs your own copy of the game.

| Version | Description | Author(s) | Date | Reviewer(s) | Review Date |
|---|---|---|---|---|---|
| 1.0 | Full README covering the data dependency, calibration and running | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-09-17 | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-09-17 |
| 1.1 | Licence corrected to GPL v3 after identifying code derived from fly-brain | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-09-17 | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-09-17 |
| 1.2 | Documented how the test scripts are run and what they depend on | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-09-18 | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-09-18 |
| 1.3 | Recorded the best run reached so far | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-09-19 | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-09-19 |
| 1.4 | Corrected where each data file comes from | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-09-20 | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-09-20 |
| 1.5 | Explained why the connectome data cannot be committed here | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-09-20 | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-09-20 |
| 1.6 | Stated the neuron coverage exactly, disclosed the global gain and added the verification script | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-09-24 | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-09-24 |
| 1.7 | Added the Linux path, the replay demo, automatic calibration and the tuning file | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-09-24 | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-09-24 |
| 1.8 | Replaced the manual start with the launcher and documented the menu points | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-09-28 | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-09-28 |
| 1.9 | Described the panel beside the game, its stimulus and timeline bands and the cascade replay | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-09-28 | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-09-28 |
| 1.10 | Documented the Codex soma file, the brain outline and the NeuroMechFly model with their licences | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-09-29 | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-09-29 |
| 1.11 | Added the required notice of changes to the NeuroMechFly assets and its citation | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-09-29 | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-09-29 |
| 1.12 | Clarified that the Wine or Proton path has not been run end to end yet | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-09-29 | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-09-29 |
| 1.13 | Described the one click setup and the git and zip routes for the data | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-09-30 | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-09-30 |
| 1.14 | Named run.py as the only entry point | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-09-30 | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-09-30 |
| 1.15 | Pointed to the night package that main now wires | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-09-30 | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-09-30 |
| 1.16 | Described the tablet watch on Foxy, the cell type populations and the new scripts, and corrected which tests are slow | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-09-30 | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-09-30 |
| 1.17 | Moved the paths and commands to the flynaf package, described the pytest and CI pipeline and the connectome marker | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-10-01 | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-10-01 |
| 1.18 | Described the door that reopens after a clearing look, the closed-door calibration, the tablet read from the camera map, the warm-up and the bank of hallway views | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-10-01 | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-10-01 |
| 1.19 | Described the window read behind a closed door, the lit look a door needs to reopen and the game moved aside for the panel | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-10-01 | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-10-01 |
| 1.20 | Added three clips of a night 3, the new best run, and the memory of Foxy that replaced the look at CAM 2A | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-10-06 | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-10-06 |
| 1.21 | Added the night 3 page and the bundled trace, described the ring neuron memory and renamed the cove memory a defensive state | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-10-14 | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-10-14 |
| 1.22 | Described the cameras routed by size, the defensive state that holds the door, the shorter empty look and the wiring controls | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-10-17 | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-10-17 |
| 1.23 | A door shut from the tablet waits for a clear view of that camera, and DNp09 follows the cove to CAM 2A from behind a shut door | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-10-21 | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-10-21 |
| 1.24 | Added the frame recording and the night audit | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-10-21 | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-10-21 |
| 1.25 | Read each look against the last one, cleared a camera on DNp04's silence, lowered the tablet on its own camera and let the defensive state draw the camera choice | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-10-21 | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-10-21 |
| 1.26 | Followed the cove only on a change since the last look, and let arousal shorten the wait of each door | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-10-21 | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-10-21 |
| 1.27 | Let the last look at a camera fade, fed the defensive state a constant per escape and followed the cove while that state holds the door | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-10-23 | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-10-23 |
| 1.28 | Split the FlyWire licences between the CC BY 4.0 connectivity dump and the CC BY-NC 4.0 community edits, and stated what the game clips are and that the GPL does not cover them | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-10-24 | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-10-24 |
| 1.29 | Added the Ubuntu runner to the tests and pointed to experiment 18 | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-10-24 | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-10-24 |
| 1.30 | Described the looming eye and pointed to experiments 19 and 20 | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-10-26 | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-10-26 |
| 1.31 | Described how a night ends by itself | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-10-26 | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-10-26 |
| 1.32 | Pointed the controls at the committed night, added the calibrated shuffles, the rule and `--brain`, and pointed to experiments 21 and 22 | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-11-05 | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-11-05 |
