# Add restarts to the keep-one search where it finds no perfect fit (roadmap #116)

**Date:** December 4, 2026 · **Status:** done; the rule holds, since no case moves: the restarts make one perfect fit
(220's true triple), which ties the pick in the duel, so every result is unchanged. Restarts on the no-fit flag are
adopted by the rule, though they changed nothing here · **Cost:** CPU, about 13.2 core-hours.

#115 found that #106's restarts fit 219's and 220's true triples where the stock fitter misses 18 to 23 labels.
`restart_keep_one.py` reruns the screened keep-one search on its 2,000 triples, with #106's restarted fitter in the
search (restarts from the grid's 20 best points on fits missing 1 to 30 labels; the duel's and line step's fits stay
stock), on the seven width-32 keep-one cases whose screened search found no perfect fit, then the duel and line step
as usual.

The rule, fixed in #116 before running and the same as #114's: adopt the restarts on the no-fit flag if they leave
none of the seven further from the original or with fewer faults found; otherwise the keep-one search stays as it is
and the width-32 search line of work closes.

```bash
python experiments/locate-repair/restart_keep_one.py --repair runs/w116 --workers 4
python experiments/locate-repair/restart_keep_one.py --summary runs/w116
```

Evidence is in `evidence/restart-keep-one/` (`restart-keep-one.json`: each case's result before and after, the
perfect fits found and the broken weights each holds, the duel, the restart counts and the seconds).

## Results (measured)

| Case | True triple's screen rank (#114) | Fits restarted of 2,000 | Made perfect | Result before and after | Core-hours |
|---|---|---|---|---|---|
| 219 | 2,923 | 1,991 | 0 | 0.0011%, 3 | 3.42 |
| 220 | 99 | 723 | 1 (true) | 0.0031%, 3 | 1.72 |
| 228 | 3,944 | 508 | 0 | 0.0007%, 3 | 1.18 |
| 252 | 4,733 | 954 | 0 | 0.0021%, 3 | 1.95 |
| 302 | 3,964 | 104 | 0 | 0.0033%, 3 | 0.63 |
| 304 | 4,167 | 188 | 0 | 0.1011%, 1 | 0.66 |
| 339 | 6,937 | 1,995 | 0 | 0.0011%, 3 | 3.61 |

1. **The rule holds because nothing moves.** No case ends further from the original or with fewer faults, and none
   ends closer. By the rule as fixed, restarts are adopted in the keep-one search where it finds no perfect fit.
2. **Only 220 could gain, and it did not.** 220 is the one case whose true triple is among the 2,000 refitted; the
   restarts fit it to every label, and it ties the pick on all 66 duel labels, so the pick is kept. The other six
   true triples rank 2,923rd or lower, outside the search, so restarts cannot reach them. The roadmap item named 219
   as a reason to run this; that was a mistake: #115 refitted 219's true triple directly, and it ranks 2,923rd,
   outside the 2,000.
3. **No wrong triple fits.** Across 14,000 fits and 6,463 restarts, the only perfect fit is 220's true triple.
4. **Restarts are costly where nearly every fit qualifies.** On 219 and 339, 1,991 and 1,995 of 2,000 fits miss 1 to
   30 labels and are restarted, at 3.4 to 3.6 core-hours a case. In #113 the stock keep-one search, screen included,
   cost 0.29 to 0.50.
5. **Cost.** About 13.2 core-hours for the seven cases.

## Interpretation

- Adopted by the rule, the restarts are worth little: on these seven they changed no result and cost up to 3.6
  core-hours a case, against about 1.3 for a case's first part. Where the flag fires about 3 times in 50 cases (#113),
  they would add about 0.11 core-hours a case on average (inferred from #113's 3 in 50 and this run's mean of 1.9).
- The keep-one no-fit flag has two causes, now both measured: a screen cut (#114: 304, 228, 252, 302, 339) and a
  stock fit short of every label (#115: 220, and 219 in the wider band). With the wider band not adopted, a screen cut
  stays unfixed; the restarts reach only the second cause.
- The width-32 search line of work ends here. The first part now costs most: 66.9 of #113's 76 core-hours, about
  half of it (32.9) recorded as #71's stage. #117 asks, from #113's evidence and a rerun of the search, whether the
  pipeline needs that stage at width 32.
