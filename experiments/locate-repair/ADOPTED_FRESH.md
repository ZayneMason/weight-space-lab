# Run the adopted width-32 repair on 50 fresh seeds (roadmap #113)

**Date:** December 4, 2026 · **Status:** done; the rule holds: 49 of the 50 end under the line, so both adopted
changes stay; the one failure (304) is the screened keep-one search cutting the true triple · **Cost:** CPU, about
76 core-hours (67 in the first part, 9 in the search, duel and line step).

Two changes were adopted on the width-32 cases they were chosen on: #102's two-pass committee at 10,000 triples in every
committee build of the first part (chosen on #95's 16 three-stage cases) and #110's narrow gate in the search, which
restarts the fitter with reuse (#108) only where a keep-two search leaves at most one perfect fit (chosen on #95's and
#109's 100 cases). `adopted_fresh.py` runs the whole repair with both on seeds 300 to 349, which nothing had been run
on at width 32: #102's first part, #95's search (screened keep-one search where the pick misses a final label,
keep-two search elsewhere), refit duel and line step, and the restarted search where the gate fires.

The rule, fixed in #113 before running: keep both changes if at least 48 of the 50 end under the line; otherwise a
later item reruns the failing cases with #95's first part and stock search to find which change is at fault.

```bash
python experiments/locate-repair/adopted_fresh.py --output runs/w113 --part 0 --parts 4    # first part, 4 parts
python experiments/locate-repair/adopted_fresh.py --repair runs/w113 --workers 4           # search to line step
python experiments/locate-repair/adopted_fresh.py --summary runs/w113
python experiments/locate-repair/adopted_fresh.py --ranks runs/w113                        # no-fit cases' screens
```

Evidence is in `evidence/adopted-fresh/` (`adopted-fresh.json`: the pick, stock and final tallies, each case's
stages, search, pick, result and gate counts, and core-hours by part; `screen.json`: where the true triple ranks in
the keep-one screen on the three cases whose search found no perfect fit; `first-part/`, `labels/` and `counts/`: each
case's first-part row, final labels and fit-cache counts).

## Results (measured)

| 50 fresh width-32 cases (seeds 300 to 349) | Pick | Final |
|---|---|---|
| Under the line (0.01%) | 46 | 49 |
| Under 0.1% | 49 | 49 |
| Exact (all three faults found) | 35 | 38 |
| Median disagreement | 0.0013% | 0.00095% |

| Broken weights in the pick | Cases | Keep-one searches | Under the line | Exact |
|---|---|---|---|---|
| 3 | 35 | 6 | 35 | 34 |
| 2 | 12 | 2 | 12 | 3 |
| 1 | 3 | 2 | 2 | 1 |
| 0 | 0 | 0 | 0 | 0 |
| All | 50 | 10 | 49 | 38 |

| Core-hours | Total | A case |
|---|---|---|
| First part (#102's, two-pass committee) | 66.9 | 1.34 |
| ...of which the 18 three-stage cases | 45.8 | 2.54 |
| Stock search, duel and line step | 7.9 | 0.16 |
| Restarted search where the gate fires (4 cases) | 1.3 | 0.32 |

1. **The rule holds.** 49 of the 50 end under the line, one more than the rule asks. Both changes stay.
2. **The one failure is the screen, not either change.** 304's pick holds one broken weight and misses 10 final labels,
   so it runs the screened keep-one search. Of the 38,161 triples keeping one of the pick's weights, the true triple
   ranks 4,167th on #94's coarse screen, and only the best 2,000 are refitted. None of the 2,000 fits perfectly, so
   there is no duel, and the case ends where its pick did: 0.1011%, 1 fault found.
3. **Every keep-one search that found no perfect fit had its true triple cut.** Three of the 10 keep-one searches
   found none: 302, 304 and 339. Their true triples rank 3,964th, 4,167th and 6,937th on the screen. 302's and 339's
   picks already are the true triple, so both end exact, under the line, where their picks did.
4. **The gate fires on 4 cases and changes nothing.** 301, 315, 338 and 343 each leave one perfect fit after a keep-two
   search, and in each that fit is already the true triple. The restarts reuse all 478 cached fits, improve 31 to 212
   of them, and make no new perfect fit; every result is the stock search's. The restarts cost 1.3 core-hours.
5. **The search brings three picks over the line under it.** 330 (0.0203%), 344 (0.0235%) and 348 (0.0463%) end
   between 0.0005% and 0.0016%, and 344 and 348, keep-one cases whose picks hold one and two broken weights, end exact.
   44 of the 50 searches find the true triple among their perfect fits.
6. **The duel trades exactness on one case.** 342's pick holds all three broken weights and the case ends with two,
   under the line. Six cases end further from the original than their pick but all under the line (301, 316, 319, 326,
   343, 347).
7. **The first part costs more than planned.** 1.34 core-hours a case against #113's planned 1.2, and 76 core-hours in
   all against 60 to 70. The 18 three-stage cases take 46 of the 67 first-part hours, up to 3.9 hours each (316).
8. **Cost.** About 76 core-hours: 66.9 in the first part, 7.9 in the stock search, duel and line step, 1.3 in the
   restarts, and 0.5 for the screen ranks.

## Interpretation

- Both changes pass a test on cases they were not chosen on, but neither is credited by it: the gate changed no result
  here, and this run has no first part without the two-pass committee to compare against (inferred: on fresh seeds
  the two-pass committee at least does no harm, since the picks look as good as #95's and #109's: 47 of 50 hold two
  or three broken weights, against 91 of 100).
- With #95, #109 and this run, the width-32 repair puts 148 of 150 cases under the line. The two failures fail at
  different steps: 224's pick holds no broken weight (#111), and 304's screen cuts a true triple its search could
  otherwise reach.
- The screen has cut the true triple before: on #95's 252 it ranks 4,733rd, and that case too ended under the line
  only because its pick already was the true triple. In all four, the screened search found no perfect fit at all,
  which is known at run time (inferred: "no perfect fit among the 2,000" is a cheap flag for a screen that went wrong,
  as #49's flag was for #48's wider pair screen). #114 refits the next 6,000 by screen rank, which would reach all four
  true triples, only where that flag fires.
