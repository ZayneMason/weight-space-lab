# Restrict the gated restarts to keep-two searches (roadmap #110)

**Date:** December 3, 2026 · **Status:** done; the rule holds: on all 100 cases the narrower gate gives the same
results as #109's and cuts the restarted search from 8.89 to 3.16 core-hours, so it is adopted, pending fresh first
parts · **Cost:** under 0.01 core-hours (read from #108's and #109's runs).

#107's gate restarts the fitter from its grid's 20 best points where the stock search leaves at most one perfect fit,
and #108 has the restarts reuse the stock search's fits. Over #95's 50 width-32 cases (#108) and #92's and #93's 50
(#109), the gate fired on 15 cases and changed one result for the better: 281, a keep-two case. `narrow_gate.py`
reads each gated case's stock and restarted results, duel labels and restarted-search seconds from the two runs and
compares #109's gate with a narrower one that restarts only keep-two searches.

The rule, fixed in #110 before computing: adopt the narrower gate if, on all 100 cases, it gives the same results as
#109's gate and cuts the restarted-search core-hours by at least half.

```bash
python experiments/locate-repair/narrow_gate.py --table runs/w108 runs/w109
```

Evidence is in `evidence/narrow-gate/` (`narrow-gate.json`: both gates' cases, results by set, duel labels and
restarted-search core-hours, and each gated case's stock and restarted result, duel labels and seconds).

## Results (measured)

| 100 width-32 cases | Stock search | #109's gate | Keep-two only |
|---|---|---|---|
| Cases restarted | 0 | 15 | 10 |
| Under the line: #95's cases / #92's and #93's | 49 / 49 | 50 / 49 | 50 / 49 |
| Exact: #95's cases / #92's and #93's | 31 / 35 | 32 / 35 | 32 / 35 |
| Labels asked in the duel | 5,840 | 6,171 | 6,105 |
| Search core-hours (stock plus restarts) | 9.50 | 18.38 | 12.66 |

1. **The rule holds.** Dropping the five keep-one cases (219, 220, 226, 228 and 252) changes no result on any of the
   100 cases, and the restarted search falls from 8.89 to 3.16 core-hours, a cut of 64%.
2. **14 of the 15 gated cases were already exact.** Only 281 was not; its restarts take it from 0.0224% with 2 faults
   found to 0.0003% with all 3. The restarts move one other result, 237, from 0.0028% to 0.0040%, still exact.
3. **The keep-one cases were the expensive ones.** Each restarts most of its 2,000 fits; 219 alone takes 8,382
   seconds. The costliest keep-two case is 200 at 2,346 seconds.
4. **The duel barely notices.** The narrower gate asks 265 more duel labels than the stock search over 100 cases,
   166 of them on 281.
5. **Cost.** Under 0.01 core-hours: every figure is read from #108's and #109's runs.

## Interpretation

- With the narrower gate, the restarts cost 1.33 times the stock search (12.66 against 9.50 core-hours) and fix the
  one case of 100 that needed them. That case was on the set the gate was chosen on (inferred: how often a fresh case
  needs them is unknown; one in 100 here).
- Both the gate and its narrowing were chosen on these 100 cases. A fair test needs fresh first parts, which cost far
  more than the search (about 95 core-hours for 50 cases in #95).
- The remaining failure is different: #109's 224 has a pick with none of the broken weights, which no search anchored
  on the pick can reach. #111 counts, over the 100 cases, how many picks hold 0, 1, 2 or 3 broken weights and how
  each ends.
