# Run #71's stage on the cases the gate let through in #119 (roadmap #120)

**Date:** December 7, 2026 · **Status:** done; the rule holds: #113's pipeline ends under the line on 49 of 50, so it
stays the width-32 default and a narrower gate is tested only on fresh seeds · **Cost:** CPU, about 12.7 core-hours.

In #119 the gated width-32 pipeline ended under the line on 47 of 50 fresh cases (seeds 400 to 449). Two of the three
losses, 433 and 449, are among the 23 cases where #65's triple, refitted to its own final labels (`rebuilt65`), fits
every label, so #71's stage did not run and `repair65` was the pick. `gate_misses.py` runs #113's pipeline on those
23, resuming from #119's saved rows: #71's stage with #102's two-pass committee and #81's gated pick, then the adopted
search (#95's search, refit duel and line step, with #106's restarts where #110's gate or #116's flag fires, reusing
fits) with that pick wherever it is not `repair65`. The 27 cases that miss already ran #113's pipeline in #119 and keep
their results.

The rule, fixed in #120 before running: if #113's pipeline ends under the line on at least 48 of the 50, it stays the
width-32 default and a narrower gate is tested only on fresh seeds; otherwise #121 compares the two pipelines' tallies
over all 100 fresh cases before choosing between them.

```bash
python experiments/locate-repair/gate_misses.py --output runs/w119 --part 0 --parts 4    # and parts 1 to 3
python experiments/locate-repair/gate_misses.py --repair runs/w119 --workers 4
python experiments/locate-repair/gate_misses.py --summary runs/w119
```

Evidence is in `evidence/gate-misses/` (`gate-misses.json`: both arms' tallies on the 23 and on all 50, the picks,
which cases gained or lost the line or exactness, the after-the-fact narrower gate, the core-hours, and each case's
stages, pick, `repair65` search, #113 search and seconds; `first-part/`: #71's stage rows for the 23, without edits).
The search on seed 424 was cut off when its waiting process hit a time limit and was rerun alone; its recorded seconds
are the rerun's.

## Results (measured)

| On the 23 cases that fit | `repair65` (#119) | #113's pipeline |
|---|---|---|
| Pick under the line | 19 | 23 |
| Pick exact | 15 | 19 |
| Result under the line | 21 | 23 |
| Exact (all 3 faults found) | 17 | 20 |
| Median result | 0.0011% | 0.0009% |
| Worst result | 0.0726% (449) | 0.0084% (444) |
| Searches rerun with restarts | 4 | 5 |

| All 50 cases (seeds 400 to 449) | Gated (#119) | #113's pipeline | Narrower gate (after the fact) |
|---|---|---|---|
| Under the line | 47 | 49 | 49 |
| Exact | 39 | 42 | 41 |
| Core-hours | 75.9 | 86.2 | 78.2 |

| Case | #65's stages | `repair65` result | #113's pick | Pick (disagreement, faults) | #113's result |
|---|---|---|---|---|---|
| 433 | 3 | 0.0270%, 1 | boundary | 0.0008%, 3 | 0.0008%, 3 |
| 449 | 3 | 0.0726%, 0 | boundary | 0.0012%, 3 | 0.0009%, 3 |
| 419 | 1 | 0.0011%, 2 | #68's pick | 0.0004%, 3 | 0.0004%, 3 |

1. **The rule holds.** With #71's stage on the 23 cases that fit, #113's pipeline ends under the line on 49 of 50 and
   exact on 42, against the gated pipeline's 47 and 39. By the rule as fixed, it stays the width-32 default; the
   one case over the line is 415, which ran #71's stage in #119.
2. **#71's stage catches both gate losses.** On 433 and 449 it picks a boundary candidate that already finds all three
   faults (0.0008% and 0.0012%), where `repair65` started at 0.0259% with one fault and 0.0875% with none. Both end
   under the line and exact.
3. **Nothing is lost.** No case loses the line or a fault. 419 gains exactness as well (two faults with `repair65`,
   three with #68's pick), so all 23 end under the line and 20 exact, against 21 and 17.
4. **The stage rarely keeps `repair65` where it fits.** It picks a boundary candidate on 16 of the 23, #68's pick on 6,
   and `repair65` only on 417. All 23 picks are under 0.01%, against 19 of the `repair65` picks under the line.
5. **After the fact, a narrower gate would have caught both losses.** Running #71's stage also where #65's stages ran
   three stages would cover 402, 433 and 449 and end 49 of 50 under the line, but 41 exact, one fewer than #113's
   pipeline because 419 ran one stage (inferred: this gate was chosen after seeing #119's losses, so it is not
   tested here).
6. **The gate saved 10.2 core-hours and cost two cases.** #113's pipeline comes to 86.2 core-hours on the 50, about
   1.72 a case, against the gated pipeline's 75.9. #71's stage cost 8.3 core-hours on the 23 cases that fit (0.36 a
   case, against 0.47 in #118 and 1.10 on #119's 27 that miss), 2.2 of them on the three with three stages.
7. **Cost.** About 12.7 core-hours: 8.3 for #71's stage on 23 cases and 4.5 for 27 searches (22 stock, 5 restarts),
   under the 15 to 20 the roadmap estimated.

## Interpretation

- At width 32 the gate is not safe enough to keep: on the 100 fresh cases of #118 and #119, #113's pipeline ends under
  the line on 99 and the gated pipeline on 97 (inferred: the 400 to 449 tally joins #119's 27 cases and these 23,
  run separately with the same stages and settings).
- The gate's losses are cases where `repair65` starts over the line and the search cannot close the gap, and #71's
  stage finds a much better pick there. That is the job #71's stage was added for, so its cost is buying the line.
- The saving is about 12% of the pipeline. A narrower gate could keep most of it (inferred: about 8 of the 10.2
  core-hours here, from finding 5), but only a run on fresh seeds can say whether it is safe, and it would have lost
  419's exactness here. #121 tests it on seeds 450 to 499 against #113's pipeline on the same cases.
