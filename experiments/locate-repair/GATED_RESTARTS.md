# Restart only where the stock search finds at most one perfect fit (roadmap #107)

**Date:** December 3, 2026 · **Status:** done; the rule fails narrowly: the gate keeps #106's 50 cases under the line
and 32 exact, but its search takes 7.54 core-hours, over a third of #106's 21.62 (7.21), so the gate is not adopted as
it stands · **Cost:** 2.5 core-hours, within the roadmap's estimate of about 1 to 5.

#106 restarted the fitter from its grid's 20 best points on every search fit that misses 1 to 30 labels, on all of
#95's 50 width-32 cases: every case ended under the line and 32 were exact, but the search cost 4.4 times #95's, and
only case 281 needed the restarts. On 281 #95's stock search left the pick as its only perfect fit, so the duel had
nothing to weigh it against. `gated_restarts.py` gates the restarts: the stock search runs on every case, and only on a
case where it leaves at most one perfect fit is the search rerun with #106's restarts. The gated pipeline's results,
duel labels and cost are read from #95's and #106's evidence, and the gated cases are rerun with #106's restarts to
check they match #106's.

The rule, fixed in #107 before computing: adopt the gate if it keeps #106's 50 under the line and 32 exact with a
search under a third of #106's core-hours.

```bash
python experiments/locate-repair/gated_restarts.py --table
python experiments/locate-repair/gated_restarts.py --repair runs/w107 --workers 4
python experiments/locate-repair/gated_restarts.py --match runs/w107
```

Evidence is in `evidence/gated-restarts/` (`gated-restarts.json`, the gated cases and the gated pipeline's results,
duel labels and core-hours; `match.json`, each gated case's rerun against #106's row).

## Results (measured)

| #95's 50 cases | #95 | #106, restarts everywhere | Gated restarts |
|---|---|---|---|
| Cases restarted | 0 | 50 | 5 (250, 252, 272, 281, 292) |
| Under the line (0.01%) | 49 | 50 | 50 |
| Exact (3 of 3 faults found) | 31 | 32 | 32 |
| Median disagreement | 0.00085% | 0.0008% | 0.00075% |
| Labels asked in the duel | 3,261 | 4,258 | 3,426 |
| Search core-hours | 4.90 | 21.62 | 7.54 |

1. **The rule fails, by 0.33 core-hours.** The gate keeps all 50 cases under the line and 32 exact, but the stock
   search on all 50 (4.90) plus the restarted search on the 5 gated ones (2.65 in #106) comes to 7.54, over the 7.21
   the rule allows.
2. **The gate catches 281 and four cases that did not need it.** #95's stock search left one perfect fit on 250, 272,
   281 and 292 and none on 252. Only 281's result changes; 250, 252, 272 and 292 end as in #95 and #106. The other 45
   cases keep #95's results: 275 and 298 end closer than in #106, and 271 and 293 further, all well under the line.
3. **The reruns match #106.** Rerunning the 5 gated cases with #106's restarts gives the same pick, perfect fits, duel,
   chosen fix and result as #106 on every case; only the timings differ.
4. **One case is half the gated cost.** 252, a keep-one case whose stock search found no perfect fit, takes 1.41 of the
   2.65 restarted-search core-hours.
5. **The duel asks 165 more labels than #95, not 997.** Almost all are on 281 (11 to 177).
6. **Cost.** The reruns took 2.47 core-hours of search; the table itself is read from evidence.

## Interpretation

- The gate does what it is for: it restarts where the stock search gives the duel nothing to weigh, catches the one
  case that needed it, and cuts the restarts' extra duel labels from 997 to 165.
- It misses the rule because a gated case pays for its stock search twice: the restarted search refits every triple
  from scratch before restarting. The stock search on the 5 gated cases took 0.63 core-hours; without it the gated
  search would be 6.91, under the third (inferred: computed from the two runs' timings, not measured; #108 has the
  restarted search reuse the stock search's fits and measures it).
- The gate was chosen after seeing #106's 50 cases, so even if #108 passes, it still needs a test on fresh seeds.
