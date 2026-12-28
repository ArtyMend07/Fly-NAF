# Experiment 21: Tuned Equally

The shuffled brains of experiments 17 and 19 ran with constants chosen for the FlyWire brain. Every weight is multiplied by `arousal_multiplier`, 3.0, a value ADR 0013 picked by watching how the FlyWire network behaved at rest, and the search drive reads the ring neurons through `ring_resting_*` and `ring_sighting_*`, which ADR 0012 measured on the FlyWire ring. On a shuffle those four numbers read as a permanent memory of the left side (experiment 19, amendment of 5 November). The catalogue that re-read the project on 31 October called the comparison unfair for this reason ([Digital Fly Lab, 28th check](https://shaduf.ai/p/digital-fly-catalog/reports/2026-10-31-run28/)), and it was right.

Here every shuffle gets the same two calibrations the FlyWire brain got, and the replays of experiments 17 and 19 are run again with them, next to a player that has no connectome at all.

### The Calibration

```bash
uv run python -m flynaf.scripts.calibrate_brains --seeds 0 1 2 3 4 --out docs/experiments/data/21-calibration.json
```

The script first measures FlyWire. It resets the network, lets it settle with nothing on screen and counts the neurons that spike in each of 300 quiet frames, three times. FlyWire averaged 3039 a frame. Then, for each seed, it builds the shuffle of experiment 17 (each connection sent to a random target, every neuron's in and out degree and outgoing weights kept) and searches for the factor on all its weights that brings its own count within 30 percent of 3039. It doubles or halves until it brackets the band and then bisects, stopping inside 5 percent or after 10 tries. With that factor in place it measures the ring constants the way ADR 0012 did, 800 quiet frames for the resting rate and 16 sightings of each side for the rate after one. Each result is stored as a brain called `matched N` in [`src/flynaf/brain_profiles.json`](../../src/flynaf/brain_profiles.json).

| Brain | Factor | Activity of FlyWire's | Ring at rest, L / R | Ring after a sighting, L / R |
|---|---|---|---|---|
| FlyWire | 1 | 1.00 | 0.069 / 0.321 | 15.7 / 33.8 |
| matched 0 | 1.079 | 0.97 | 0.76 / 0.40 | 7.4 / 4.9 |
| matched 1 | 0.989 | 0.98 | 0.42 / 0.30 | 4.9 / 5.9 |
| matched 2 | 1.019 | 1.00 | 0.41 / 0.65 | 4.8 / 5.8 |
| matched 3 | 1.091 | 0.94 | 0.63 / 0.63 | 7.4 / 7.9 |
| matched 4 | 1.114 | 0.97 | 0.35 / 0.72 | 2.8 / 5.4 |

All five came inside the band. Unscaled, they sat anywhere from 0.20 to 1.07 of FlyWire's activity, so the same 3.0 had left three of them at a fifth to a third of it. With the factor their gains run from 2.97 to 3.34.

The FlyWire row holds the constants in `config.py`, which FlyWire keeps. I measured them again in the same run to check the procedure, and got 0.094 and 16.6 (sd 5.9) on the left, 0.329 and 30.6 (sd 3.4) on the right, all within one standard deviation of the values in the config. The shuffles' ring neurons rest higher than FlyWire's, five to eleven times on the left, and answer a sighting two to seven times more weakly.

### The Player With No Connectome

The rule, `rule` in [`brains.py`](../../src/flynaf/brains.py) and [`rule_brain.py`](../../src/flynaf/night/rule_brain.py), gets the same `SensoryState` the brain gets and answers it in the same frame. It fires the Giant Fiber of a side whose hallway rate is above zero while the tablet is down, DNp04 when the tablet shows a loom and DNp09 when it shows a figure. Everything downstream (the door hold, the defensive state, the guard, the refractory periods) is the code the fly uses.

It also needs to look down the hallways and raise the tablet when nothing is happening, and that tempo comes from the fly. [`measure_fly_tempo.py`](../../src/flynaf/scripts/measure_fly_tempo.py) read eight live FlyWire nights recorded on 21, 22 and 26 October, 2488 seconds in all, and counted the looks the brain asked for (243) and the tablet raises (135). It divided each count by the time the fly was free to do it, which leaves out the tablet being up, the look in progress and the refractory periods, since a rule that fires at those moments would be blocked anyway. That gives a look per 5.011 free seconds and a raise per 6.622, which the rule draws at random. The fly also took 0.108 seconds a frame on those nights, and the rule waits as long on the live game so it does not react faster than the fly could. A night recorded at 1.36 frames a second on 26 October was left out of the count.

```bash
uv run python -m flynaf.scripts.measure_fly_tempo logs/run_20261021_173233.log logs/run_20261021_210702.log logs/run_20261021_221517.log logs/run_20261021_234937.log logs/run_20261021_235635.log logs/run_20261022_001306.log logs/run_20261026_193412.log logs/run_20261026_195044.log
```

### The Recorded Night, Again

```bash
uv run python -m flynaf.scripts.measure_controls --trace examples/night-3-2026-10-16.jsonl --brains FlyWire "matched 0" "matched 1" "matched 2" "matched 3" "matched 4" rule --repeats 3 --out docs/experiments/data/21-controls.json
```

This is the replay of experiment 17 on the night committed in `examples/`, each brain three times from a reset network.

```
                                              FlyWire    matched 0   matched 1   matched 2   matched 3   matched 4        rule
hallway threats, own side first                   7.0         3.3         4.3         2.0         2.0         4.0         8.0
hallway threats, other side first                 0.0         1.0         0.7         2.3         4.3         0.0         0.0
hallway threats, unanswered                       1.0         3.7         3.0         3.3         1.0         4.0         0.0
idle frames with a DNp01 spike                   10.3       371.7       283.7       439.3       520.3       267.0         0.0
tablet-feed frames DNp09 answered                40.0         3.3         0.7         9.3        15.7         4.7       119.0
```

FlyWire answered 7 of the 8 threats on the right side in all three runs. The five shuffles answered 47 of the 120 threats of their 15 runs, 3.1 a run, and none of them averaged more than 4.3. The difference is 0.48 of the threats, with a 95 percent bootstrap interval over the 18 runs of 0.39 to 0.58, about ten times its standard error.

Matching the activity did not bring the shuffles' Giant Fibers down. With as many neurons spiking at rest as FlyWire, they still fired on 248 to 535 of the 2580 idle frames where FlyWire fired on 10 or 11. The shuffle keeps how much each neuron sends and receives, and it moves where that activity goes.

The rule answered all 8 threats on the right side in the first frame and never fired on an idle one. As the amendment to experiment 17 says, the threat count is the input the brain is given, already thresholded by the vision, so a player built from that input cannot miss. On this table the rule is a better door-keeper than FlyWire, and the replay cannot say anything about which of the two plays the night better. It also does not show the rule's tempo, since the replay counts the raises DNp09 asks for and the rule never asks through DNp09.

### The Look Loop, Again

```bash
uv run python -m flynaf.scripts.measure_look_choice --brains FlyWire "matched 0" "matched 1" "matched 2" "matched 3" "matched 4" unwired --out docs/experiments/data/21-look-choice.json
```

The loop of experiment 19, five minutes with both hallways empty and then 24 sightings, alternating sides, each followed by the next look the drive asks for.

```
                                               FlyWire     matched 0     matched 1     matched 2     matched 3     matched 4       unwired
idle looks                                          45            55            57            60            60            67            32
idle looks to the left                              21            36            23            34            40            14            23
idle looks by drift                                 38            22            16            17            19            10             0
idle looks by memory                                 4            29            36            39            35            51            22
idle looks by guard                                  3             4             5             4             6             6            10
next look back to the sighted side            23 of 24      17 of 24      20 of 24      16 of 24      20 of 24      14 of 24       6 of 24
back after a left sighting                    12 of 12       8 of 12      10 of 12       7 of 12      12 of 12       5 of 12       3 of 12
back after a right sighting                   11 of 12       9 of 12      10 of 12       9 of 12       8 of 12       9 of 12       3 of 12
next looks to the left after any sighting      13 of 24      11 of 24      12 of 24      10 of 24      16 of 24       8 of 24      12 of 24
```

The left memory is gone. On 5 November, with FlyWire's ring constants, both shuffles went back after 10 of the 12 left sightings and 3 of the 12 right ones, and 19 of their 24 next looks went left. With their own constants the five shuffles went back after 42 of 60 left sightings and 45 of 60 right ones, and their next looks went left 57 times out of 120. Their idle looks still lean, matched 0 and matched 3 to the left about two times in three and matched 4 to the right four times in five, so each network has its own asymmetry and they no longer share one side.

The gap after a sighting is smaller than experiment 19 reported. The shuffles went back 87 times out of 120, 72 percent, where FlyWire went back 23 of 24. The difference is 0.23, with a bootstrap interval of 0.12 to 0.33. That is still above zero, four times its standard error, and half the gap of 24 against 13 that the uncalibrated shuffles gave. Two shuffles reached 20 of 24, so a single calibrated shuffle can come close to FlyWire on this measure, and only the five pooled separate from it.

Most of the shuffles' returns came from memory, which FlyWire barely used when idle (4 looks against 38 by drift). The calibration gives each shuffle a memory term that reads its own ring as FlyWire's term reads FlyWire's, and a sighting that leaves the ring more active on that side sends the next look there whatever the wiring is. What FlyWire has on top of that is the drift, which started 38 of its 45 idle looks and between 10 and 22 of the shuffles'.

The unwired brain went back 6 times out of 24, against 4 and 0 in the two runs of experiment 19, and the guard chose 22 of its next looks.

### FlyWire Is The Brain It Was

The new code changes how a brain is chosen and is meant to leave the FlyWire brain as it was. I checked that on the network itself.

```bash
uv run python -m flynaf.scripts.compare_brain_versions --against main --trace examples/night-3-2026-10-16.jsonl --out docs/experiments/data/21-same-brain.json
```

The script checks `main` out next to this checkout, runs the FlyWire network of each with the same random seed through the 2618 recorded frames of the committed night, each in its own process, and compares a hash of the weights, of every spike of every frame and of the membrane readings the search and explore drives use. This checkout builds the network through `brains.build_engine`, the path a live night takes, and `main` through `ConnectomeEngine`. The two matched to the bit, 8,071,087 spikes each. The same checkout with the next seed differed in the spikes, the membranes and the frames it took to settle, so the hashes do notice a change of that size, and a match is only reported when they do. The seed is only fixed for this check. On a night the fly stays stochastic.

The FlyWire rows above also match the runs of 5 November on `main`, 7 of 8 threats and 23 of 24 returns against 24.

The connectome tests passed with one exception. `uv run pytest tests/test_inhibition.py tests/test_pathways.py tests/test_search_loop_wiring.py` passed 20 of 21, and the one that failed is `test_metu4_adds_nothing_to_what_the_descending_neurons_do_on_a_sighting[right]`, by 6 Giant Fiber frames against a tolerance of 5. Experiment 17 already lists it as failing about two runs in three. On the `main` checkout it failed three runs out of three, by 2, 9 and 4 frames.

### What Is Not Measured Yet

- Whether any of this changes how long a brain lasts in the game. That is what [experiment 22](22-a-hundred-nights-decided-before-they-were-played.md) sets out, a hundred live nights split between FlyWire, three of these shuffles and the rule.
- The other game constants. The shuffles now have their own gain and ring constants, while the vision, the door hold and the refractory periods were still tuned with FlyWire playing.
- A shuffle that keeps the cell types, which would be a harder test for the wiring than one that only keeps each neuron's degrees.
- More than one run of the look loop per brain. Each count above is one run of 24 sightings.

The runs are in [`data/21-calibration.json`](data/21-calibration.json), [`data/21-controls.json`](data/21-controls.json), [`data/21-look-choice.json`](data/21-look-choice.json) and [`data/21-same-brain.json`](data/21-same-brain.json), each with the commit, the settings and the inputs it ran on. They ran on uncommitted code and say so in `uncommitted_changes`.

| Version | Description | Author(s) | Date | Reviewer(s) | Review Date |
|---|---|---|---|---|---|
| 1.0 | Calibrated five shuffles to FlyWire's resting activity and their own ring constants, measured the fly's tempo for a player with no connectome, and replayed the night and the look loop through all of them | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-11-05 | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-11-05 |
