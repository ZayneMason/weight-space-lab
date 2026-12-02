# Add grid restarts to #95's search (roadmap #106)

**Date:** December 2, 2026 · **Status:** done; the rule holds: all 50 cases end under the line, up from 49, and 32 are
exact, up from 31, with none lost, so the restarts are adopted · **Cost:** 25.8 core-hours, just over the roadmap's
estimate of about 15 to 25; the search alone takes 21.6, 4.4 times #95's 4.9.

#105 found that restarting the fitter from its grid's 20 best points fits case 281's true triple perfectly on #95's
final labels, where the stock fitter's single start leaves it 12 labels short. `restart_search.py` reruns #95's search,
refit duel and line step on its 50 cases (seeds 250 to 299, width 32), from #95's own first parts and final labels,
with one change: in the keep-one or keep-two search, every fit that misses 1 to 30 labels is refitted from the grid's
20 best points, as in #105, and the best of all the fits kept. The duel's and the line step's own fits are #95's.

The rule, fixed in #106 before running: adopt the restarts only if no case leaves the line and no exact is lost
against #95.

```bash
python experiments/locate-repair/restart_search.py --repair runs/w106 --workers 4
python experiments/locate-repair/restart_search.py --score runs/w106
python experiments/locate-repair/restart_search.py --compare runs/w106
```

Evidence is in `evidence/restart-search/` (`restart-search.json`, each case's search, perfect fits, duel and result;
`check.json`, the scored totals; `compare.json`, the comparison with #95; `calls/`, each case's count of fits,
restarts, improvements and new perfect fits; `labels/`, #95's final labels, copied unchanged).

## Results (measured)

| #95's 50 cases | #95 | With restarts |
|---|---|---|
| Under the line (0.01%) | 49 | 50 |
| Exact (3 of 3 faults found) | 31 | 32 |
| Median disagreement | 0.00085% | 0.0008% |
| Cases where a true triple fits every final label | 46 | 47 |
| Perfect fits across the 50 search lists | 3,114 | 3,213 |
| Labels asked: duel / line step | 3,261 / 256 | 4,258 / 224 |
| Core-hours: search / duel and line step | 4.90 / 4.27 | 21.62 / 4.17 |

| Case 281 | #95 | With restarts |
|---|---|---|
| Perfect fits in the keep-two list | 1 (54, 55, 56) | 3 (adds 13, 54, 56 and the true 41, 54, 56) |
| Duel winner, labels asked | the pick, 11 | the true triple, 177 |
| Result | 0.0224%, 2 faults found | 0.0003%, 3 of 3 |

1. **The rule holds.** 281 moves under the line and becomes exact; no case leaves the line or loses an exact. 45 of 50
   cases end with the same result as #95. Besides 281, two get closer (271 and 293) and two get further, both still
   well under the line: 275 (0.0010% to 0.0025%) and 298 (0.0007% to 0.0008%).
2. **281 behaves as #105 predicted.** The search now finds the true triple and #102's pick's triple as perfect fits
   alongside #95's pick, and the duel takes the true triple in three rounds of labels.
3. **The restarts touch many fits but change few outcomes.** Of 33,032 search fits, 15,295 missed 1 to 30 labels and
   were restarted; 8,747 got fewer labels wrong, and 99 became perfect. The perfect list grew on 15 cases, but only on
   281 did that add a true triple that had been missing.
4. **More perfect fits mean a longer duel.** The duel asked 997 more labels in all, on 13 cases; the largest increases
   are 298 (39 to 217), 297 (50 to 226) and 281 (11 to 177). The line step asked 32 fewer.
5. **Cost.** The search took 21.62 core-hours against #95's 4.90; the duel and line step about the same. 25.8
   core-hours in all, just over the estimate.

## Interpretation

- Grid restarts close the last gap on #95's 50 cases: every case now ends under the line. The fix was in the fitter,
  not in the search lists or the labels (inferred: as #103 to #105 found on 281 alone).
- The price is a search 4.4 times as costly and 27% more labels, almost all spent on cases that were already under the
  line. Only one case of 50 needed the restarts (inferred: on fresh seeds the share may differ).
- On 281 the stock search left the pick as its only perfect fit, so the duel had nothing to weigh it against. #107
  asks whether restarting only where the stock search finds at most one perfect fit keeps #106's result at close to
  #95's cost.
