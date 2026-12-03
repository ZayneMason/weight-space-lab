# Test the gated restarts on #92's and #93's 50 width-32 cases (roadmap #109)

**Date:** December 3, 2026 · **Status:** done; the rule holds: no case leaves the line and no exact is lost, so the
gated restarts are adopted for later runs, but they change no result here and cost 2.45 times the stock search ·
**Cost:** 13.5 core-hours, within the roadmap's estimate of about 10 to 15.

#107 chose a gate after seeing #95's 50 width-32 cases (seeds 250 to 299): restart the fitter from its grid's 20 best
points only where the stock search leaves at most one perfect fit. #108 made it cheap by having the restarted search
reuse the stock search's fits. Seeds 200 to 249 at H = 32 have first parts and final labels from #92 and #93, which
ran #95's order without #94's screened keep-one search. `gated_fresh.py` runs #95's search, duel and line step (screen
included) on each of them, caching every search fit, and, where that search leaves at most one perfect fit, #108's
restarted search with reuse, then the duel and line step again.

The rule, fixed in #109 before running: adopt the gated restarts for later runs if no case that #95's pipeline puts
under the line leaves it and no exact is lost.

```bash
python experiments/locate-repair/gated_fresh.py --repair runs/w109 --workers 4
python experiments/locate-repair/gated_fresh.py --summary runs/w109
```

Evidence is in `evidence/gated-fresh/` (`gated-fresh.json`, each case's search, perfect fits and results under #92 and
#93, #95's pipeline and the gate; `counts/`, each case's cache and restart counts).

## Results (measured)

| Seeds 200 to 249 | #92 and #93 | #95's pipeline | With gated restarts |
|---|---|---|---|
| Under the line (0.01%) | 49 | 49 | 49 |
| Exact (3 of 3 faults found) | 34 | 35 | 35 |
| Over the line | 224 (0.0211%) | 224 | 224 |
| Cases with a true triple among the perfect fits | | 40 | 42 |
| Labels asked in the duel | | 2,579 | 2,745 |
| Search core-hours | | 4.60 | 11.30 |

| Gated cases | keep-two search | keep-one search |
|---|---|---|
| Cases | 6 (200, 203, 222, 236, 237, 247) | 4 (219, 220, 226, 228) |
| Restarted search core-hours | 2.13 | 4.56 |
| Results changed | 1 (237, further, still exact) | 0 |

1. **The rule holds.** No case leaves the line and no exact is lost. The gate changes one result: 237 goes from
   0.0028% to 0.0040%, still exact: a restart makes the true triple a perfect fit, and the duel takes that refit over
   the pick, which already held the same three weights and had been refined by the line step.
2. **The gate fires twice as often as on #95's cases and finds nothing to fix.** It restarts 10 of 50 cases, against
   5 of 50 on seeds 250 to 299. All 10 were already exact on #95's pipeline. Restarts add a true triple to the perfect
   fits on 220 and 237, but both picks had already found all 3 faults.
3. **The one case over the line is out of the gate's reach.** 224's search leaves 42 perfect fits, so the gate does
   not fire; its pick holds none of the 3 broken weights, and the keep-two search keeps two of the pick's weights, so
   no triple it fits can find a fault.
4. **Keep-one cases are most of the cost.** The 4 gated keep-one cases take 4.56 of the 6.69 restarted-search
   core-hours; on 219, 1,991 of 2,000 fits miss 1 to 30 labels and are restarted, with no new perfect fit.
5. **#95's screen on #92's and #93's cases.** Without the gate, #95's pipeline gains one exact against #92 and #93
   (242) and moves 228 from 0.0001% to 0.0007%, still exact.
6. **Cost.** 13.5 core-hours: 6.7 for #95's pipeline on all 50 cases and 6.7 for the gated cases' restarted pipeline.

## Interpretation

- Across #95's cases and these, the gate fired on 15 of 100 and changed one result for the better (281). It is safe,
  and it costs 1.4 times the stock search on #95's cases (6.94 against 4.90) and 2.45 times here (11.30 against
  4.60).
- Every gated keep-one case on both sets (252, 219, 220, 226, 228) ended as it would have without the restarts, at
  about two-thirds of the gate's cost here. #110 restricts the gate to keep-two searches, from both sets' evidence.
- A pick with none of the broken weights, as on 224, is the failure the restarts cannot reach (inferred: the keep-two
  search needs two true weights in the pick).
