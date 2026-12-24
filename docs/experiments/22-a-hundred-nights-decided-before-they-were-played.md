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

### What Changed Before The First Counted Night

This note was committed on 7 November in a45a715, and the nights started on 18 December. Three changes to the night reached the code in between, and all five brains play them alike. Arousal raises the gain of what the neurons report to the search drive (80a5d80). A door button the screen shows the other way round from what the fly believes is pressed again (1e0b414). The starvation guard waits a fixed thirty seconds however alert the fly is (38ccc96, [ADR 0012](../adr/0012-the-search-drive-decides-where-to-look.md)). Every line of `22-nights.jsonl` names the commit it was played on and whether the code had uncommitted changes.

The first pilot, on commit 7930f52, opened night 3 for each brain it reached, which a screenshot of the office confirmed, and it was stopped during the fifth night to change two things. Its four nights are kept in [`22-pilot-first-try.jsonl`](data/22-pilot-first-try.jsonl) and count for nothing. The FlyWire one ended after 66 seconds without a single raise of the tablet, and the trace could not say who came in. Across the 39 earlier FlyWire traces the first raise came within 3 to 20 seconds on most nights and after 60 and 80 seconds on two, so that night sat at the end of what the brain had already done rather than pointing to a fault.

The first change is that the game window is saved during every night, about two and a half frames a second on the clock of the trace, so a death can be audited afterwards with `audit_night.py`. It takes about 160 MB a night and costs every brain the same. A screen recorder would give a smoother video, but its frames would not share the trace's clock, and lining up what was on screen with the frame the brain decided on is what an audit needs.

The second is that every night now records the settings it was played with. `tuning.toml` is kept out of the repository, and the nights here are played with `looming_eye = 1`, the hallway eye of [experiment 20](20-what-the-eye-was-shown.md), as the live nights since November were. The trace header now holds every tunable value and each line of `22-nights.jsonl` repeats them (86bfbb7). The file used is kept as [`22-tuning.toml`](data/22-tuning.toml).

The pilot was then played again, one night per brain, with the command below, and the counted nights add `--frames` to the one above.

```bash
uv run python -m flynaf.scripts.run_nights --brains FlyWire "matched 0" "matched 1" "matched 2" rule --nights-per-brain 1 --night 3 --seed 1 --frames --results docs/experiments/data/22-pilot.jsonl
```

### How A Win Is Judged, Corrected After Sixteen Nights

I stopped the runs on 18 December after sixteen counted nights and looked at the frames of the fifth one, a FlyWire night recorded as lost. The power ran out about ten seconds before six, the screen went from 5 AM to 6 AM, and the game opened the card of the fourth night (frames 559 to 579 of `logs/frames/20261218_175256`, kept on this machine and out of the repository). The fly had won. `NightEndWatch` had read the white flash the game shows between the 6 AM screen and the next night as a jumpscare, so the rule written above, won when the night ended in the dark without a jumpscare, could never count a night that ran out of power just before six.

A win is now read from two things that cannot come from a death. One is the save, read once the game is closed, since the game moves `level` to the next night after a win, which is how the night 3 won on 21 October was followed by night 4. The other is the saved frames after the power meter left the screen, where the 6 AM screen and the card of the next night are white text centred on a black screen, which `shows_the_clock` in [`night_end.py`](../../src/flynaf/env/night_end.py) looks for. A night counts as won when either shows it. The card that opens every night comes before the power meter appears, so it is never read as 6 AM.

The sixteen nights already played were judged again from their frames with `run_nights --rejudge`, which appends each new verdict to `22-nights.jsonl` beside the first one, and `analyze_nights.py` keeps the latest verdict of each slot. Only the fifth night changed, and none of the five pilot nights did. The survival time was never affected, since it is measured to the moment the power meter left the screen, and the rule changed the same way for every brain, before the analysis was run on any of them.

### Halfway, After Fifty-Two Nights

This is a progress note, not the result. The analysis above is run once, when all hundred nights are in, and nothing here changes the order, the measures or the rule for stopping. The runs of 18 December stopped by themselves overnight after 52 slots, 0 to 51. The first sixteen were played on df6c870 and the rest on 2d8b8de, whose only change to a night is how a win is read. All 52 lines record `uncommitted_changes: false`.

