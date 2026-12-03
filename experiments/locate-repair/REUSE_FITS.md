# Reuse the stock search's fits in the gated restarts (roadmap #108)

**Date:** December 3, 2026 · **Status:** done; the rule holds, narrowly: all 5 gated cases match #106 and the gated
search takes 6.94 core-hours, under the 7.21 (a third of #106's) the rule allows, so the gate with reuse is adopted,
pending a test on fresh seeds · **Cost:** 2.7 core-hours, within the roadmap's estimate of about 2 to 4.

#107 gated #106's grid restarts to the 5 of #95's 50 width-32 cases where the stock search leaves at most one perfect
fit (250, 252, 272, 281 and 292). It kept #106's 50 cases under the line and 32 exact, but its search took 7.54
core-hours, because a gated case's restarted search refitted every triple before restarting. `reuse_fits.py` runs each
gated case twice in one process: first #95's stock search, duel and line step, caching every search fit; then #106's
restarted search, which takes each triple's stock fit from the cache and restarts only the fits that miss 1 to 30
labels. The two searches are timed separately.

The rule, fixed in #108 before running: adopt the gate with reuse if all 5 cases' results match #106's and the gated
search (#95's stock search on the other 45, plus the measured stock search and restarts on the 5) is under a third of
#106's 21.62 core-hours.

```bash
python experiments/locate-repair/reuse_fits.py --repair runs/w108 --workers 4
python experiments/locate-repair/reuse_fits.py --summary runs/w108
```

Evidence is in `evidence/reuse-fits/` (`reuse-fits.json`: for each gated case, whether the stock pass matches #95 and
the restart pass matches #106, both passes' search seconds, the cache's counts and the restarts' counts).

## Results (measured)

| Gated case | Search | Stock search, s | Restarts with reuse, s | #106's restarted search, s | Fits restarted |
|---|---|---|---|---|---|
| 250 | keep-two | 206 | 518 | 708 | 96 of 478 |
| 252 | keep-one | 933 | 4,199 | 5,069 | 954 of 2,000 |
| 272 | keep-two | 159 | 1,274 | 1,474 | 285 of 478 |
| 281 | keep-two | 207 | 1,046 | 1,136 | 197 of 478 |
| 292 | keep-two | 207 | 864 | 1,135 | 159 of 478 |

| Search core-hours on #95's 50 cases | #106, restarts everywhere | #107, gated | #108, gated with reuse |
|---|---|---|---|
| Stock search on the other 45 | | 4.27 | 4.27 |
| The 5 gated cases | | 3.28 | 2.67 |
| In all | 21.62 | 7.54 | 6.94 |

1. **The rule holds.** Every gated case's restart pass gives the same pick, perfect fits, duel, chosen fix and result
   as #106, and every stock pass the same as #95. The gated search comes to 6.94 core-hours, under the 7.21 allowed.
2. **The cache does its job.** Every search fit on the restart pass came from the cache (3,912 of 3,912); none was
   refitted. The restarts alone take 2.19 core-hours on the 5 cases, 83% of #106's restarted search on them.
3. **The margin is small.** The stock passes here ran faster than #95's own (0.48 core-hours on the 5 against 0.63).
   With #95's timings for the stock search on the 5, the gated search would be 7.09, still under 7.21.
4. **252 is most of the cost.** Its keep-one search, which found no perfect fit, takes 1.43 of the 5 cases' 2.67
   core-hours, and none of its 954 restarts makes a new perfect fit.
5. **Cost.** 2.7 core-hours, almost all of it the two searches; the duels and line steps on these 5 cases are short.

## Interpretation

- On #95's 50 cases, the gated restarts with reuse give #106's result (50 under the line, 32 exact) at 1.4 times #95's
  search cost instead of 4.4 times, and with 165 more duel labels instead of 997 (#107's count).
- The gate was chosen after seeing these 50 cases. #109 runs #95's stock pipeline and the gated restarts with reuse on
  #92's and #93's 50 width-32 cases (seeds 200 to 249), whose first parts and labels already exist, to see whether the
  gate fires where the stock search falls short there too (inferred: nothing here shows how often a case with two or
  more stock perfect fits would also need restarts).
- 252's restarts made nothing new; a keep-one case with no perfect fit may need a different cut (inferred: one case).
