# Refit the true triple with restarts where the keep-one search could not fit it (roadmap #115)

**Date:** December 4, 2026 · **Status:** done; the rule holds: #106's restarts fit the true triple to every label on
both 219 and 220, so a later item adds restarts to the keep-one search where it finds no perfect fit · **Cost:** CPU,
under 0.02 core-hours.

On 219 and 220 the screened keep-one search refitted the true triple (screen ranks 2,923 and 99, #114) and found no
perfect fit. #106's restarted fitter starts again from its grid's 20 best points on a fit that misses 1 to 30 labels;
it was built for keep-two searches and is not used in the keep-one search. `restart_true.py` refits each case's true
triple, in every equivalent form in the keep-one list, with the stock fitter and with #106's restarted fitter on the
same final labels.

The rule, fixed in #115 before computing: if the restarts fit the true triple to every label on both cases, a later
item adds restarts to the keep-one search where it finds no perfect fit; otherwise the two are recorded as fitter
limits and the width-32 search line of work closes.

```bash
python experiments/locate-repair/restart_true.py
```

Evidence is in `evidence/restart-true/` (`restart-true.json`: each form's labels missed by the stock and restarted
fitters, the best of the 20 starts, and the restarted fit's disagreement where it fits every label).

## Results (measured)

| Case | Form of the true triple | Final labels | Stock fit misses | Restarted fit misses | Restarted disagreement |
|---|---|---|---|---|---|
| 219 | hidden 34, out 23, out 27 | 1,096 | 18 | 0 | 0.0020% |
| 219 | hidden 34, out 23, out 59 | 1,096 | 18 | 0 | 0.0025% |
| 219 | hidden 34, out 27, out 55 | 1,096 | 18 | 0 | 0.0025% |
| 219 | hidden 34, out 55, out 59 | 1,096 | 21 | 0 | 0.0025% |
| 220 | hidden 8, hidden 32, hidden 44 | 1,096 | 23 | 0 | 0.0004% |

("hidden" is a hidden-layer weight, "out" an output weight; 219's four forms differ by equivalent twins.)

1. **The rule holds.** On both cases the restarted fitter fits every form of the true triple to all 1,096 final
   labels, where the stock fitter's single start misses 18 to 23. Each miss is inside #106's restart range (1 to 30).
2. **The restarted fits are close to the original.** 0.0020% to 0.0025% on 219 and 0.0004% on 220, all under the
   line. Both cases' picks already are the true triple and end at 0.0011% and 0.0031% (#114).
3. **Cost.** Under 0.02 core-hours: five stock fits and 100 restarts, 7 to 9 seconds a form.

## Interpretation

- As on #105's 281, the stock fitter's single start can leave the true triple well short of every label, and
  restarting from the grid's best points fixes it. On 219 and 220 the keep-one search's no-fit flag fired for this
  reason, not because the screen cut the true triple.
- Restarts in the keep-one search would put the refitted true triple into 219's and 220's duels against a pick missing
  one label. #114 found that the duel takes such a refit over the pick, as on 302 (inferred: on 219 it would end
  further from the original, 0.0020% against 0.0011%, though still exact). #116 runs the keep-one search with restarts
  on the seven no-fit cases and holds it to #114's rule.