| Brain | Nights | Mean survival | Range | Won |
|---|---|---|---|---|
| FlyWire | 10 | 379 s | 111 to 537 s | 3 |
| rule | 11 | 376 s | 145 to 487 s | 0 |
| matched 0 | 10 | 301 s | 295 to 308 s | 0 |
| matched 1 | 11 | 268 s | 52 to 388 s | 0 |
| matched 2 | 10 | 301 s | 292 to 316 s | 0 |

The three wins are slots 4, 38 and 42, all FlyWire. Slot 4 is the night of the section above, and the save and the frames both show 6 AM for slots 38 and 42. Run on these 52 nights, `analyze_nights.py` reads both comparisons as no different. Against the pooled shuffles FlyWire survived 90 s longer on average (interval −16 to 186 s) and won 0.3 more of its nights (interval 0.0 to 0.6). Against the rule the survival differs by 3 s (interval −118 to 120 s) and the wins by the same 0.3. That run is kept out of `22-analysis.json`, which stays for the full hundred.

Two things showed up that the registration did not ask about, and I write them down so they cannot be presented later as if they had been planned. If the three wins had fallen at random among the 52 nights, the chance that all three land on FlyWire's ten is C(10,3)/C(52,3), about 0.5 percent. That is a test chosen after seeing the data. FlyWire's nights also split in two, three ending between 111 and 225 s and the other seven between 355 and 537 s. A win caps the survival at the length of the night, so the mean survival is a weak measure for a brain that either reaches six or dies early. The other thing is that matched 0 and matched 2 die within a few seconds of 300 s on almost every night, with a spread of 4 and 7 s, which looks like the power running out at a fixed pace while the fly does little. I have not looked at their traces yet.

### The Hundred Nights

The last night ended on 23 December. I ran the analysis with the command above and its output is in [`22-analysis.json`](data/22-analysis.json).

| Brain | Nights | Mean survival | Median | Range | Won |
|---|---|---|---|---|---|
| FlyWire | 20 | 397 s | 422 s | 111 to 537 s | 5 |
| rule | 20 | 363 s | 427 s | 56 to 527 s | 2 |
| matched 0 | 20 | 300 s | 300 s | 294 to 308 s | 0 |
| matched 1 | 20 | 242 s | 247 s | 52 to 388 s | 0 |
| matched 2 | 20 | 297 s | 298 s | 234 to 316 s | 0 |

| FlyWire against | Survival | 95% interval | Share of nights won | 95% interval | Reading |
|---|---|---|---|---|---|
| the three shuffles pooled | +117 s | 55 to 176 s | +0.25 | 0.05 to 0.45 | better on both |
| the rule | +33 s | −50 to 116 s | +0.15 | −0.10 to 0.40 | no different on both |

FlyWire won slots 4, 38, 42, 59 and 96, and the rule won 55 and 91. The 6 AM screen is in the saved frames of all seven. The save did not move to night 4 after either of the rule's wins, so those two rest on the frames alone.

The rule missed one of the two rates it had to match. Read from the session reports over the time survived, it looked down a hallway 7.2 times a minute against FlyWire's 8.8, which is within a quarter, but it raised the tablet 3.1 times a minute against 4.4, about 30 percent less. The comparison with the rule has to be read with that beside it. I have not worked out where the missing raises went.

Slot 79, a rule night, was interrupted at 12 AM with 93 percent of the power left. The game window was moved by hand and the runner read the desktop behind it as the end of the night. I marked that line `interrupted` in the file by hand, with the reason, and the slot was played again when the runs resumed. No other night was replayed and no brain lost a night.

### Was This A Valid Experiment?

I wanted the connectome to pull well clear of the rule, and it surprised me that it didn't. The rule is a few lines of code with no neurons in it, and its median night is even a little longer than FlyWire's. My first reaction was to doubt the experiment. If a player that simple gets this close to 138,639 neurons, maybe the hundred nights were not measuring the brain at all.

I went back over the design with that doubt, and I still think the experiment is valid, even though the answer is not the one I was hoping for.

The same nights did tell brains apart. The shuffles played in the same blocks as FlyWire and the rule, on the same machine, and the analysis separated them from FlyWire by almost two minutes of survival. A setup that could not see the brain would have given the five players about the same night.

The rule is also closer to the fly than its size suggests. It reads the same hallways with the same eye. Its doors, its lights and its tablet run on the same code, and its tempo was measured on FlyWire's own nights. The only thing taken away is what the network does between the input and the decision, so a small gap says that much of the survival on night 3 comes from the parts the two players share. That is something I did not know before, and it was the reason for having the rule here.

