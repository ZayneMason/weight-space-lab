# Count the picks that hold fewer than two broken weights (roadmap #111)

**Date:** December 3, 2026 · **Status:** done; the rule does not hold: 1 of the 100 picks holds no broken weight
(224), short of 3, so 224 is recorded as a rare failure and the search line of work stops here · **Cost:** under
0.01 core-hours (read from evidence).

The one case still over the line after #109, 224, has a pick that holds none of its three broken weights. The keep-two
search keeps two of the pick's weights and refits a third, and the keep-one search keeps one and refits two, so a
keep-two search can hold all three faults only if the pick holds at least two, and a keep-one search only if it holds
at least one. `pick_faults.py` reads #95's 50 width-32 cases (seeds 250 to 299) and #109's 50 (seeds 200 to 249) and
counts how many picks hold 0, 1, 2 or 3 broken weights, which search each case ran, whether that search could reach all
three faults, and where each case ends under #110's pipeline (the stock search, with restarts on keep-two cases that
leave at most one perfect fit).

The rule, fixed in #111 before computing: if at least 3 of the 100 picks hold no broken weight, a later item tries a
search not anchored on the pick on those cases; otherwise 224 is recorded as a rare failure and this line stops.

```bash
python experiments/locate-repair/pick_faults.py --table runs/w109
```

Evidence is in `evidence/pick-faults/` (`pick-faults.json`: counts by broken weights in the pick, the cases each search
cannot finish, and each case's set, search, pick, reach and final result).

## Results (measured)

| Broken weights in the pick | Cases (#95's / #109's) | Keep-one searches | Under the line | Exact |
|---|---|---|---|---|
| 3 | 62 (29 / 33) | 8 | 62 | 57 |
| 2 | 29 (18 / 11) | 3 | 29 | 8 |
| 1 | 8 (3 / 5) | 4 | 8 | 2 |
| 0 | 1 (0 / 1) | 0 | 0 | 0 |
| All | 100 | 15 | 99 | 67 |

| Cases the search cannot finish | Search | Pick holds | Final result |
|---|---|---|---|
| 224 | keep-two | 0 | 0.0211%, 0 faults found |
| 210 | keep-two | 1 | 0.0013%, 1 found |
| 283 | keep-two | 1 | 0.0009%, 1 found |
| 215 | keep-two | 1 | 0.0008%, 1 found |
| 230 | keep-two | 1 | 0.0004%, 1 found |

1. **The rule does not hold.** 1 of the 100 picks holds no broken weight, short of the 3 the rule asks for. 224 is
   recorded as a rare failure, and no search not anchored on the pick is tried.
2. **The pick usually holds most of the broken weights.** 91 of 100 picks hold two or three; 62 hold all three, and
   57 of those end exact.
3. **Five searches cannot reach all three faults, and four of them still end under the line.** Each is a keep-two
   search on a pick holding at most one broken weight. 210, 215, 230 and 283 end between 0.0004% and 0.0013% with 1
   fault found; only 224, with none, ends over.
4. **The keep-one search turns one-fault picks exact.** Of the 4 keep-one cases whose pick holds one broken weight,
   242 and 257 end exact, 249 finds 2 and 256 finds 1; all 4 are under the line.
5. **Seven cases end with fewer faults found than the pick held.** 216, 239, 246, 276 and 295 have picks holding all
   three and end with 2 found; 241 and 243 have picks holding two and end with 1. All 7 are under the line: the duel
   took a refit over the pick, and on 276 that refit ties the true triple on all 60 duel labels.
6. **Cost.** Under 0.01 core-hours: every figure is read from #95's, #109's and #110's evidence.

## Interpretation

- Over 100 width-32 cases the repair puts 99 under the line, and the one it does not is the only pick of 100 with no
  broken weight. A search not anchored on the pick would be paid on every case to help about one in 100 (inferred: it
  must range over far more triples than the keep-two search's 478 or the keep-one search's 2,000).
- Finding every broken weight is not needed to land under the line: 4 cases with one fault found and the 7 that end
  with fewer faults than their pick held all stay under it (inferred: as in #69, other weights can make up the
  difference).
- The 7 cases in finding 5 lose exactness in the duel, not in the search. #112 reads their duel rounds to see whether
  the winner tied a candidate holding more broken weights, which a tie-break known at run time could keep.
