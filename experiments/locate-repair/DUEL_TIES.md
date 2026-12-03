# Read the duel rounds where the repair ends with fewer faults than the pick held (roadmap #112)

**Date:** December 3, 2026 · **Status:** done; the rule does not hold: a tie-break by weights shared with the pick
keeps more broken weights on all 7 cases but fewer on 2 others (202, 234), so the duel's choice is recorded as sound
for behaviour and exactness is left as it is · **Cost:** under 0.01 core-hours (read from evidence).

#111 found 7 of the 100 width-32 cases (216, 239, 241, 243, 246, 276, 295) where the duel takes a refit holding fewer
broken weights than the pick, all still under the line. The duel's winner is the candidate getting the most asked
labels right; on a tie it is the pick if the pick is tied, otherwise the first tied refit in the search's order.
`duel_ties.py` reads every duel among the 100 (#95's and #109's rows, with #110's restarted rows where its gate fires)
and, where the pick is not tied, applies a tie-break known at run time: keep the tied refit sharing the most weights
with the pick, then the search's order. It counts which winners change and how many broken weights each holds.

The rule, fixed in #112 before computing: if the tie-break keeps a candidate with more broken weights on at least 4 of
the 7 and changes no other case's winner to one holding fewer, a later item reruns the duel with it; otherwise the
duel's choice is recorded as sound for behaviour and exactness is left as it is.

```bash
python experiments/locate-repair/duel_ties.py --table runs/w108 runs/w109
```

Evidence is in `evidence/duel-ties/` (`duel-ties.json`: each duel's tied candidates and the broken weights each holds,
the stock and tie-break winners, and the cases where they differ).

## Results (measured)

| 100 width-32 cases | Cases |
|---|---|
| Duels run (4 keep-one cases found no perfect fit) | 96 |
| The pick gets the most labels right, alone or tied | 25 |
| Two or more refits tie at the top without the pick | 65 |
| ...with a refit holding all three broken weights among them | 58 |
| One refit alone at the top | 6 |

| Winner changed by the tie-break | Cases | Seeds |
|---|---|---|
| Holds more broken weights | 7 | 216, 239, 241, 243, 246, 276, 295 |
| Holds fewer | 2 | 202, 234 (3 to 2) |
| Holds as many | 16 | |
| All | 25 | |

1. **The rule does not hold.** The tie-break keeps a refit holding more broken weights on all 7 of #111's cases, but
   on 202 and 234 it trades a refit holding all three for one holding two. Both stay as they are.
2. **Every one of the 7 is a tie.** In each, a refit holding as many broken weights as the pick, or more, gets as many
   labels right as the winner; the stock rule takes the first tied refit in the search's order instead. Ties at the
   top are the rule, not the exception: 87 of the 96 duels end with two or more candidates tied.
3. **The tie-break amounts to keeping the pick's own triple.** On 24 of its 25 changes the winner it takes is the
   pick's three weights refitted, the only keep-two refit sharing all three with the pick. Where the pick holds a
   wrong weight, as on 202 and 234 (each holds two), that refit holds it too.
4. **Counted by broken weights, the tie-break gains.** Taking each winner's broken weights as its result, it ends 70
   cases exact against 67 (5 gained, 2 lost). Its winners are not refined by the line step, so their disagreements are
   not known without a rerun.
5. **Cost.** Under 0.01 core-hours: every figure is read from #95's, #109's and #110's evidence.

## Interpretation

- The duel cannot tell tied refits apart from the labels it asks, and #91 found that asking more labels where tied
  refits split rarely splits them: the tied refits are nearly the same function. That all 7 cases stay under the line
  fits this (inferred: the choice among tied refits barely changes behaviour).
- Keeping the pick's own triple on a tie helps when the pick holds all three broken weights and hurts when it holds a
  wrong one, and nothing known at run time says which. The rule asked for no loss, so the duel stays as it is.
- With #111 and #112, the width-32 repair's open questions are closed on these 100 cases: 99 under the line, 67
  exact, the one failure a pick with no broken weight. Two changes were adopted on these cases only: #102's two-pass
  committee in the first part and #110's narrow gate in the search. #113 runs the whole repair with both on 50 fresh
  width-32 seeds.
