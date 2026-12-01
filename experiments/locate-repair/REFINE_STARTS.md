# Does one of the refine's two starts always win in the committee build? (roadmap #98)

**Date:** December 1, 2026 · **Status:** done; the rule failed on every case run, so the run was stopped after 9 of 16
cases and the rerun was not made · **Cost:** 9.86 core-hours, over the roadmap's estimate of about 5 for 16 builds.

#97 found that no cut on the coarse order is worth making, so a cheaper committee build has to make each triple's
refine cheaper. `batched_refine.committee` refines every triple from two starts, the current values and the coarse
optimum, and keeps the better fit. `refine_starts.py` rebuilds #71's committee (200 members, 1,000 pairs, on #95's
last-stage labels plus its added region) on #95's three-stage cases, refines the two starts as two batches timed
apart, and records:

- for every triple, and for every committee member, which start's fit is strictly better;
- the committee from both starts (as #95), from the current values alone and from the coarse optimum alone: whether
  the members, their order and the first member are the same, and how many members they share;
- whether #95's pick68 and restarts winners are in each committee, and their fit there.

The rule, fixed in #98 before running: if one start gives the same committee and pick on all 16 cases, rerun the
first part and the rest of #95's order with only that start, and adopt it only if no case leaves the line and no exact
is lost against #95. After the first 5 cases neither start had given the same committee on any case, so the 4 cases
already running were finished and the other 7 (266, 267, 277, 279, 281, 284, 291) were not run.

```bash
python experiments/locate-repair/refine_starts.py --output runs/w98 --workers 4
python experiments/locate-repair/refine_starts.py --score runs/w98
```

Evidence is in `evidence/refine-starts/starts.json` (the totals, which cases ran and which were skipped, and each
case's counts, shared members, first members, winners' fits and seconds).

## Results (measured)

| Which start's fit is strictly better (9 cases) | coarse optimum | current values | equal |
|---|---|---|---|
| Every triple (1,031,426) | 573,050 (55.6%) | 452,314 (43.9%) | 6,062 |
| Committee members (1,800) | 994 (55.2%) | 804 (44.7%) | 2 |
| Per case, share of members the coarse start wins | 47% to 66% | | |

| The committee from one start against #95's (9 cases) | current values alone | coarse optimum alone |
|---|---|---|
| Same 200 members | 0 | 0 |
| Same order | 0 | 0 |
| Members shared with #95's, least and median | 118, 169 | 163, 187 |
| Same first member | 9 | 7 (not 252, 258) |
| #95's pick in the committee | 9 | 7 (not 252, 258) |

| Where a build's time goes (9 builds, 35,496 s) | share |
|---|---|
| Joint scores | 3.2% |
| Coarse 7-point fit | 24.6% |
| Refine from the current values | 39.2% |
| Refine from the coarse optimum | 32.9% |

1. **Neither start wins on most members.** Across 9 cases the coarse start's fit is strictly better on 55% of the
   committee's members and the current start's on 45%. No case comes close to one start winning everywhere: the
   coarse start's share runs from 47% (251) to 66% (257).
2. **The rule fails on every case run.** Neither one-start committee has #95's members on any case; the current start
   alone shares as few as 118 of 200 (257), the coarse start alone as few as 163 (262). So the run was stopped and
   the rerun not made.
3. **The pick is more robust than the committee.** #95's pick is the first member of every rebuilt committee from both
   starts, and the current start alone keeps it first on all 9 cases. The coarse start alone drops it from the
   committee on 252 and 258. On 250 the pick stays first from the current start alone, but its fit is worse: 99.18%
   of the labels against 99.91% from both starts.
4. **The rebuild matches #95.** Both winners are in the both-starts committee on all 9 cases, as in #95.
5. **Dropping the coarse start would save about a third of a build** (inferred: its refine is 32.9% of the 9 builds'
   time), more than #97's best cut, but only if the committee did not need it.
6. **Cost.** 9.86 core-hours for 9 builds of 99,234 to 126,692 triples each, about 1.1 per build against the estimate
   of about 0.3; the estimate assumed #96's 910-second build on 299, and these builds ran four at a time on four
   cores.

## Interpretation

- The two starts are not redundant: each finds the better fit for roughly half of the triples the committee keeps, so
  the committee needs both, and dropping either one changes between 1 and 82 of its 200 members.
- The pick is another matter: the current start alone kept #95's pick first on all 9 cases, though on 250 with a worse
  fit. A two-pass build may keep both: refine every triple from the current values, then refine from the coarse
  optimum only the triples the first pass ranks near the top, and keep the better fit (inferred: this keeps the
  committee only if the members the coarse start wins already rank high after the first pass; not measured). That is
  #99.
- The 7 cases not run include 266, 281 and 284, where #97 found picks ranked far down the coarse order; the rule had
  already failed, so they could not change the result, but nothing here is measured on them.
