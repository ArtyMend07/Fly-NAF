# Experiment 22: A Hundred Nights Decided Before They Were Played

Every number about the wiring so far came from a replay. Experiment 17 fed one recorded night through shuffled brains, and none of them ever had to keep the doors, the lights and the tablet going against Bonnie, Chica and Foxy. The catalogue that re-read the project on 31 October also asked for something no replay gives, a player with no connectome at all to measure the fly against ([Digital Fly Lab, 28th check](https://shaduf.ai/p/digital-fly-catalog/reports/2026-10-31-run28/)). Doom has already shown how that comparison can go. A brainless autopilot matched to the fly's average commands survived 51.9 seconds against the fly's 53.3 in doom-fly-control, as the same catalogue reads it from that study's results ([Is it real?](https://shaduf.ai/p/digital-fly-catalog/is-it-real/)), and I would rather know that about this project than guess.

This note is written and committed before the first of these nights is played. The results go in a section added afterwards, and nothing below changes once a night has been counted.

### What Is Compared

Five brains play the same night of the game.

- **FlyWire**, the brain every recorded night used.
- **Three shuffled brains**, `matched 0`, `matched 1` and `matched 2`, the first three seeds whose calibration in [experiment 21](21-tuned-equally.md) brought their resting activity within 30 percent of FlyWire's. Each carries its own weight scale and its own ring constants, measured the way the FlyWire ones were.
- **The rule**, `rule`, a player with no connectome. It closes the door of a side while that hallway is over `mse_threshold` and the tablet is down, answers a loom on the tablet as DNp04 would and a figure as DNp09 would, and otherwise looks down a random hallway or raises the tablet at random, at the rate the FlyWire brain did per second it was free to on eight recorded nights, a look per 5.01 seconds and a raise per 6.62. It takes 0.108 seconds a frame, as the fly did on those nights.

Everything else is the same code for all five, the vision, the door hold and the defensive state, the guard, the refractory periods and the tablet. The rule is a weak opponent on purpose. It only uses what the brain is fed, so a fly that loses to it has lost to its own input, and a stronger hand-written player would be a harder bar that this test does not set.

### How The Nights Are Played

```bash
uv run python -m flynaf.scripts.run_nights --brains FlyWire "matched 0" "matched 1" "matched 2" rule --nights-per-brain 20 --night 3 --seed 2026 --results docs/experiments/data/22-nights.jsonl
```

Every run writes `level=3` into the save, opens the game, picks Continue from the menu and lets the fly calibrate with both doors open, as every live night does. The game is closed after each night. The order is drawn in twenty blocks, each holding the five brains once in a random order fixed by the seed, so the time of day and anything that drifts over the hours spreads over all of them. That makes 100 nights, at most about fifteen hours of play. Nothing else runs on the machine meanwhile.

Before the first counted night, one night of each brain is played and not counted, to check on screen that the save gives night 3 and that each brain reaches the game. A failure there changes the setup and the check is done again.

### What Is Measured

The main measure is how long the fly survived, from the first frame of the night to the moment the power meter left the screen, read from the trace. A night counts as won when it ended in the dark without a jumpscare, which is how 6 AM looks to `NightEndWatch`. Both come from `outcome` in `run_nights.py`.

```bash
uv run python -m flynaf.scripts.analyze_nights docs/experiments/data/22-nights.jsonl --shuffles "matched 0" "matched 1" "matched 2" --out docs/experiments/data/22-analysis.json
```

`analyze_nights.py` compares FlyWire with the three shuffles pooled, and FlyWire with the rule, on the mean survival and on the share of nights won. Each difference gets a 95 percent bootstrap interval over 10,000 resamples. FlyWire reads as better when the interval lies above zero, worse when it lies below, and no different otherwise. Those are the only two comparisons, and both are reported whatever they show.

The session reports give the looks and raises per minute of every arm. The rule's rates should land within a quarter of FlyWire's, and if they do not, the comparison with the rule is reported with that difference beside it.

### What Is Not Counted

A night that ends without a power meter leaving the screen, runs past 25 minutes, opens the wrong brain or never opens the game is played again once, in the same place in the order. If the second try fails too, it is recorded and left out, and the report says how many each brain lost. A night is not left out for how it went.

### Where This Can Still Go Wrong

- The panel draws the four connectome brains and not the rule, which has nothing to draw, so the machine carries a little more load on their nights.
- Night 3 is one night of the game. A brain that wins night 3 and loses night 4 would not show here.
- The shuffles keep each neuron's degrees and outgoing weights. A shuffle that keeps the cell types would be a harder test for the wiring.

| Version | Description | Author(s) | Date | Reviewer(s) | Review Date |
|---|---|---|---|---|---|
| 1.0 | Fixed the arms, the night, the order, the measures, the analysis and the exclusions of a hundred live nights before playing any | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-11-05 | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-11-05 |
