# Run the keep-one search on #95's picks where the keep-two search fell short (roadmap #103)

**Date:** December 2, 2026 · **Status:** done; the rule fails: the keep-one search leaves 281 where #95 did, because
the fitter, not the search, misses its true triple · **Cost:** 1.37 core-hours, within the roadmap's estimate of about
1 to 2.

#102 made case 281 exact. Its pick missed one of #65's final labels, so the order ran the screened keep-one search
instead of the keep-two search, and that found the true triple. #102 inferred that the search was what mattered.
`keep_one_95.py` tests that on #95's own first parts and final labels: it reruns #95's search, refit duel and line step
on 281, and on 258 and 267, the two cases every run leaves at two faults found, with the screened keep-one search
forced on. For each case it also records whether a true triple is in #95's keep-two list and in the screened keep-one
list, and how many of #95's final labels the fitter gets right on each true triple.

The rule, fixed in #103 before running: if the keep-one search makes 281 exact on #95's pick, a later item tests
running both searches on every case where the pick is not exact.

```bash
python experiments/locate-repair/keep_one_95.py --repair runs/w103 --workers 3
python experiments/locate-repair/keep_one_95.py --summary runs/w103
```

Evidence is in `evidence/keep-one-95/` (`summary.json`, each case against #95; `diagnose.json`, the true triples in each
list and their fits; `case-*.repair.json`, each case's search, duel and result).

## Results (measured)

| Case | #95 search | True triple in #95's list | True triple's fit on #95's labels | Keep-one result | #95 result |
|---|---|---|---|---|---|
| 281 | keep-two, 478 | yes | 1,084 of 1,096 | 0.0224%, 2 | 0.0224%, 2 |
| 258 | keep-one, 2,000 | yes | all 1,096 | 0.0015%, 2 | 0.0015%, 2 |
| 267 | keep-two, 478 | yes (2) | all 1,096 | 0.0012%, 2 | 0.0012%, 2 |

Each result is the disagreement on a million probe inputs and the faults found of 3. In every case the duel kept the
pick.

1. **The rule fails.** On #95's pick and labels, the keep-one search leaves 281 at 0.0224% with two faults found,
   exactly #95's result.
2. **The search was never the problem on 281.** Its true triple (hidden weights 41, 54 and 56) is in #95's keep-two
   list, which keeps two of the pick's weights (here 54 and 56) and tries every third, and in the screened keep-one
   list. On #95's
   1,096 final labels the fitter gets 1,084 right on it, 12 wrong. The broken weights' original values get every
   label right, so a perfect fit exists. With no perfect fit for the true triple, the only perfect fit in either search
   is the pick's own weights, and the duel keeps the pick after 11 labels.
3. **#85's nudge step does not reach it.** That step runs only when a fit misses 1 to 3 labels (`NEAR = 3`); 12 is
   past it.
4. **258 and 267 are not a search problem either.** The fitter fits their true triples perfectly on #95's labels, in
   both #95's search and this one: 141 triples fit every label on 258 and 48 on 267, against 18 for #95's keep-two
   search on 267. The duel asked 256 labels in each and kept the pick, which finds two of the three faults, as in #95.
5. **This corrects #102's interpretation.** #102 credited 281's gain to the keep-one search running. Both searches hold
   the true triple; what differed is that on #102's labels the fitter reached a perfect fit on it and on #95's labels
   it did not.
6. **Cost.** 1.37 core-hours: 1.09 for the three searches, duels and line steps, and 0.28 for the lists and true-triple
   fits, run three cases at a time on three cores (each case's time from its start to its last log line).

## Interpretation

- 281 is a fitter miss on #95's labels: the true triple sits in both search lists but fits 12 labels short (inferred:
  the fitter's grids and local refine stop in a different basin from the original values on these labels; #102's
  labels happened to lead it to the right one).
- Raising the nudge step's limit past 12 missed labels is the cheapest thing to test on 281. #104 does that and counts
  how often #95's searches hold a true triple that the fitter fits short.
- 258 and 267 look like #91's tied refits: several triples, the true one among them, fit every label, and the duel
  cannot tell them apart in 256 labels (inferred: not checked here whether the tied fits are the same function).
