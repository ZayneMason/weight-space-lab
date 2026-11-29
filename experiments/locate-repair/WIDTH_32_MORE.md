# Run the fixed repair on 38 more fresh seeds at width 32 (roadmap #93)

**Date:** November 29, 2026 · **Status:** done on seeds 212 to 249 at H = 32; with #92's 12 that makes 50, as in
#90 · **Cost:** 98.9 core-hours recorded, about twice the roadmap's estimate of 50, because the keep-one search ran
on 9 cases and took 37.7 of them.

#92 ran #90's fixed order at H = 32 on #60's 12 seeds: 12 of 12 under 0.01% and 9 exact, but 12 cases give a loose
rate. `width_32_more.py` runs `width_32.py` unchanged on 38 fresh seeds (212 to 249) and writes its evidence to its
own folder:

- #83's first part (#65's stage with its network saved, #71's stage and #81's gated duel), giving the pick;
- #84's keep-one search where the pick misses one of #65's final labels, #89's keep-two search elsewhere, both with
  #85's fitter, then #88's refit duel;
- #82's flat-line step on any flat winner (#92's one change from #90), with #90's gated version scored beside it.

Nothing was tuned between #92 and this run. Seeds 212 to 249 had not been run at H = 32 before (inferred: some of
these numbers were used at H = 16, but a seed builds a different network and different broken weights at each width).

```bash
python experiments/locate-repair/width_32_more.py --output runs/w93 --part 0 --parts 4    # first part, parts 0 to 3
python experiments/locate-repair/width_32_more.py --repair runs/w93 --workers 4           # search, duel, line step
python experiments/locate-repair/width_32_more.py --score runs/w93
```

Evidence is in `evidence/width-32-more/`: `width-32-more.json` (every case's search, candidates, duel, chosen
network, line step and seconds), `check.json` (the score), `first-part/` (each case's first part), `duel/` (each
duel's rounds and labels right, for the 35 cases with candidates) and `labels/` (#65's final labels for each case).

## Results (measured)

| 38 fresh cases at H = 32 | under 0.01% | exact | median disagreement | over the line |
|---|---|---|---|---|
| #65's own repair (this run) | 28 | 15 | 0.0027% | 10 cases |
| The pick (#71, #81) | 37 | 25 | 0.00135% | 224 |
| Search and refit duel | 37 | 25 | 0.00095% | 224 |
| Then the line step on any flat winner (the result) | **37** | **25** | **0.0010%** | 224 (0.0211%) |
| #90's order, line step only on a kept pick | 37 | 25 | 0.0010% | 224 |

| The same order elsewhere | cases | under 0.01% | exact | core-hours a case |
|---|---|---|---|---|
| #90, fresh seeds at H = 16 | 50 | 50 (100%) | 36 (72%) | 0.62 |
| #92, #60's seeds at H = 32 | 12 | 12 (100%) | 9 (75%) | 1.32 |
| This run, fresh seeds at H = 32 | 38 | 37 (97%) | 25 (66%) | 2.60 |
| #92 and this run together, H = 32 | 50 | **49 (98%)** | **34 (68%)** | 2.29 |

| Why the 13 results short of exact stop there | cases |
|---|---|
| The true triple is a perfect fit and among the candidates, but the duel picks another | 10: 214, 216, 221, 227, 239, 241, 242, 243, 246, 249 |
| The pick has one broken weight, so no triple keeping two of its weights is the true one | 2: 215, 230 |
| The pick has no broken weight and the true triple is not among the candidates | 1: 224 |

1. **37 of 38 end under the line, and the pick already does.** #65's own repair leaves 10 over; #71's and #81's
   stages bring 9 of them under. The one left over is 224: #65's repair finds one of the three broken weights
   (0.0885%), the pick finds none (0.0307%), and the duel's winner among 42 candidates, after 256 labels, ends at
   0.0211%, still with none. The worst result under the line is 213 at 0.0034%; 214, 238 and 241 end with no
   disagreement on the million probe inputs.
2. **The search and duel leave the count exact the same, trading three for three.** Against the pick, 19 cases get
   closer and 8 further. 213, 232 and 234 gain the third broken weight; 216, 239 and 246 lose one, in each case to
   a tied candidate (216 goes from 0.0015% to 0.0001% while losing it).
3. **Ten of the 13 short of exact are the same kind as #92's 201 and 209.** The true triple fits every label, sits
   among the candidates, and loses the duel to another perfect fit (#91 found such tied refits are the same function).
   Two more, 215 and 230, are #92's 210 again: a pick with one broken weight, so the keep-two search cannot reach
   the true triple, yet both end under 0.0010%. Only 224 is new.
4. **The keep-one search ran on 9 cases, cost 37.7 core-hours, and moved none across the line or to exact.** 219,
   220, 225, 226, 228, 231, 242, 244 and 249 have a pick that misses one of #65's final labels, so each fits 38,161
   triples (#92 had none). All 9 picks were already under the line and 7 already exact. The search brings 242 and
   249 from one broken weight to two and 225, 228 and 244 slightly closer (the largest 228, 0.0007% to 0.0001%); 219
   and 220 find no perfect fit. Each search took 2.8 to 4.9 hours on one core; 249's ran last, alone, for 4.9 hours.
5. **The line step changes two networks, and one for the worse.** 7 duel winners are flat. On 214 the step leaves
   0 at 0; on 220 it moves an exact pick from 0.0006% to 0.0031%, still exact and under the line. Running it on any
   flat winner rather than only on a kept pick changes nothing here: both orders give the same 38 networks.
6. **Cost.** 98.9 core-hours: 58.1 for the first part (1.53 a case; 219, 226 and 248 take 4.4 to 5.2 core-hours),
   37.7 for the 9 keep-one searches, 1.4 for the 29 keep-two searches (478 triples each, median 162 seconds) and 1.8
   for the duels and line steps (2,229 duel labels, median 21.5 a case; 224 and 246 ask the most, 256). That is 2.6
   core-hours a case, 2.0 times #92's and 4.2 times #90's; without the keep-one searches it would be 1.6. The container
   restarted twice, once in each half of the run; the stages resumed from their saved files, and the recorded seconds
   may leave out the time lost (inferred: under an hour each).

## Interpretation

- At 50 seeds the fixed order holds at H = 32: 49 of 50 under the 0.01% line and 34 exact (68%), against #90's 50
  and 36 (72%) at H = 16. The exact rates are within noise of each other (inferred: 95% intervals of about 54% to
  79% and 58% to 83%). 224 is the first miss of the line since #90's order was fixed.
- What stops exact is what stopped it at H = 16: ties among perfect fits (10 of 13), which #91 found are the same
  function, so (inferred) exact undercounts how often the repaired network is right. Picks with one broken weight
  that fit every label (215, 230, #92's 210) are a steady second cause, about 1 case in 17 at H = 32.
- The keep-one search is now the largest avoidable cost: 38% of the run for no change in under the line or exact.
  Its gate (a pick that misses one of #65's labels) fired on 7 picks that were already exact (inferred: at H = 32 a
  missed label is more often noise near the boundary than a missing broken weight). Testing a cheaper keep-one step
  on these 9 cases is #94.
- 224 is the case to study: the pick finds none of the three broken weights, yet every stage lowers disagreement, so
  (inferred) the search ends in a different triple that imitates the true one closely but not exactly.
