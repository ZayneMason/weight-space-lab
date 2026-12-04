# Widen the screened keep-one search where it finds no perfect fit (roadmap #114)

**Date:** December 4, 2026 · **Status:** done; the rule does not hold: the wider search puts 304 under the line, exact,
but moves 302 further from the original (0.0033% to 0.0039%, still exact), so it is not adopted and 304 is recorded as
a second rare failure beside 224 · **Cost:** CPU, about 5.7 core-hours.

#113's one failure (304) ran #94's screened keep-one search, found no perfect fit among the 2,000 triples refitted, and
had its true triple ranked 4,167th on the coarse screen. That no fit is perfect is known at run time. `wide_keep_one.py`
takes every width-32 keep-one case whose screened search found no perfect fit (219, 220 and 228 from #109, 252 from
#95, 302, 304 and 339 from #113), reruns the screen, refits the triples ranked 2,001 to 8,000 in the search's own
order, and runs the duel and line step as usual on the pick and any new perfect fits. None of the first 2,000 fit
perfectly, so the perfect fits among the best 8,000 are those among the 6,000.

The rule, fixed in #114 before running: adopt the wider search on a no-fit flag if it puts 304 under the line and
leaves none of the other six further from the original or with fewer faults found; otherwise 304 is recorded as a
second rare failure beside 224.

```bash
python experiments/locate-repair/wide_keep_one.py --repair runs/w114 --workers 4
python experiments/locate-repair/wide_keep_one.py --summary runs/w114
```

Evidence is in `evidence/wide-keep-one/` (`wide-keep-one.json`: each case's source, pick, result before and after,
perfect fits found and their screen ranks, the true triple's screen ranks, the duel's winner, and core-hours).

## Results (measured)

| Case | True triple's screen rank | Perfect fits in ranks 2,001 to 8,000 | Duel winner | Before | After |
|---|---|---|---|---|---|
| 219 | 2,923 | 0 | none | 0.0011%, 3 | 0.0011%, 3 |
| 220 | 99 | 0 | none | 0.0031%, 3 | 0.0031%, 3 |
| 228 | 3,944 | 2 (both true) | refit | 0.0007%, 3 | 0.0001%, 3 |
| 252 | 4,733 | 4 (all true) | refit | 0.0021%, 3 | 0.0006%, 3 |
| 302 | 3,964 | 1 (true) | refit | 0.0033%, 3 | 0.0039%, 3 |
| 304 | 4,167 | 1 (true) | refit | 0.1011%, 1 | 0.0010%, 3 |
| 339 | 6,937 | 4 (all true) | pick | 0.0011%, 3 | 0.0011%, 3 |

(Several ranks count as the true triple where a weight has an equivalent twin; the table gives the best.)

1. **The rule does not hold.** The wider search puts 304 under the line, exact, at 0.0010%, but 302 ends further from
   the original than before: its refitted true triple wins the duel (38 of 44 labels against the pick's 34) and ends
   at 0.0039% against the pick's 0.0033%. Both are the true triple and both are exact, but the rule asked that no case
   move further, so the wider search is not adopted and 304 is recorded as a second rare failure beside 224.
2. **Every perfect fit the wider search found is the true triple.** 5 of the 7 cases find one or more (12 in all), and
   each holds all three broken weights. No wrong triple fit every label in ranks 2,001 to 8,000.
3. **Two cases find nothing, for a different reason.** 220's true triple ranks 99th, inside the first 2,000, and 219's
   ranks 2,923rd, inside the wider band; on both, the stock fitter refits the true triple without reaching every label.
   Their picks already are the true triple, so both end exact, under the line, unchanged.
4. **Where the wider search changed a result, it moved toward the original on three cases (228, 252, 304) and away on
   one (302).** No case lost a fault, and all seven end under the line and exact.
5. **Cost.** About 5.7 core-hours: 0.8 in the seven screens and 4.8 in the 42,000 refits, duels and line steps,
   about 0.8 a case.

## Interpretation

- The flag works as meant: on all five cases where a perfect fit exists in ranks 2,001 to 8,000, the screen had cut
  the true triple, and widening found it. The one loss, 302, is the duel preferring a refit that gets every label
  right over a pick that misses one, which #112 found is how the duel decides throughout (inferred: on 302 the two are
  nearly the same function, both the true triple at under 0.004%).
- With the rule as fixed, the width-32 repair stands at 148 of 150 under the line with #113's pipeline, the two
  failures being 224 (a pick with no broken weight) and 304 (a screen cut that the wider search would have fixed).
- 219 and 220 show a second way a keep-one search can find nothing: the true triple is refitted but the stock fitter
  does not fit it to every label. #106's restarts did that for keep-two searches. #115 refits 219's and 220's true
  triples with them.
