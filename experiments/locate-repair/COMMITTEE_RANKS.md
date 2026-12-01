# Set the committee build's cut from where #95's picks rank (roadmap #97)

**Date:** December 1, 2026 · **Status:** done; no cut is worth rerunning, so the rerun was not made · **Cost:** 13.6
core-hours, over the roadmap's estimate of about 6 for the ranks; nothing spent on a rerun.

#96 found that refining only the 5,000 triples the coarse 7-point fit ranks best makes the first part 2.87 times
cheaper but loses the line on 4 of #95's 16 three-stage cases. The plan, fixed in #96, was to measure where #95's
picks rank in the coarse order, set the cut to the smallest count or share that keeps every pick, and rerun.
`committee_ranks.py` reruns only the coarse half of every committee build #95 made on those 16 cases, with #95's own
inputs, and records where each triple #95 went on to pick ranks:

- #65's stages 0 to 2, on the case's practice labels (stages 0 and 1 share one coarse order): every round's winner and
  every extra round's winner;
- #71's committee, on #95's last-stage labels plus its added region, with 1,000 pairs: the pick68 and restarts winners;
- the bigger committee on the 4 cases where #95 gated it, with 2,000 pairs on the same labels (an approximation: #95
  built it after #68's rounds had added labels, which were not saved).

It also records the true triple's rank. Nothing is refined, so the cost is the joint scores and the coarse fit. Only
winners were saved by #95, not every committee member, so the cut is set from the picks alone.

```bash
python experiments/locate-repair/committee_ranks.py --output runs/w97 --workers 4
python experiments/locate-repair/committee_ranks.py --score runs/w97
```

Evidence is in `evidence/committee-ranks/ranks.json` (every call's triple count and every pick's and the true
triple's rank, case by case, with the largest ranks and shares).

## Results (measured)

| #95's picks in the coarse order (52 builds, 564 recorded picks) | value |
|---|---|
| Picks found in the build's triple list | 564 of 564 |
| Median rank, as a share of the list | 1.4% |
| 90th and 95th percentile share | 27.0%, 49.8% |
| Ranked inside 5,000 | 82% |
| Largest rank (257, the bigger committee, of 182,479 triples) | 109,837 |
| Largest share (252, stage 1, rank 25,391 of 29,934) | 84.8% |

| Largest pick share in each build | stages 0 and 1 | stage 2 | #71's committee | bigger committee |
|---|---|---|---|---|
| 250 | 76.0% | 35.6% | 1.0% | 1.5% |
| 252 | 84.8% | 4.9% | 49.8% | |
| 257 | 53.6% | 0.7% | 72.9% | 60.2% |
| 266 | 44.1% | 1.0% | 0.4% | 16.9% |
| 284 | 83.6% | 0.3% | 0.0% | 0.0% |
| the other 11 cases, at most | 16.2% | 5.4% | 11.0% | |

| #96's result against where each case's picks rank | cases | #96 against #95 |
|---|---|---|
| Every pick inside 5,000 | 8 | 7 the same network, 291 the same marks |
| Some pick at 5,000 or beyond | 8 | 4 lost the line (252, 260, 265, 266); 284 the same network; 250, 257 and 281 the same marks |

1. **Picks are found everywhere in the coarse order.** Half rank in the best 1.4%, but one in ten is past 27% and the
   worst is at 84.8% of the list. Every pick is in the list, so the coarse fit misses none; it ranks some far down.
2. **The smallest cut that keeps every pick refines 85% of the triples.** As a count it would be 109,837, more than
   most builds' whole list. The worst shares come from #65's first two stages (four cases over 44%) and from #71's
   committee on 252 and 257, so no single stage could take a tight cut either.
3. **Every case #96 lost had a pick beyond 5,000, and no case with every pick inside lost.** 252's #71 pick ranks
   56,050, 260's 6,144, 265's 13,085 and 266's bigger-committee pick 38,030. Half the cases with a pick outside the
   cut still ended the same, so a pick outside is necessary for a loss here but not enough.
4. **The rerun was not made.** A cut at 85% refines 85% of every build. On case 299, #96 timed the refine at 58% of a
   build, so the cut would save at most about 9% of a build (inferred: 15% of the refine's 58%, if the refine's time
   scales with the triples refined), against 25 to 40 core-hours to rerun the 16 cases. The rule cannot be met by a
   cut that saves enough to matter.
5. **The true triple ranks low too.** It is in the list on 30 of 52 builds, at a median share of 4.8%, and on 260 at
   6,145 of 99,234, next to #95's pick at 6,144, which is why #96's cut lost it there.
6. **Cost.** 13.64 core-hours: each #65 stage-2 or #71 build took 920 to 1,255 seconds and each bigger build 1,800 to
   2,110, more than the estimate of about 6 because the later builds hold 100,000 to 230,000 triples each.

## Interpretation

- The coarse 7-point fit is a good first guess for most triples but not a screen for the committee: the fits the
  committee needs are spread across almost the whole coarse order on some cases, so any cut on that order alone either
  keeps nearly everything or loses picks. A cheaper committee build has to save on the refine of each triple, not on
  how many are refined.
- The refine starts every triple from two points, the current values and the coarse optimum, and keeps the better.
  If one start wins on every committee member, the other can be dropped, which would halve the refine (inferred: about
  29% of a build, from 299's timing). That is #98.
- The bigger committee's ranks are an approximation (its labels after #68's rounds were not saved); its worst share,
  257 at 60.2%, is below the worst from #65's first stages, so it does not change the cut.
- Every pick was ranked, but #95 did not save its committees' other members, so how far down the rest of each
  committee sits is not measured.
