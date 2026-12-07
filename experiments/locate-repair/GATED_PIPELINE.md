# Run the gated width-32 pipeline end to end on fresh seeds, with the refit as its own step (roadmap #119)

**Date:** December 7, 2026 · **Status:** done; the rule fails: 47 of 50 end under the line, one short of the 48 it
needs, so #71's stage returns to every case · **Cost:** CPU, about 75.9 core-hours.

#118 adopted a gate for #71's stage on seeds 350 to 399: run it only where #65's triple, refitted to #65's own final
labels (`rebuilt65`), misses a label. There the refit ran inside #71's stage, which ran on every case.
`gated_pipeline.py` runs the gated pipeline as it would be used, on seeds 400 to 449, which nothing had been run on at
width 32: #65's stages with #102's two-pass committee; the refit alone, timed; where the refit misses a label, #71's
stage and #81's gated pick (#113's first part); where it fits every label, #65's saved repair (`repair65`) as the pick
with no #71's stage; then the adopted search on every case (#95's search, refit duel and line step, with #106's
restarts where #110's gate or #116's flag fires, reusing the stock search's fits).

The rule, fixed in #119 before running: keep the gated pipeline as the width-32 default if at least 48 of the 50 end
under the line; otherwise return to #71's stage on every case and look for the cases the gate let through.

```bash
python experiments/locate-repair/gated_pipeline.py --output runs/w119 --part 0 --parts 4    # and parts 1 to 3
python experiments/locate-repair/gated_pipeline.py --repair runs/w119 --workers 4
python experiments/locate-repair/gated_pipeline.py --summary runs/w119
```

Evidence is in `evidence/gated-pipeline/` (`gated-pipeline.json`: which cases fit, the tallies on all 50 and split by
the gate, the cases over the line, the core-hours by step, and each case's stages, refit, pick, search, result and
seconds; `first-part/` and `labels/`: the first-part rows and final labels for the 50). Seeds 438, 442 and 446 ran
their first part as separate processes alongside the four parts, and the search ran in two processes (48
cases, then 442 and 446), keeping about four processes busy throughout; the recorded seconds are each case's own.

## Results (measured)

| Seeds 400 to 449 | Refit fits (23) | Refit misses (27) | All 50 |
|---|---|---|---|
| Pick | `repair65` | #71's stage and #81's pick | |
| Pick under the line | 19 | 25 | 44 |
| Result under the line | 21 | 26 | 47 |
| Exact (all 3 faults found) | 17 | 22 | 39 |
| #65's stages ran three stages | 3 | 17 | 20 |
| Searches rerun with restarts | 4 | 4 | 8 |
| Core-hours | 12.8 | 63.1 | 75.9 |

| Case | Refit | #65's stages | Pick | Pick (disagreement, faults) | Result | Search | Perfect fits (stock) |
|---|---|---|---|---|---|---|---|
| 415 | misses | 3 | #68's pick | 0.1059%, 2 | 0.1059%, 2 | keep-one, restarted | 0 |
| 433 | fits | 3 | `repair65` | 0.0259%, 1 | 0.0270%, 1 | keep-two | 2 |
| 449 | fits | 3 | `repair65` | 0.0875%, 0 | 0.0726%, 0 | keep-two | 7 |

| Core-hours | #118's gated pipeline (inferred) | #119 (measured) |
|---|---|---|
| #65's stages | 41.7 | 36.5 |
| Refit | inside #71's stage | 0.006 |
| #71's stage | 25.5 (19 cases) | 29.8 (27 cases) |
| Search | 10.8 | 9.7 |
| Total | 78.0 | 75.9 |

1. **The rule fails.** 47 of 50 end under the line, one short of the 48 the rule needs; 39 are exact. #113 had 49 of
   50 and #118's gated tally 50 of 50. By the rule as fixed, #71's stage returns to every case, and #120 looks for
   the cases the gate let through.
2. **Two of the three losses are cases the gate let through.** On 433 and 449 the refit fits every label, so
   `repair65` is the pick, and it starts over the line (0.0259% with one fault, 0.0875% with none). The keep-two
   search makes 2 and 7 perfect fits but none brings the result under the line, and neither search restarts, since
   #110's gate needs at most one perfect fit. Whether #71's stage would have caught them is not measured here.
3. **The third loss is one where #71's stage ran.** On 415 the refit misses about 1.2% of the labels, #71's stage
   picks #68's pick at 0.1059% with two faults, and the keep-one search finds no perfect fit even after restarts, so
   the result is the pick itself, as on #117's far picks.
4. **The split recurs, on fewer cases.** The refit fits every label on 23 of 50 (31 of 50 in #118, 28 of 50 in #117).
   Where it misses, it fits between 96.9% and 99.9% of the labels, and #71's stage never picks `repair65` (16
   boundary, 11 #68's pick). The search brings three of the six picks over the line under it (414, 440 and 444), and
   39 cases end exact against 35 picks.
5. **After the fact, both gate losses ran #65's stages to a third stage.** Only 3 of the 23 that fit did (402, 433,
   449); 402 ends under the line and exact. In #118 the five fit cases with three stages all ended under the line
   with `repair65`, but on 375 it started over the line. Across both runs, `repair65` starts over the line on 3 of the
   8 fit cases with three stages and on 4 of the 46 with fewer (inferred: this split was found after the run and is
   not a test).
6. **The refit costs almost nothing.** 21.8 seconds across 50 cases, at most 1.1 on one, 0.006 core-hours. #118's
   78.0 assumed that; the measured pipeline comes to 75.9, about 1.52 core-hours a case. #65's stages cost 0.73 a case
   (0.83 in #118), #71's stage 1.10 a case on the 27 that miss (1.34 on #118's 19), and the search 0.19.
7. **Cost.** About 75.9 core-hours: 66.2 for the first part on 50 cases (36.5 for #65's stages, 29.8 for #71's stage
   on 27, which includes a second refit of about a second each) and 9.7 for 58 searches (50 stock, 8 restarts). That is
   at the low end of the 75 to 85 the roadmap estimated.

## Interpretation

- The gate's saving holds up end to end: the refit is free, and the pipeline costs about 76 core-hours for 50 cases
  against #113's 95.8 on #118's seeds (inferred: different seeds, and more cases missed the gate here, 27 against 19).
- Its tally does not hold. Across #118's and #119's 100 fresh cases the gated pipeline ends under the line on 97,
  against 49 of 50 for #113's pipeline on seeds 300 to 349 and 50 of 50 on 350 to 399 (inferred: #113's pipeline has
  not been run on 400 to 449, so whether it saves 433 and 449 is open).
- #120 runs #71's stage, #81's pick and the search on the 23 cases that fit, to see whether #71's stage catches the
  two losses. If it does, a narrower gate (inferred: #71's stage also where #65's stages ran three stages, from
  finding 5) needs fresh seeds before it is tried again.
