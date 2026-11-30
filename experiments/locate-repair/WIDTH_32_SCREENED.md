# Run the repair with the screened keep-one search on 50 fresh seeds at width 32 (roadmap #95)

**Date:** November 30, 2026 · **Status:** done on seeds 250 to 299 at H = 32 · **Cost:** 104.2 core-hours recorded,
above the roadmap's estimate of 85 because the first part cost 1.9 core-hours a case, not 1.5.

#94 adopted one change to the fixed order of #92 and #93: where the pick misses one of #65's final labels, the
keep-one search fits only the 2,000 triples a coarse 7-point grid ranks best, refitted in full, not all 38,161.
`width_32_screened.py` runs `width_32.py` with that change, fixed in advance, on 50 seeds nothing had been run on at
H = 32 (250 to 299), and writes its evidence to its own folder:

- #83's first part (#65's stage with its network saved, #71's stage and #81's gated duel), giving the pick;
- the screened keep-one search where the pick misses one of #65's final labels, #89's keep-two search elsewhere, both
  with #85's fitter, then #88's refit duel;
- #82's flat-line step on any flat winner, with #90's gated version scored beside it.

Nothing was tuned during the run. To use all four cores near the end, a few cases ran in a second process; a case
whose saved file already exists is skipped, so each case ran once and its recorded seconds are its own.

```bash
python experiments/locate-repair/width_32_screened.py --output runs/w95 --part 0 --parts 4    # first part, parts 0 to 3
python experiments/locate-repair/width_32_screened.py --repair runs/w95 --workers 4           # search, duel, line step
python experiments/locate-repair/width_32_screened.py --score runs/w95
python experiments/locate-repair/width_32_screened.py --ranks runs/w95 --workers 4            # true triple's screen rank
```

