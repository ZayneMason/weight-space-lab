# Rerun #95's repair with a two-pass committee at 10,000 triples (roadmap #102)

**Date:** December 2, 2026 · **Status:** done; the rule holds: all 16 cases are under the line and none loses its
exact, so the 10,000-triple cut is adopted · **Cost:** 40.35 core-hours, just over the roadmap's estimate of about 32
to 40.

#100's 2,000-triple two-pass committee halved #95's first part but lost case 257. #101 found that 10,000 triples is the
smallest cut that keeps 257 exact, on #95's own pick. `two_pass_10k.py` reruns #100's experiment with the cut at 10,000
and nothing else changed: every committee build, in each of #65's stages and in #71's stage, refines every triple from
the current values and refines the best 10,000 of them from the coarse optimum too. The rest is #95's order: the
stages, the arms, the screened keep-one or keep-two search, the refit duel and the line step. It compares each of the
16 three-stage cases with #95 and with #100.

The rule, from #100 and fixed in #102 before running: adopt the cut only if no case leaves the line and no exact is
lost against #95.

```bash
python experiments/locate-repair/two_pass_10k.py --output runs/w102 --part 0 --parts 4   # parts 0 to 3
python experiments/locate-repair/two_pass_10k.py --repair runs/w102 --workers 4
python experiments/locate-repair/two_pass_10k.py --score runs/w102
python experiments/locate-repair/two_pass_10k.py --compare runs/w102
```

Evidence is in `evidence/two-pass-10k/` (`compare.json`, each case against #95 and #100; `check.json`, the score;
`two-pass-10k.json`, each case's search, duel and result; `first-part/`, each case's first part with its seconds;
`duel/` and `labels/`, the duel's and the stages' labels).

## Results (measured)

| 16 three-stage cases | #95 | #100 (2,000) | #102 (10,000) |
|---|---|---|---|
| Result under the line (0.01%) | 15 | 14 | 16 |
| Result exact | 13 | 12 | 14 |
| Result over the line | 281 (0.0224%) | 257 (0.0439%), 281 (0.0263%) | none |
| Pick under the line | 13 | 12 | 14 |
| Pick exact | 11 | 9 | 10 |
| Cases that ran fewer stages | | 259, 281 (2 stages, not 3) | 259 (2 stages, not 3) |
| First part, core-hours | 66.48 | 30.82 | 37.98 |

| Case | #95 pick | #102 pick | #95 result | #100 result | #102 result |
|---|---|---|---|---|---|
| 250 | 0.0036%, 3 | 0.0050%, 3 | 0.0002%, 3 | 0.0002%, 3 | 0.0004%, 3 |
| 257 | 0.0406%, 1 | 0.0406%, 1 | 0.0004%, 3 | 0.0439%, 0 | 0.0004%, 3 |
| 259 | 0.0013%, 3 | 0.0055%, 1 | 0.0015%, 3 | 0.0015%, 3 | 0.0015%, 3 |
| 266 | 0.0113%, 3 | 0.0057%, 3 | 0.0006%, 3 | 0.0015%, 3 | 0.0012%, 3 |
| 281 | 0.0224%, 2 | 0.0280%, 2 | 0.0224%, 2 | 0.0263%, 2 | 0.0002%, 3 |
| 284 | 0.0096%, 2 | 0.0061%, 2 | 0.0007%, 3 | 0.0007%, 3 | 0.0006%, 3 |

Each cell is the disagreement on a million probe inputs and the faults found of 3. The other 10 cases are under the
line in all three runs, with the same faults found (3, except 258 and 267 with 2 in every run).

1. **The rule holds.** No case leaves the line and no exact is lost against #95. 257 keeps #95's pick and result, as
   #101 found on that case alone.
2. **281, the one case #95 left over the line, is now exact.** The result is 0.0002% with all three faults found,
   against 0.0224% with two in #95. #102's pick is still over the line (0.0280%, two faults found: two of the three
   broken weights and one other), but it gets one of the final labels wrong, so the order ran the keep-one search
   instead of the keep-two search. Keeping one of the pick's edits and refitting the other two over 2,000 triples,
   that search found two triples that fit every label: the pick's own weights and the three broken ones. The duel
   asked 245 labels and took the broken ones. In #95 and #100 the pick fit every final label, the keep-two search ran
   on 478 triples, and the one triple that fit every label was not the true one.
3. **One case runs fewer stages.** 259 stopped after two stages instead of three, as in #100, and its pick lost its
   exact (0.0055%, one fault found); the keep-one search brought the result back to #95's 0.0015% with all three
   faults found. 281 ran three stages, where #100 stopped it after two.
4. **The rest of the order still rescues worse picks.** #102's pick is further from the original network than #95's
   on 9 of 16 cases and closer on 5. Every result is under the line; results are closer than #95's on 6 cases and
   further on 5, and apart from 281 they differ from #95's by at most 0.0008 percentage points.
5. **The paths still diverge.** As in #100, only 251's pick is the same network as #95's, and only 251's and 265's
   results.
6. **The first part is 1.75 times cheaper against #95's recorded time**, 37.98 core-hours against 66.48, and 23% dearer
   than #100's 30.82. On the 6 cases #100 timed (251, 252, 258, 260, 262, 265), #71's stage took 16,215 seconds,
   against 13,577 in #100 and 27,999 in #95.
7. **Cost.** 40.35 core-hours: 37.98 for the first part, 1.47 for the keep-one search, 0.56 for the keep-two search and
   0.33 for the duel and line, run four cases at a time on four cores.

## Interpretation

- A 10,000-triple two-pass committee is safe to adopt on these 16 cases: it keeps every result #95 had under the line
  and every exact, and adds one. It saves less than #100's 2,000 (1.75 against 2.16 times) because the cut costs more
  across 16 cases than #101 measured on 257 alone (inferred: the runs shared a machine and are not a controlled timing).
- 281's gain comes from which search ran, not from a better pick (inferred: #102's pick is further from the truth than
  #95's, but it missed a label and so got the keep-one search, which can keep one true edit and replace the other two).
  That suggests #95's keep-two search, not its committee, is what left 281 over the line. #103 tests that directly.
  (Corrected in #103: the true triple is in #95's keep-two list too; on #95's labels the fitter gets 12 of 1,096
  wrong on it, so the difference is the fit on #102's labels, not the search.)
- Like #100, this changes every later step through the labels each stage asks for, so the gain on 281 may not repeat
  on new cases (inferred: one case out of 16).
- `committee` was checked in #100 against `batched_refine.committee` with nothing cut and the coarse tie-break only; the
  largest-edit tie-break path is still not verified.
