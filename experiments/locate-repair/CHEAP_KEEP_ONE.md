# Make the keep-one search cheap at width 32 (roadmap #94)

**Date:** November 29, 2026 · **Status:** done; the screened keep-one search is adopted · **Cost:** 5.0 core-hours
recorded, about the roadmap's estimate of 5.

In #93 the keep-one search ran on 9 of 38 cases at H = 32 (picks that miss one of #65's final labels), fitted 38,161
triples each and took 37.7 of 98.9 core-hours, yet moved no case across the 0.01% line or to exact. `cheap_keep_one.py`
replays those 9 cases from #93's saved first parts with cheaper searches, chosen before running:

- **keep-two:** #89's keep-two search (478 triples) in place of the keep-one search;
- **screened:** the keep-one search on only the 2,000 triples ranked best by a coarse fit (one 7-point grid a side,
  where the full fit starts with a 21-point grid and two finer ones), refitted in full;
- **none:** no search; the pick goes straight to #82's line step.

Everything after the search is #93's: #85's fitter, #88's refit duel and the line step on any flat winner. The rule,
fixed in advance, was to adopt the cheapest version that loses no case under the line and no exact, then check it on
#90's three keep-one cases at H = 16 (709, 724, 744); all three versions were run there.

The roadmap listed a fourth version, the keep-one search only where the pick is over the line. That gate reads the
pick's disagreement with the true network, which the repair cannot see, so it was not run as a step. Nothing the
repair can see separates the cases instead: all 12 picks here miss exactly one of #65's labels.

```bash
python experiments/locate-repair/cheap_keep_one.py --screen runs/w94 --workers 3                 # coarse screen, H = 32
python experiments/locate-repair/cheap_keep_one.py --arm keep-two --output runs/w94 --workers 4  # then screened, none
python experiments/locate-repair/cheap_keep_one.py --screen runs/w94 --width-16 --workers 3      # the same at H = 16
python experiments/locate-repair/cheap_keep_one.py --arm screened --width-16 --output runs/w94 --workers 3
python experiments/locate-repair/cheap_keep_one.py --score runs/w94
```

Evidence is in `evidence/cheap-keep-one/`: `check.json` (the score, with where each case's true triple and #93's
perfect fits rank in the screen) and one folder of repair records for each version and width (`keep-two/`,
`screened/`, `none/`, `h16-keep-two/`, `h16-screened/`, `h16-none/`). The screens' full scores (5.8 MB) are not
committed; `--screen` rebuilds them in about 8 minutes a case at H = 32.

## Results (measured)

| #93's 9 keep-one cases at H = 32 | under 0.01% | exact | median | same result as #93 | core-hours |
|---|---|---|---|---|---|
| The pick (#93) | 9 | 7 | 0.0014% | | |
| keep-one search (#93) | 9 | 7 | 0.0011% | | 37.72 |
| keep-two | 9 | 7 | 0.0010% | 8 (242 closer) | **0.62** |
| screened, top 2,000 | 9 | **8** | 0.0011% | 7 (242 exact, 228 further) | 3.53 |
| none | 9 | 7 | 0.0017% | 4 (5 further) | 0.01 |

| #90's 3 keep-one cases at H = 16 | 709 | 724 | 744 | core-hours |
|---|---|---|---|---|
| The pick (#90) | 0.0008%, 3 | 0.0005%, 3 | **0.0125%, 1** | |
| keep-one search (#90) | 0.0008%, 3 | 0.0010%, 3 | 0.0001%, 3 | 2.97 |
| keep-two | 0.0008%, 3 | 0.0010%, 3 | 0.0125%, 1 | 0.10 |
| screened, top 2,000 | 0.0008%, 3 | 0.0010%, 3 | **0.0000%, 3** | 0.76 |
| none | 0.0008%, 3 | 0.0005%, 3 | 0.0125%, 1 | 0.00 |

(Each cell is disagreement on the million probe inputs, then broken weights found of 3.)

1. **At H = 32 every version keeps all 9 under the line and none loses an exact.** All 9 picks were already under
   0.01% and 7 exact, so nothing here could be lost on the line.
2. **The keep-two search gives #93's result at 1.7% of the CPU.** 7 of 9 end with the very same edits; 242 keeps the
   same triple at slightly better values (0.0009% against 0.0011%); 249 ends in another triple with the same
   disagreement and broken weights (0.0002%, 2 of 3).
3. **But at H = 16 the keep-two search and no search both fail 744.** Its pick has one broken weight and is over the
   line at 0.0125%; #90's keep-one search fixed it exactly. The keep-two search finds no perfect fit there (a triple
   keeping two of a pick with one broken weight cannot be the true one, as with #92's 210), and no search leaves the
   pick. Both lose a case under the line, so neither can replace the keep-one search.
4. **The screened search keeps every case on all 12, gains one exact and fixes 744.** At H = 32 it brings 242 from
   two broken weights to three and loses 228's small gain (its two perfect fits rank 3,944th and 3,945th, outside the
   2,000; it ends at the pick's 0.0007%, still exact). At H = 16 it fixes 744 exactly, to 0.0000%, with 709 and 724
   as #90.
5. **The coarse fit ranks the true triple well but not always in the top 2,000.** At H = 32 the true triple ranks 5th
   (226), 27th (242), 57th (225), 75th (231), 99th (220), 1,066th (244), 2,579th (249), 3,083rd (219) and 3,944th
   (228) of 38,161; at H = 16, 70th (744), 154th (709) and 368th (724) of 9,481. Of #93's 62 perfect fits, 19 rank in
   the top 2,000 and 34 in the top 5,000. Where the true triple falls outside, the result keeps the pick (219, 228)
   or another perfect fit with the same disagreement (249).
6. **Cost.** 5.0 core-hours: 3.53 for the screened version at H = 32 (1.15 for the coarse screens, about 8 minutes a
   case, and 2.38 for the refits and duels), 0.62 for keep-two, 0.01 for none, and 0.86 for all three at H = 16. The
   screened search is 10.7 times cheaper than the keep-one search at H = 32 and 3.9 times at H = 16. Put in #93's
   place, it would have cut that run from 98.9 to about 64.7 core-hours, 1.7 a case (inferred: the other 29 cases are
   unaffected, since they never ran the keep-one search).

## Interpretation

- The keep-one search is not waste: on #90's 744 it is the only step that rescues a pick over the line. At H = 32 it
  happened not to matter because every gated pick was already close. A gate that knew which picks were close would
  skip it most of the time, but the repair has no such signal (inferred: all 12 gated picks here miss exactly one
  label, whether they are at 0.0005% or 0.0125%).
- Screening keeps what the search is for at a tenth of the cost. The true triple is usually near the top of a coarse
  fit (9 of 12 in the top 1,100), and when it is not the case was already fine. The screen is adopted in place of the
  full keep-one search from here on; the top 2,000 is a fixed cut, not tuned (inferred: at H = 16 it is 21% of the
  list, so the saving is smaller there).
- The no-search arm also shows the line step can hurt on its own: on 242 it moves the pick from 0.0035% to 0.0098%,
  near the line. With the duel in front, the step never ran on 242's winner.
- 12 gated cases is a small check. Running the whole repair with the screen on fresh seeds at H = 32 is #95.