Evidence is in `evidence/width-32-screened/`: `width-32-screened.json` (every case's search, candidates, duel, chosen
network, line step and seconds), `check.json` (the score), `screen.json` (where the true triple ranks in each gated
case's coarse screen), `first-part/` (each case's first part), `duel/` (each duel's rounds and labels right, for the
49 cases with candidates) and `labels/` (#65's final labels for each case).

## Results (measured)

| 50 fresh cases at H = 32 | under 0.01% | exact | median disagreement | over the line |
|---|---|---|---|---|
| #65's own repair (this run) | 34 | 21 | 0.0034% | 16 cases |
| The pick (#71, #81) | 46 | 29 | 0.0015% | 257, 266, 281, 287 |
| Search and refit duel | 49 | 31 | 0.0007% | 281 |
| Then the line step on any flat winner (the result) | **49** | **31** | **0.00085%** | 281 (0.0224%) |
| #90's order, line step only on a kept pick | 49 | 31 | 0.00075% | 281 |

| The same order elsewhere | cases | under 0.01% | exact | core-hours a case |
|---|---|---|---|---|
| #90, fresh seeds at H = 16 | 50 | 50 (100%) | 36 (72%) | 0.62 |
| #92 and #93, full keep-one search, H = 32 | 50 | 49 (98%) | 34 (68%) | 2.29 |
| This run, screened keep-one search, H = 32 | 50 | **49 (98%)** | **31 (62%)** | **2.08** |
| All 100 at H = 32 | 100 | 98 (98%) | 65 (65%) | 2.19 |

| The 6 gated cases (screened keep-one search) | pick | result | true triple's best rank of 38,161 |
|---|---|---|---|
| 252 | 0.0021%, 3 | 0.0021%, 3 (no perfect fit) | 4,733 |
| 256 | 0.0011%, 1 | 0.0002%, 1 | 2,909 |
| 257 | **0.0406%, 1** | **0.0004%, 3** | 391 |
| 258 | 0.0015%, 2 | 0.0015%, 2 | 435 |
| 275 | 0.0025%, 2 | 0.0010%, 2 | 510 |
| 287 | **0.0258%, 2** | **0.0025%, 3** | 19 |

(Each cell is disagreement on the million probe inputs, then broken weights found of 3.)

| Why the 19 results short of exact stop there | cases |
|---|---|
| The true triple is a perfect fit and among the candidates, but the duel picks another | 16: 258, 263, 264, 267, 268, 270, 271, 275, 276, 285, 293, 295, 296, 297, 298, 299 |
| The pick has one broken weight, so no triple keeping two of its weights is the true one | 1: 283 |
| The true triple is in the searched list but not among the perfect fits | 2: 256 (outside the screen's 2,000), 281 |

1. **49 of 50 end under the line, as in #93, and 31 exact (62%) against 34 (68%).** The pick leaves 4 over; the
   search and duel bring 3 of them under (257, 266, 287). The one left over is 281: its pick has two of the three
   broken weights at 0.0224%, the keep-two search's 478 triples include the true one, but the only triple that fits
   every label is the pick's own, and the duel keeps it. The worst result under the line is 273 at 0.0031%; 269 ends
   with no disagreement on the million probe inputs.
2. **The screened keep-one search is the step that rescues the two worst picks.** It ran on 6 cases (12% of them,
   against 9 of 38 in #93). On 257 (0.0406%, one broken weight) and 287 (0.0258%, two) it finds the true triple and
   ends exact, at 0.0004% and 0.0025%; both are the kind of pick #94 kept the keep-one search for (#90's 744). The
   keep-two search could not have fixed 257, whose pick has one broken weight.
3. **The screen keeps the true triple on 4 of 6 gated cases.** It ranks 19th to 510th where it is kept. On 252
   (4,733rd) the pick is already exact and stays; on 256 (2,909th) the search finds 926 other perfect fits, and the
   duel's winner has one broken weight, like the pick, at 0.0002%, under the line.
4. **Ties are now almost all of what stops exact: 16 of 19** (10 of 13 in #93). In each the true triple fits every
   label and is a candidate, and the duel picks another perfect fit. Against the pick the search and duel gain 4 exact
   (257, 284, 287, 289) and lose 2 (276, 295), both to tied candidates that end at or under 0.0013%.
5. **The line step changes four networks, three for the worse.** 8 duel winners are flat. The step moves 253 closer
   (0.0016% to 0.0012%) and 255, 273 and 283 further (283 from 0.0001% to 0.0009%), all under the line and none
   across exact.
6. **Cost.** 104.2 core-hours: 95.0 for the first part (47.1 for #65's stage, 47.9 for #71's; median 0.83 a case,
   while 257, 250, 266 and 284 take 5.6 to 7.0, all three-stage cases), 2.29 for the 6 screened keep-one searches (18
   to 27 minutes each, screen included, against 2.8 to 4.9 hours in #93), 2.61 for the 44 keep-two searches (median
   202 seconds) and 4.27 for the duels and line steps (3,517 labels; median 38 a case, 258 and 267 ask the most, 256).
   That is 2.08 a case, against 2.60 in #93 and 0.62 in #90; the search, duel and line step together are 0.18 a case
   and the first part is 91% of the run.

## Interpretation

- With the screen fixed in advance, 50 fresh seeds at H = 32 give the same count under the line as #92 and #93's 50
  (49) and 3 fewer exact (31 against 34). The exact rates are within noise of each other (inferred: 95% intervals of
  about 48% to 75% and 54% to 79%). Over all 100 seeds at H = 32 the fixed order puts 98 under the line and 65 exact.
- The screen does what #94 said it would: it costs a tenth of the full keep-one search a case and keeps the search's
  one job, rescuing a pick far over the line (257, 287). Where it drops the true triple (252, 256) the case was already
  under the line and stays there (inferred: the full search would probably have made 256 exact, since its true triple
  ranks 2,909th, but no case under the line depends on the cut).
- Exact is now mostly a tie-break question, not a search question: 16 of the 19 short of exact have the true triple
  among the candidates, and #91 found such tied refits are the same function, so (inferred) exact undercounts how often
  the repaired network is right.
- 281 is new: a pick with two broken weights over the line whose true triple, in the keep-two list, does not fit every
  label (inferred: refitted on #65's labels, the true triple's values land a little off them). It and #93's 224 are
  the only misses of the line in 100 seeds at H = 32.
- Cost has moved to the first part. #71's stage costs as much as #65's, and the slowest cases are the 16 that run
  #65's three stages. Finding where those hours go, and whether a cheaper first part keeps the same picks, is #96.
