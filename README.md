# Fly-NAF

[![tests](https://github.com/ArtyMend07/Fly-NAF/actions/workflows/tests.yml/badge.svg)](https://github.com/ArtyMend07/Fly-NAF/actions/workflows/tests.yml)

A whole-brain *Drosophila melanogaster* connectome simulation that plays Five Nights at Freddy's 1.

![A night 3 played by the fly, the game on the left and its brain on the right](docs/media/night-3.gif)

Night 3 from midnight to 5 AM, sped up ([video](https://www.youtube.com/watch?v=R4Ogbf33Gfo)). Foxy got in before 6 that time. The game is on the left and the fly's brain is on the right, every dot a neuron lit as it fires.

138,639 of the 139,255 proofread neurons in the FlyWire 783 connectome run as leaky integrate-and-fire units, wired by the measured synaptic weights. That is 99.56% of the brain, and the ones left out are almost all sensory afferents rather than interneurons. Nothing else is subset. The screen is fed into the fly's visual clusters, and the mouse is driven by reading its descending neurons.

## A hundred nights on night 3

Five players played night 3 twenty times each, live, in a random order, with the
analysis [committed before the first night](docs/experiments/22-a-hundred-nights-decided-before-they-were-played.md).
The shuffled brains keep every neuron's number of connections and send each one
to a random target, then get their own weight scale and memory constants. The
rule has no connectome. It reads the same hallways through the same code and
looks and raises the tablet at random, at the FlyWire brain's pace.

| Player | Mean survival | Median | Nights won |
|---|---|---|---|
| FlyWire | 397 s | 422 s | 5 of 20 |
| rule | 363 s | 427 s | 2 of 20 |
| shuffle 0 | 300 s | 300 s | 0 of 20 |
| shuffle 1 | 242 s | 247 s | 0 of 20 |
| shuffle 2 | 297 s | 298 s | 0 of 20 |

FlyWire outlived the three shuffles pooled by 117 seconds (95% interval 55 to
176). Against the rule it survived 33 seconds longer (interval -50 to 116),
which is no difference. So the wiring matters to this fly, and these nights do
not show that a connectome is needed to play night 3.

Read the numbers with these limits.

- The shuffles lose largely because their Giant Fiber fires with nothing in
  front of it and holds the doors shut.
- Only the weight scale and the memory constants were measured again for each
  shuffle. The other constants of the game were set with the FlyWire brain.
- The rule raised the tablet about 30% less often than FlyWire.
- Every night was night 3, played with `looming_eye = 1`, which is not the
  default.

The result of every night is in
[`22-nights.jsonl`](docs/experiments/data/22-nights.jsonl), the frame by frame
recording of each one is in [`22-nights/`](docs/experiments/data/22-nights/),
and the intervals are in [`22-analysis.json`](docs/experiments/data/22-analysis.json).
The frames of the game that settle each win are not in the repository.

## How it plays

A hallway that differs from its empty view drives the looming neurons of that
side, and when the Giant Fiber (DNp01) fires, that door closes.

![Chica at the right window, DNp01 fires and the right door closes](docs/media/door-on-chica.gif)

The hallway to check next comes from a slow left and right difference the
network produces on its own, weighed with what the last looks showed, and DNp09
decides when to raise the tablet. On the
cameras a large change drives DNp04, which drops the tablet and shuts the left
door before Foxy runs.

![Foxy peeking out of Pirate Cove, the tablet drops and the left door closes](docs/media/foxy-from-the-cove.gif)

The clip predates the routing of the cameras by size, and a peek like this one
now leaves the fly vigilant without closing the door.

[How the fly plays](docs/how-the-fly-plays.md) follows each pathway from the
screen to the mouse.

## What is not the connectome

There is no policy, no reward, no training and no learning. The connectome is
fixed at what FlyWire measured. Around it there is code that the fly did not
grow.

- `arousal_multiplier` multiplies every weight by 3, standing in for the
  neuromodulatory tone a brain in a body would have. Sign and topology are
  untouched.
- Timers bound what the network decides. A hallway unwatched for thirty seconds
  gets a look, the tablet stays up between two seconds of a readable view and
  six seconds in all unless an escape drops it, and pauses separate one action
  from the next.
- The code turns pixels into neuron input and neuron spikes into clicks, and it
  holds a door and reopens it by rules described in the ADRs.
- Some constants were fitted against measurements of the simulated network, and
  others, such as screen positions, pauses and limits, were chosen by hand.
- FlyWire stops at the neck, so the descending neurons are read where they leave
  the brain.

## Requirements

- Windows, or Linux on an X11 session. Wayland cannot work, because screen capture, synthetic pointer input and a click-through window are all unavailable to a Wayland client. On Linux the game itself would run under Wine or Proton, but that path has only been exercised against a live X11 server without the game present, as ADR 0017 describes; a full night through Wine or Proton has not been run yet.
- Nothing but Python is needed for the two inspection paths below. Those run on macOS too.
- Nothing to install by hand on Windows. `Fly-NAF.bat` installs [uv](https://docs.astral.sh/uv/) if it is missing, and uv then fetches Python 3.11 and the packages.
- Five Nights at Freddy's 1, running windowed at 1280x720.
- A CUDA GPU is optional. The hundred nights ran without one, at a median of 9.1 engine frames a second.

## Getting started

Download this repository as a zip file, unpack it and double click
`Fly-NAF.bat`. The first run installs what is missing, prints the data licences,
asks once whether to download roughly 140 MB of FlyWire data and opens the
launcher. From a terminal the same is done with these commands.

```bash
uv sync
uv run python -m flynaf.scripts.fetch_data
uv run python run.py
```

Three of the four ways in need no copy of the game.

| Command | What it does | Needs |
|---|---|---|
| [the browser page](https://artymend07.github.io/Fly-NAF/) | plays back the night in the clip above, every spike | nothing |
| `uv run python run.py --verify` | prints what is in the loop | the data |
| `uv run python run.py --replay` | feeds a recorded night through the brain | the data |
| `uv run python run.py` | plays a night | the data and the game |

[Running Fly-NAF](docs/running.md) covers the folder layout of the data,
calibration, tuning, the activity panel, the controls, recording and tests.

## Documentation

[`docs/adr/`](docs/adr/) holds the architecture decisions, each with the
measurement that drove it, and [`docs/experiments/`](docs/experiments/) holds
the investigations, including the failures. Experiments 17, 19 and 21 compare
the FlyWire wiring with shuffled ones without the game, and experiment 22 is the
hundred nights above.

## Licensing and credits

This project is licensed under the GNU General Public License version 3 or any later version, in `LICENSE`.

It has to be. Two files under `src/flynaf/neural/` are adapted from `code/run_pytorch.py` in [eonsystemspbc/fly-brain](https://github.com/eonsystemspbc/fly-brain). `models.py` carries the LIF neuron with alpha synapses, the delay buffer and the surrogate gradient, and `data_loader.py` carries the connectome loading. That repository is licensed under GPL version 2 or any later version, so this one inherits it, and version 3 is taken under the "or later" clause. The data files also come from its `data` folder.

The rest of the code was written for this project. The audit that compared it with upstream covered the twenty source files the project had when the licence was set, and found no meaningful overlap outside those two.

The fly in the launcher is the NeuroMechFly body model from [NeLy-EPFL/flygym](https://github.com/NeLy-EPFL/flygym), built from a micro-CT scan of an adult female fly and licensed under Apache 2.0, which the GPL v3 can include. `src/flynaf/scripts/build_fly_model.py` downloads its simplified meshes at a fixed commit, poses them in the neutral stance and writes `src/flynaf/env/assets/neuromechfly.bin.gz`, and the Apache licence travels with it as `src/flynaf/env/assets/LICENSE-neuromechfly.txt`. The brain outline in the panel comes from [navis-flybrains](https://github.com/navis-org/navis-flybrains), GPL v3, made from the FAFB tissue mask, and is downloaded rather than committed. `src/flynaf/env/assets/CHANGES-neuromechfly.txt` states what was changed from the original meshes, as the Apache licence asks of a derived file. The model is Lobato-Rios et al., *NeuroMechFly, a neuromechanical model of adult Drosophila melanogaster*, Nature Methods 2022, and Wang-Chen et al., *NeuroMechFly v2*, Nature Methods 2024, and both ask to be cited by anyone using the model, which this note does on their behalf.

The connectome is FlyWire 783, from the [FlyWire consortium](https://flywire.ai/). None of that data is redistributed here. The connectivity dump is under CC BY 4.0, the community's edits and annotations under CC BY-NC 4.0, and all of it stays subject to FlyWire's own terms and citation requirements, so anyone using this project has to obtain it from the sources listed in [Running Fly-NAF](docs/running.md).

The FlyWire data is not in this repository because its community annotations forbid commercial use, which the GPL v3 cannot carry, and one of the files is close to the size limit of GitHub. [Running Fly-NAF](docs/running.md) says where each file comes from.

Five Nights at Freddy's is by Scott Cawthon and is not affiliated with this project. The three clips in `docs/media/` show 4.5 to 15.5 seconds of the game beside the panel, to show what the fly saw and what it did. They are short quotations for study, the use article 46 of the Brazilian copyright law allows with the author and the source named ([Lei 9.610/1998](https://www.planalto.gov.br/ccivil_03/leis/l9610.htm)), and the GPL does not cover them. No other image, sound or file of the game is in this repository or on the replay page, and playing a night needs your own copy of the game.
