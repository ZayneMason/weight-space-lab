# Find where the first part's hours go at width 32, and try a cheaper committee build (roadmap #96)

**Date:** December 1, 2026 · **Status:** done; the cheaper build is not adopted · **Cost:** about 32 core-hours (6.4
for the timing pass, 26.0 for the rerun), inside the roadmap's estimate of 20 to 40.

In #95 the first part (#65's label stages, then #71's stage) took 95.0 of 104.2 core-hours. This does two things:

- `first_part_time.py` reruns #71's stage on four of #95's cases (257, 258, 277 and 299) with a timer on each step,
  and on case 299 a timer inside the committee build, checking that every candidate comes out the same as in #95;
- `first_part_screen.py` then makes one change to the costliest step, fixed before running: the committee build
  coarse-fits every triple as before but refines only the 5,000 triples the coarse fit ranks best, not all of them.
  It reruns the whole first part with that change on #95's 16 cases that ran three of #65's stages (66.5 of #95's 95.0
  first-part core-hours), then the rest of #95's order unchanged (screened keep-one search or keep-two search, refit
  duel, line step), and compares each case with #95.

The rule, set in #96 before running: adopt the change only if no case leaves the line and no exact is lost, for the
pick and for the result.

```bash
python experiments/locate-repair/first_part_time.py --score runs/w96                  # timing pass
python experiments/locate-repair/first_part_screen.py --output runs/w96s --part 0 --parts 4
python experiments/locate-repair/first_part_screen.py --repair runs/w96s --workers 4
python experiments/locate-repair/first_part_screen.py --score runs/w96s
python experiments/locate-repair/first_part_screen.py --compare runs/w96s
```

Evidence is in `evidence/first-part-time/` (`time.json`, each step's share of #71's stage on the four cases;
`inner-299.json`, the committee build's own steps on 299) and `evidence/first-part-screen/` (`compare.json`, each case
against #95; `check.json`, the score; `first-part-screen.json`, each case's search, duel and result; `first-part/`,
`duel/` and `labels/` as in #95).

## Results (measured)

| Where #71's stage spends its time (4 cases, 22,080 s) | share |
|---|---|
| The tied-labels stage (`run_case`, which builds the committee) | 68.8% |
| The bigger-committee step (`bigger`, another committee build) | 29.9% |
| Final edits, disagreement and everything else | 1.3% |
| **All committee builds together** | **96.4%** |

| Inside one committee build (case 299, 910 s) | seconds |
|---|---|
| Ranking pairs | 3 |
| Joint scores | 152 |
| Coarse 7-point fit of every triple | 223 |
| Refining every triple from two starts | 529 |

| #95's 16 three-stage cases | under 0.01% | exact | median | over the line |
|---|---|---|---|---|
| #95's pick | 13 | 11 | 0.0017% | 257, 266, 281 |
| Pick with the cheaper build | 10 | 7 | 0.0019% | 252, 257, 260, 265, 266, 281 |
| #95's result | 15 | 13 | 0.0009% | 281 |
| **Result with the cheaper build** | **11** | **9** | 0.00135% | **252, 260, 265, 266**, 281 |

| Cases that change | #95's result | result with the cheaper build |
|---|---|---|
| 252 | 0.0021%, 3 | 0.0681%, 2 |
| 260 | 0.0008%, 3 | 0.5062%, 1 |
| 265 | 0.0003%, 3 | 0.0421%, 1 |
| 266 | 0.0006%, 3 | 0.0601%, 1 |
| 281 | 0.0224%, 2 | 0.0520%, 1 |
| 291 | 0.0007%, 3 | 0.0008%, 3 |

(Each cell is disagreement on the million probe inputs, then broken weights found of 3. 250 and 291's picks move
closer; neither result crosses a mark.)

1. **The committee build is almost all of #71's stage: 96.4%.** Both of #71's costly steps are committee builds; the
   duels, restarts and boundary step are under 1% together. The timing pass gave every candidate the same as #95 on
   all four cases. Inside the build, refining every triple from two starts is 58%, the coarse fit 24% and the joint
   scores 17%. #65's stages use the same build, so it is most of the first part.
2. **Refining only the best 5,000 cuts the first part 2.87 times** on these 16 cases: 23.2 core-hours against #95's
   66.5. Case 250 goes from 6.6 to 1.4 and 266's third stage from 5,144 to 1,723 seconds. The whole repair on them is
   26.0 core-hours against 68.8 (2.65 times).
3. **It fails the rule: 4 cases leave the line and 4 exact are lost** (252, 260, 265, 266, each exact in #95 and over
   the line here). 260 is the worst, from 0.0008% to 0.51%. The search and duel do not bring any of them back.
4. **Half the cases end on the same network.** 8 of 16 results are the same network as #95's (251, 258, 259, 262, 267,
   277, 279, 284), and every case ran the same three stages. On 260 the true triple was in #95's last committee and is
   not in this one; in the other cases the true triple is in neither or in both.
5. **Cost.** 6.4 core-hours for the timing pass (22,080 seconds on four cases, then 910 more inside 299's build)
   and 26.0 for the rerun: 23.2 for the first part, 2.11 for the keep-one searches, 0.44 for the keep-two searches
   and 0.29 for the duels and line steps (1,107 labels).

## Interpretation

- The first part's cost is one function, the committee build, and within it the refit of every triple. Any cheaper
  first part has to make that build cheaper, so #96 points at the right step even though this version fails.
- Refining 5,000 of 27,000 to 135,000 triples keeps the same result on half the cases and loses the line on a
  quarter. The committee is meant to hold fits that tie on the labels, and a cut on the coarse rank alone drops some
  of them (inferred: the coarse 7-point fit ranks some ties worse than 5,000th, so they are never refined and the pick
  lands on a worse fit). That has not been measured: the coarse rank of #95's committee members was not saved.
- The losses are on cases that were exact in #95, so a looser cut (more triples refined), or one that grows with the
  number of triples, may hold. The cut should be set from where #95's committee members rank under the coarse fit,
  not guessed again. That is #97.
- The timing is from runs that shared four cores with other runs, as #95's did; a restart on December 1 reran some
  interrupted stages from scratch, and only the finished runs' seconds are recorded, so the lost partial work is in no
  number here.