Apparently, the two comparisons ask different questions. The shuffles have neurons and synapses too, and changing only who connects to whom was enough to lose every night, so the wiring matters to this fly. Whether a connectome is needed to play this night is what the rule asks, and these nights do not show that it is.

Funnily enough, no different is weaker than equal as well. With twenty nights each, the interval on survival reaches about 83 seconds to either side, so a real advantage of half a minute would not show up here, and neither would a small disadvantage. FlyWire won five nights against two, which leans the way I wanted, but the interval includes zero and I can't claim it.

What settles it for me is that the comparisons, the order and the number of nights were committed before the first one was played. I ran the analysis on partial results twice, at 52 and at 79 nights, and changed nothing because of what it said. The rule was there so that the fly could fail to beat it. Dropping it now, or adding nights until the interval cleared zero, would be what made the experiment invalid.

### Why The Shuffles Lost

This part was not registered. I looked at it after seeing the partial results, so it explains the nights without adding evidence to the comparison.

| Brain | Left door shut | Right door shut | DNp01 with no input, left | DNp01 with no input, right |
|---|---|---|---|---|
| FlyWire | 10% | 4% | 0.00% | 0.00% |
| rule | 41% | 6% | 0.00% | 0.00% |
| matched 0 | 95% | 98% | 2.24% | 11.24% |
| matched 1 | 20% | 99% | 0.13% | 11.03% |
| matched 2 | 98% | 98% | 8.96% | 8.07% |

The first two columns are the share of recorded frames with that door shut. The other two are the share of frames on which DNp01, the neuron that closes the door, fired when nothing had reached the brain for more than ten frames.

In the shuffles that neuron fires with nothing in front of it. A door hold lasts about 49 frames and every spike renews it, so the doors hardly open again. Matched 0 and matched 2 keep both shut and run out of power near 300 seconds, which is the steady ending I noticed at the halfway note. Matched 1 jams only the right door and leaves the left one open for most of the night. [Experiment 21](21-tuned-equally.md) calibrated the activity of the whole network and not the resting rate of this neuron.

So the wiring that FlyWire has and the shuffles lost includes one that keeps the door neuron quiet until something comes. That is a real property of the wiring, but it is a smaller claim than saying FlyWire sees the danger better, and these nights cannot tell the two apart. It would take a new experiment, registered before it is played, with shuffles whose DNp01 is as quiet at rest as FlyWire's and a player that never shuts a door.

### What Changed During The Nights

- The nights were played on four commits, 16 on df6c870, 36 on 2d8b8de, 27 on 82b6e52 and 21 on 3b5b970. The last one moved modules into packages. The FlyWire network gave the same spikes before and after it, compared by hash over 120 frames of a recorded night.
- The first 52 nights were played on 18 December and the other 48 on 23 December. On the second day the game was opened from its own executable instead of through Steam, which the results file does not record.
- Every line records `uncommitted_changes: false`. For the 27 nights on 82b6e52 I had told git to ignore the results file, which grows during the runs, so there the field speaks for the rest of the code. The last 21 were played from a separate clean checkout, with the same `tuning.toml`.
- The raw traces and the frames are still only on my machine. What is in the repository is one line per night.

### Where This Can Still Go Wrong

- The panel draws the four connectome brains and not the rule, which has nothing to draw, so the machine carries a little more load on their nights.
- Night 3 is one night of the game. A brain that wins night 3 and loses night 4 would not show here.
- The shuffles keep each neuron's degrees and outgoing weights. A shuffle that keeps the cell types would be a harder test for the wiring.

| Version | Description | Author(s) | Date | Reviewer(s) | Review Date |
|---|---|---|---|---|---|
| 1.0 | Fixed the arms, the night, the order, the measures, the analysis and the exclusions of a hundred live nights before playing any | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-11-05 | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-11-05 |
| 1.1 | Recorded the code changes since the registration, the first pilot, and the two changes made before the first counted night, the saved game frames and the settings of every night | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-12-18 | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-12-18 |
| 1.2 | Corrected how a win is judged after a won night was recorded as lost, and judged the sixteen nights already played again | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-12-18 | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-12-18 |
| 1.3 | Recorded the first 52 nights as a progress note, with the three wins and what the registered analysis reads so far | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-12-19 | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-12-19 |
| 1.4 | Added the result of the hundred nights, whether the experiment is still valid with the rule this close to FlyWire, why the shuffles lost, and what changed during the nights | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-12-23 | [Artur Mendonça Arruda](https://github.com/ArtyMend07) | 2026-12-23 |
