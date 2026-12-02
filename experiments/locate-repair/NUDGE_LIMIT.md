# Raise the nudge limit where a true triple fits a few labels short (roadmap #104)

**Date:** December 2, 2026 · **Status:** done; the rule fails: a nudge with the limit raised to 30 leaves 281's true
triple 12 labels short, because the fit sits in another basin, about 3 spreads from the original values · **Cost:**
0.55 core-hours, under the roadmap's estimate of about 1 to 3.

#103 found that case 281's true triple is in both of #95's search lists, but that on #95's 1,096 final labels the
fitter gets 12 wrong on it, while #85's nudge step only runs on fits that miss 1 to 3. `nudge_limit.py` asks how often
this happens and whether a looser nudge fixes it. On each of #95's 50 cases it takes the list that case's search draws
from (the screened keep-one list where the pick misses a final label, the keep-two list elsewhere), refits every true
triple in it on the case's final labels with #85's fitter, and nudges each fit that misses 1 to 30 labels with the
limit raised to 30. `--values` then compares 281's fit with the broken weights' original values.

The rule, fixed in #104 before running: if the raised limit fits 281's true triple perfectly, a later item reruns
#95's search with that limit on every case where it changes a true triple's fit, and adopts it only if no case leaves
the line and no exact is lost.

```bash
python experiments/locate-repair/nudge_limit.py --run --workers 4
python experiments/locate-repair/nudge_limit.py --values 281
```

Evidence is in `evidence/nudge-limit/` (`nudge-limit.json`, each case's search, its true triples and their fits;
`values-281.json`, 281's fit against the original values).

## Results (measured)

| #95's 50 cases | Cases |
|---|---|
| A true triple in the list fits every final label | 46 |
| No true triple in the list | 3 (252, 256, 283) |
| A true triple in the list misses 1 to 30 labels | 2: 272 (23), 281 (12) |
| Of those, no other true triple fits every label | 1 (281) |
| Fixed by the nudge with the limit raised to 30 | 1 (272) |

| 281's true triple | Original value | Broken value | Fitted value | Fitted minus original, spreads |
|---|---|---|---|---|
| hidden weight 41 | -0.7929 | -2.8858 | -0.7684 | 0.024 |
| hidden weight 54 | -1.1272 | 0.9201 | 2.0436 | 3.068 |
| hidden weight 56 | 0.9666 | 2.3933 | 0.1652 | -0.775 |

1. **The rule fails.** With the limit raised to 30, the nudge runs on 281's true triple and leaves it at 12 labels
   wrong: no step it tries gets fewer wrong.
2. **The fit is in another basin.** The original values get all 1,096 labels right. The fit gets one weight right to
   0.024 spreads but puts weight 54 3.07 spreads and weight 56 0.78 spreads away. The nudge moves at most 0.05 spreads
   a step from the fit (inferred: too little to leave the fit's basin).
3. **281 is the only case where a fitter miss decides the search.** 46 of 50 cases have a true triple in the list that
   fits every label. 272's list has two true triples (hidden weights 1 and 42 with weight 30 or weight 62, which
   count as the same fault); one misses 23 labels and the raised nudge fixes it, but the other already fit every
   label, and #95's result on 272 was already exact. On 281 the one true triple in the list is the one fitted short.
4. **The other three cases have no true triple to find.** 252 and 256 ran the screened keep-one search and the screen
   ranked their true triples past its 2,000 (#95's `screen.json`); 283's pick holds only one broken weight, so the
   keep-two list, which keeps two of the pick's weights, cannot hold all three. 252's pick and result were already
   exact; 256 and 283 end under the line with one fault found.
5. **Cost.** 0.55 core-hours, almost all of it the coarse screen on the 6 keep-one cases; the true-triple fits take
   about a second each.

## Interpretation

- Raising the nudge limit is safe but changes no outcome on #95's 50 cases (inferred: the only fit it fixes is on a
  case that already had a perfect true triple and an exact result).
- 281 needs a fit that starts in the original values' basin. The fitter starts its local grids and refine from the
  single best point of a 21-point-per-weight grid (inferred: on #95's labels that point lies in the wrong basin, and
  on #102's labels it did not). #105 restarts the local steps from more of the grid's best points.
- 252 and 256 are screen misses, which #94 accepted when it adopted the 2,000-triple screen; 283 is a pick with too
  few true edits for the keep-two search.
