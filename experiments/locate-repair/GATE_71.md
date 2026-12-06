# Run #71's stage only where #65's repair misses one of its own labels (roadmap #118)

**Date:** December 6, 2026 · **Status:** done; the rule holds: on the 31 cases where #65's repair fits its own
labels, `repair65` as the pick ends under the line on 31 and exact on 21, the same as #113's pipeline, so the gate is
adopted · **Cost:** CPU, about 100.5 core-hours.

#117 found, after the run, that every width-32 case losing the line or a fault without #71's stage is one where #65's
triple, refitted to #65's own final labels (`rebuilt65`), misses at least one label. `gate_71.py` tests that split as
a gate on seeds 350 to 399, which nothing had been run on at width 32. It runs #113's first part on all 50 (#65's
stages, then #71's stage, which records `rebuilt65`), then the adopted search (#95's search, refit duel and line step,
with #106's restarts where #110's gate or #116's flag fires, reusing fits) on every case with #113's pick, and again
with `repair65` as the pick on every case where `rebuilt65` fits every label and #113 picked another candidate.

The rule, fixed in #118 before running: adopt the gate (#71's stage only where #65's refit misses a label) if, on the
cases that fit, `repair65` ends under the line and exact on at least as many as #113's pipeline; otherwise #71's stage
runs on every case.

```bash
python experiments/locate-repair/gate_71.py --output runs/w118 --part 0 --parts 4    # and parts 1 to 3
python experiments/locate-repair/gate_71.py --repair runs/w118 --workers 4
python experiments/locate-repair/gate_71.py --summary runs/w118
```

Evidence is in `evidence/gate-71/` (`gate-71.json`: which cases fit, both arms' tallies on them, the gated and
ungated tallies on all 50, the core-hours by stage, and each case's pick, search, perfect fits, gate, result and
seconds in both arms; `first-part/` and `labels/`: #113's first-part rows and final labels for the 50).

## Results (measured)

| On the 31 cases that fit | #113's pipeline | `repair65` as the pick |
|---|---|---|
| Pick under the line | 31 | 28 |
| Result under the line | 31 | 31 |
| Exact (all 3 faults found) | 21 | 21 |
| Median result | 0.0005% | 0.0006% |
| Searches rerun with restarts | 5 | 4 |
| Search core-hours | 7.9 | 4.7 |

| All 50 cases | #113's pipeline | Gated |
|---|---|---|
| Under the line | 50 | 50 |
| Exact | 37 | 37 |
| Worst result | 0.0027% | 0.0037% |
| Core-hours | 95.8 | 78.0 (inferred: see finding 6) |

1. **The rule holds.** On the 31 cases that fit, `repair65` ends under the line on all 31 and exact on 21, the same
   as #113's pipeline. No case loses or gains the line or exactness. By the rule as fixed, the gate is adopted.
2. **The split recurs on fresh seeds.** `rebuilt65` fits every label on 31 of 50 (28 of 50 on seeds 300 to 349). #113
   never picked `repair65` on a case that fits; on two that miss (360, 382) it did.
3. **The search closes the gap from a weaker pick.** `repair65` starts under the line on 28 of the 31, against 31 for
   #113's pick; 371 (0.0100%), 375 (0.0177%) and 383 (0.0117%) start at or over it and end at 0.0017%, 0.0026% and
   0.0004%. The two arms end at different results on 19 of the 31, all under the line.
4. **One case finds a fault fewer.** 393 ends with one fault found with `repair65` as the pick, against two with
   #113's pick (0.0005% against 0.0004%). Neither arm is exact on it.
5. **#71's stage works hardest where the split says it should.** It ran its third stage on 14 of the 19 cases that
   miss and on 5 of the 31 that fit.
6. **Gating skips 14.6 of #71's 40.1 core-hours.** The run recorded #65's stages at 41.7 core-hours, #71's stage at
   40.1 (14.6 on the cases that fit) and #113's search at 14.0 (7.9 on the cases that fit); the search with
   `repair65` on the 31 cost 4.7. #113's pipeline on all 50 comes to 95.8; the gated one, with #71's stage and #113's
   search on the 19 that miss and `repair65`'s search on the 31, to 78.0, about 19% less (inferred: the refit that
   decides the gate ran inside #71's stage here, so its own cost is inside the 40.1 and not counted separately).
7. **Cost.** About 100.5 core-hours: 81.8 for the first part on 50 cases and 18.7 for 81 searches. That is well over
   the 50 to 60 the roadmap estimated: #65's stages cost about 0.83 core-hours a case here, against the 0.7 assumed,
   and the item ran #71's stage on every case so that both arms could be compared.

## Interpretation

- At width 32, whether #65's repair fits its own labels is a safe gate for #71's stage: on 50 fresh cases it keeps
  #113's tallies and skips about a third of #71's stage. With #117's 50 after the fact, the gated pipeline matches
  #113's tallies on all 100 cases (inferred: #117's split was not a test, so only these 50 count toward the rule).
- The saving, about 19% of the pipeline, is larger than #117's 13% because more of #71's stage fell on the cases that
  fit here. #65's stages are now the largest cost (41.7 of 78.0 core-hours gated), so the next saving is there.
- The 78.0 assumes the refit costs little outside #71's stage. #119 runs the gated pipeline end to end on fresh seeds,
  with the refit as its own step, to check that and its tallies.
