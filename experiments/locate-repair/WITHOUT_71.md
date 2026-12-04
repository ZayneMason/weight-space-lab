# Rerun the search with #65's repair as the pick, without #71's stage (roadmap #117)

**Date:** December 4, 2026 · **Status:** done; the rule fails: 43 of 50 end under the line with #65's repair as the
pick, against 49 in #113, so #71's stage stays · **Cost:** CPU, about 23.8 core-hours.

In #113 the first part cost 66.9 of 76 core-hours, and 32.9 of those are recorded as #71's stage, which builds the
candidates (#68's pick, restarts, boundary, bigger) and the duel among them. #65's stages alone end with a saved repair
(`repair65`) and the final labels the search uses. `without_71.py` reruns #113's search, duel and line step, with
#110's gate and #116's keep-one restarts where the search finds no perfect fit, with `repair65` as the pick on the 49
of #113's 50 cases where #113's pick was another candidate. On 338 `repair65` already was the pick, so #113's result
stands.

The rule, fixed in #117 before running: if at least 48 of the 50 end under the line with `repair65` as the pick, a
later item tests a first part without #71's stage on fresh seeds; otherwise #71's stage stays.

```bash
python experiments/locate-repair/without_71.py --repair runs/w117 --workers 4
python experiments/locate-repair/without_71.py --summary runs/w117
```

Evidence is in `evidence/without-71/` (`without-71.json`: each case's pick, search, perfect fits, gate, result against
#113's, and seconds; the tallies; and an after-the-fact split by whether #65's repair fits its own labels).

## Results (measured)

| | #113 (with #71's stage) | Without #71's stage |
|---|---|---|
| Pick under the line | 46 | 31 |
| Result under the line | 49 | 43 |
| Exact (all 3 faults found) | 38 | 32 |
| Searches rerun with restarts | 4 | 13 |
| Core-hours after the first part | 9.2 (50 cases) | 23.8 (49 cases) |

| Case | #113 result | Without #71's stage | Search | Perfect fits (stock) |
|---|---|---|---|---|
| 326 | 0.0015%, 3 | 0.3473%, 0 | keep-one | 0 |
| 327 | 0.0003%, 3 | 0.0546%, 2 | keep-one | 2 |
| 328 | 0.0009%, 3 | 0.1229%, 0 | keep-one | 0 |
| 330 | 0.0015%, 3 | 2.1165%, 2 | keep-one | 0 |
| 335 | 0.0004%, 3 | 0.1744%, 1 | keep-one | 0 |
| 342 | 0.0005%, 2 | 0.0192%, 0 | keep-one | 0 |
| 339 | 0.0011%, 3 | 0.0090%, 2 | keep-one | 0 |

1. **The rule fails.** 43 of 50 end under the line, short of the 48 the rule needs; #113 had 49. Six cases cross the
   line (326, 327, 328, 330, 335, 342), and 339 stays under it but loses a fault. None gains the line or exactness.
   By the rule as fixed, #71's stage stays.
2. **The search cannot repair a far pick.** On five of the six that cross the line, the keep-one search finds no
   perfect fit even after restarts, so the duel keeps `repair65` and the result is the pick itself. On 327 the two
   perfect fits leave it at 0.0546%. Where the pick is close, the search usually closes the gap: picks under the line
   go from 31 to results under the line on 43.
3. **304 stays over the line and moves further.** Its result goes from 0.1011% with 1 fault to 0.1307% with 1.
4. **Some cases still under the line find fewer faults.** 311, 314, 323 and 331 end with one fault where #113 found
   two, and 339 with two where #113 found three.
5. **The search costs more.** Without #71's stage, 13 of 49 searches are rerun with restarts (4 in #113), and the
   search, duel and line step cost 23.8 core-hours for 49 cases, against 9.2 for all 50 in #113. 328 and 339 cost 3.5
   core-hours each. Skipping #71's stage saves 32.9 core-hours, so the net saving is about 18.3 of #113's 76 (inferred:
   from #113's whole 9.2, since #113 did not record the search's seconds by case).
6. **After the fact, #65's repair fitting its own labels separates the losses.** This split was found after the run
   and is not a test. #65's triple refitted to #65's own final labels (`rebuilt65`, built inside #71's stage but
   needing only #65's output) fits every label on 28 of 50 cases and misses at least one on 22. All seven cases that
   lose the line or a fault to exact are among the 22. Using `repair65` on the 28 and #113's pipeline on the 22 gives
   49 under the line and 38 exact, the same as #113, and skips 9.8 of #71's 32.9 core-hours. On the 28, the search
   with `repair65` costs 5.4 core-hours here. Two of the 28 (311 and 323) still find one fault fewer than in #113.
7. **Cost.** About 23.8 core-hours for the 49 searches.

## Interpretation

- At width 32 the search does not replace #71's stage. The stage's candidates matter most where #65's repair is far
  off: all six that cross the line had #71's stage run its third stage in #113 (inferred: those are the cases where
  #71's own gate already saw #65's repair as weak).
- The after-the-fact split points to a cheaper pipeline: run #71's stage only where #65's repair misses one of its
  own labels. On these 50 that keeps #113's tallies and skips about 30% of #71's stage (9.8 of 32.9 core-hours), about
  13% of #113's 76 (inferred: the search on the 28 costs 5.4 here, against about 5.2 at #113's average of 0.18 a case,
  so the search's extra cost is small).
- The split was chosen after seeing these results, so it needs fresh seeds. #118 fixes the gate and its rule before
  running on seeds 350 to 399.
