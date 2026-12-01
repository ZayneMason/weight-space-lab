# Refine from the coarse optimum only where the current-values refine ranks a triple high (roadmap #99)

**Date:** December 1, 2026 · **Status:** done; the rule failed on the first case run, so the run was stopped after 5 of
16 cases and the rerun was not made · **Cost:** 6.78 core-hours, inside the roadmap's estimate of about 18 for 16
cases.

#98 found the committee needs both of the refine's starts: the coarse optimum gives the better fit on about half of
its members, and its refine is a third of a build. A two-pass build refines every triple from the current values,
ranks the triples by that fit (the committee's own order), refines from the coarse optimum only the best `K`, and keeps
the better fit for those. If every member of the both-starts committee ranks inside `K` after the first pass, the
two-pass committee is the same, member for member and in order. `two_pass.py` rebuilds #71's committee (200 members,
1,000 pairs, on #95's last-stage labels plus its added region) on #95's three-stage cases with both starts, as #98,
and records:

- where each member of the both-starts committee ranks after the first pass, and so the smallest `K` that keeps the
  committee (the worst member's rank plus one);
- for fixed cuts (1,000 to 20,000 triples, and 2% to 20% of the list), the two-pass committee against #95's: same
  members, order and first member, how many members are shared, and whether #95's pick68 and restarts winners stay;
- the time of a second pass over just the smallest `K`, refined as its own batch, and whether its fits match the full
  coarse-start refine's.

The rule, fixed in #99 before running: set `K` to the smallest that keeps every member on every case, and rerun only if
it saves at least a fifth of a build. Since the coarse start's refine is about a third of a build, any case needing
more than about 39% of its triples fails the rule. The first case finished (252) needed 87.8%, so the 4 cases already
running were finished and the other 11 (259, 260, 262, 265, 266, 267, 277, 279, 281, 284, 291) were not run.

```bash
python experiments/locate-repair/two_pass.py --output runs/w99 --workers 4
python experiments/locate-repair/two_pass.py --score runs/w99
```

Evidence is in `evidence/two-pass/ranks.json` (each case's member ranks, smallest `K`, cuts and seconds, with the
totals and which cases were skipped).

## Results (measured)

| Case | triples | smallest `K` that keeps the committee | share | second pass against the full coarse refine |
|---|---|---|---|---|
| 250 | 126,692 | 114,674 | 90.5% | 0.83 of its time |
| 251 | 116,889 | 116,147 | 99.4% | 0.97 |
| 252 | 112,474 | 98,791 | 87.8% | 0.86 |
| 257 | 116,354 | 115,552 | 99.3% | 0.95 |
| 258 | 105,300 | 22,058 | 21.0% | 0.22 |

| Where the both-starts committee's 1,000 members rank after the first pass (5 cases) | members |
|---|---|
| Inside the best 200 | 812 |
| Inside 1,000 | 832 |
| Inside 5,000 | 848 |
| Inside 20,000 | 885 |
| In the worse half of the list | 66 |

| The two-pass committee against #95's, at a fixed cut (5 cases) | 1,000 | 2,000 | 5,000 | 20,000 | 20% |
|---|---|---|---|---|---|
| Same 200 members | 0 | 0 | 0 | 0 | 0 |
| Members shared, least (257) | 124 | 125 | 126 | 138 | 145 |
| Same first member | 5 | 5 | 5 | 5 | 5 |
| Both #95 winners kept | 5 | 5 | 5 | 5 | 5 |

1. **Most members rank at the top after the first pass, but not all.** 812 of 1,000 members already rank in the first
   pass's best 200, and the median member ranks 99.5. But 115 rank past 20,000 and 66 in the worse half of the list:
   their fit from the current values is among the worst, and only the coarse start finds the fit that puts them in
   the committee.
2. **So the smallest `K` that keeps the committee is most of the list.** On four of five cases it is 87.8% to 99.4%;
   on 251 and 257 a member ranks within a few hundred of the last triple. Only 258 needs as little as 21%.
3. **The rule fails on the first case.** At each case's smallest `K` the two-pass build saves 6.3% of the 5 builds'
   time (17,959 seconds against 19,176), against the fifth the rule asks for. The coarse start's refine is 33.6% of a
   build, and the second pass over most of the list costs nearly as much.
4. **The pick and the winners survive every cut.** At every cut tried, down to the best 1,000 triples (under 1% of the
   list), the two-pass committee keeps #95's first member and both of #95's winners on all 5 cases, while changing up
   to 76 of its members (257).
5. **The second pass is the same refine.** Refined as its own smaller batch, its fits match the full coarse-start
   refine's on every triple on all 5 cases.
6. **Cost.** 6.78 core-hours for 5 builds of 105,300 to 126,692 triples, each refined from both starts plus the second
   pass, run four at a time on four cores.

## Interpretation

- The members the coarse start rescues are not near-misses of the first pass: a few dozen per case are triples whose
  refine from the current values ends far down the list (inferred: it stalls from that start, since the coarse start
  reaches a committee-worthy fit on the same triple). No ranking by the first pass alone can find them, so any
  two-pass build cheap enough to matter changes the committee.
- The committee's top is robust: at every cut the first member and #95's winners stay. Whether the members a cheap
  cut changes matter to the repair is a question for the repair itself, not the committee (inferred: #68's
  disagreement labels and the restarts arm use members beyond the first, so the outcome could differ). That is #100:
  rerun #95's order with a two-pass committee at a 2,000-triple cut and judge it by the line and the exacts.
- The 11 cases not run include 266, 281 and 284, where #97 found picks ranked far down the coarse order; the rule had
  already failed, so they could not change the result, but nothing here is measured on them.
