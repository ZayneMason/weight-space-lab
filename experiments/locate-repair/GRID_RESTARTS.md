# Restart the fitter from more of its grid's best points (roadmap #105)

**Date:** December 2, 2026 · **Status:** done; the rule holds: 7 of 20 restarts fit 281's true triple perfectly, and
only 1 of 477 other triples becomes a new perfect fit, so a later item adds the restarts to #95's search ·
**Cost:** 0.80 core-hours, under the roadmap's estimate of about 1 to 2.

#104 found that case 281's true triple fits 12 of #95's 1,096 final labels short because the fit lands in another
basin, 3.07 spreads from the original value on one weight. The fitter takes a grid of 21 values per weight within 2.5
spreads of the current values, and runs two local grids, a polish, a Nelder-Mead refine and, on a fit 1 to 3 labels
short, #85's nudge, all from the grid's single best point. `grid_restarts.py` reruns those later steps from each of the
grid's 20 best points, ranked by the grid's own score (labels right, then the smaller change), on 281's true triple and,
as a control, on every other triple in 281's keep-two list, all on #95's final labels. Nothing uses the original values.

The rule, fixed in #105 before running: if a start other than the best point fits 281's true triple perfectly and fewer
than 10 of the control triples become perfect fits that the stock fitter left short, a later item adds the restarts to
fits that miss 1 to 30 labels in #95's search and reruns its 50 cases.

```bash
python experiments/locate-repair/grid_restarts.py --run --workers 4
```

Evidence is in `evidence/grid-restarts/` (`grid-restarts.json`: for each of the 478 triples, the stock fit's labels
missed, the 20 grid points' and the 20 restarts' labels missed, and the seconds).

## Results (measured)

| 281's keep-two list, #95's final labels | Stock fitter | Best of 20 restarts |
|---|---|---|
| True triple (hidden weights 41, 54, 56), labels missed | 12 | 0 (7 of 20 starts) |
| Other triples that fit every label | 1 (the pick, 54, 55, 56) | 2 (adds 13, 54, 56) |
| Other triples that miss 1 to 30 labels | 196 | |
| Other triples the restarts improve | | 204 of 477 |

1. **The rule holds.** Starts 5, 6, 9, 13, 15, 16 and 19 of 20 (counting the grid's best point as 1) fit the true
   triple perfectly; the others stop at 12 labels missed, as the stock fit does. The best grid point misses 19 labels
   and the 20th best 27, so nothing in the grid's own ranking marks the starts that reach the right basin.
2. **One control triple becomes a new perfect fit.** Hidden weights 13, 54 and 56, which the stock fitter leaves 11
   labels short, fit every label from 7 of 20 starts. That is the triple #102's pick edited. With the pick's own
   weights, it and the true triple would be the three perfect fits the duel has to choose between on 281.
3. **The restarts improve many fits without making them perfect.** 204 of the 477 control triples get fewer labels
   wrong from some start; all but one stay short.
4. **The first start reproduces the stock fitter.** From the grid's best point the restart matches the stock fit's
   labels missed on 476 of 478 triples; the two that differ miss over 120 labels either way.
5. **Cost.** 0.80 core-hours: about 6 seconds per triple for the stock fit, the grid and 20 restarts, four triples at a
   time on four cores.

## Interpretation

- 281's miss is a start problem: the fitter's own grid holds starts in the original values' basin, but its single best
  point is not one of them.
- Adding restarts to #95's search would give its duel the true triple on 281, alongside #102's pick's triple and #95's
  pick (inferred: whether the duel then takes the true triple on #95's labels is untested; on #102's it took the true
  one over #102's pick's triple).
- Restarts can also turn a wrong triple into a perfect fit, which adds work for the duel; on 281 it was one triple of
  477 (inferred: other cases may differ). #106 adds the restarts to fits that miss 1 to 30 labels in #95's search on
  all 50 cases, under #95's rule.
