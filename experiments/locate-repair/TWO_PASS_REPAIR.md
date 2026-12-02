# Rerun #95's repair with a two-pass committee at 2,000 triples (roadmap #100)

**Date:** December 2, 2026 · **Status:** done; 257 leaves the line and loses its exact, so the rule fails and the
change is not adopted · **Cost:** 32.59 core-hours, under the roadmap's estimate of about 45 to 55.

#99 found that no two-pass committee build keeps #71's committee and saves much, but every cut it tried kept #95's
first member and both winners while changing up to 76 of the 200 members. This asks whether the repair notices.
`two_pass_repair.py` changes one thing in #95's order: every committee build, in each of #65's stages and in #71's
stage,

- refines every triple from the current values, as before;
- ranks the triples by that fit in the committee's own order (accuracy, cost, then the coarse rank);
- refines only the best 2,000 of them from the coarse optimum, and keeps the better of the two fits for those.

Everything else is #95's: the stages, the arms, the screened keep-one or keep-two search, the refit duel and the line
step. It reruns the whole order on #95's 16 three-stage cases and compares each case with #95, as #96 did.

The rule, fixed in #100 before running: adopt the change only if no case leaves the line and no exact is lost against
#95.

```bash
python experiments/locate-repair/two_pass_repair.py --output runs/w100 --part 0 --parts 4   # parts 0 to 3
python experiments/locate-repair/two_pass_repair.py --repair runs/w100 --workers 4
python experiments/locate-repair/two_pass_repair.py --score runs/w100
python experiments/locate-repair/two_pass_repair.py --compare runs/w100
```

Evidence is in `evidence/two-pass-repair/` (`compare.json`, each case against #95; `check.json`, the score;
`two-pass-repair.json`, each case's search, duel and result; `first-part/`, each case's first part with its seconds;
`duel/` and `labels/`, the duel's and the stages' labels).

## Results (measured)

| 16 three-stage cases | #95 | #100 |
|---|---|---|
| Result under the line (0.01%) | 15 | 14 |
| Result exact | 13 | 12 |
| Result over the line | 281 (0.0224%) | 257 (0.0439%), 281 (0.0263%) |
| Pick under the line | 13 | 12 |
| Pick exact | 11 | 9 |
| Cases that ran fewer stages | | 259, 281 (2 stages, not 3) |
| First part, core-hours | 66.48 | 30.82 |

| Case | #95 pick | #100 pick | #95 result | #100 result |
|---|---|---|---|---|
| 250 | 0.0036%, 3 | 0.0162%, 2 | 0.0002%, 3 | 0.0002%, 3 |
| 257 | 0.0406%, 1 | 0.0439%, 0 | 0.0004%, 3 | 0.0439%, 0 |
| 259 | 0.0013%, 3 | 0.0055%, 1 | 0.0015%, 3 | 0.0015%, 3 |
| 266 | 0.0113%, 3 | 0.0050%, 3 | 0.0006%, 3 | 0.0015%, 3 |
| 281 | 0.0224%, 2 | 0.0306%, 2 | 0.0224%, 2 | 0.0263%, 2 |
| 284 | 0.0096%, 2 | 0.0155%, 2 | 0.0007%, 3 | 0.0007%, 3 |

Each cell is the disagreement on a million probe inputs and the faults found of 3. The other 10 cases are under the
line in both runs, with the same faults found.

1. **The rule fails on 257.** #95's pick on 257 edited one of the three broken weights, so the screened keep-one
   search, which keeps one of the pick's edits and searches the rest, found an exact fit and the duel took it. #100's
   pick came from a different arm (the boundary arm, not #65's repair) and edits none of the broken weights. The
   keep-one search then found no perfect fit, there was no duel, and the result stayed at the pick: 0.0439%, no fault
   found.
2. **Every other case keeps its result's faults found.** 14 cases are under the line in both runs, and 12 are exact in
   both. On 281, the one case over the line in #95, #100's result is a different network with the same two faults, at
   0.0263% against 0.0224%. #100 gains nothing against #95.
3. **The rest of the order rescues three worse picks.** #100's pick is over the line on 250 and 284 and lost its exact
   on 259, and the search and duel bring all three back to #95's disagreement and faults found. On 257 there was
   nothing for the search to keep.
4. **The paths diverge early.** Only 251's pick is the same network as #95's, and only 251's and 265's results.
   259 and 281 stopped after two stages instead of three. Each stage's committee picks the labels the next stage asks
   for, so a changed committee changes every later step, though #99 found the top member survives the cut on fixed
   labels.
5. **The first part is 2.16 times cheaper against #95's recorded time**, 30.82 core-hours against 66.48. On the 6
   cases that ran three stages in both runs without #95's bigger committee (251, 252, 258, 260, 262, 265), #71's stage
   took 13,577 seconds, against 27,999 in #95 and 22,182 for the both-starts build #98 and #99 timed on this machine on
   #95's labels (inferred: about 1.6 times cheaper under the same conditions; the runs are not a controlled timing, and
   #100's stage ran on its own labels).
6. **Cost.** 32.59 core-hours: 30.82 for the first part, 1.10 for the keep-one search, 0.43 for the keep-two search
   and 0.24 for the duel and line, run four cases at a time on four cores.

## Interpretation

- A 2,000-triple two-pass committee is not safe to adopt: it lost one exact repair and one case to the line out of 16.
  Against #96's 5,000-triple cut on the coarse order, which was 2.87 times cheaper but lost the line on 4 of the 16,
  it loses less and saves less.
- The loss is not in the committee's top on fixed labels, which #99 found robust, but in how the changed members steer
  the earlier stages' labels and so the pick (inferred: 257's pick changed arm, and #97 found 257's picks rank far down
  the coarse order in #95's run too). A wrong pick costs the repair only when it shares no edit with the truth, because
  the keep-one search keeps one of the pick's edits.
- 257 is the case to test a larger cut on: if a two-pass build at 5,000 to 20,000 triples keeps 257 exact, the same cut
  can be rerun on the 16 cases. That is #101.
- `committee` was checked against `batched_refine.committee` with nothing cut and the coarse tie-break only; the same
  check on the largest-edit tie-break timed out and was not finished, so that path is not verified.
