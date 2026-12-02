# Find a two-pass cut that keeps 257 exact (roadmap #101)

**Date:** December 2, 2026 · **Status:** done; 10,000 triples is the smallest cut that keeps 257 exact, 8.6% of its
triples, so the 16-case rerun at 10,000 is allowed (#102) · **Cost:** 9.46 core-hours, within the roadmap's estimate
of about 3 to 4 per cut.

#100's 2,000-triple two-pass committee kept 14 of 16 cases under the line but lost 257: the changed committees led to
a pick from another arm that edits none of the broken weights, so the keep-one search had nothing to keep.
`two_pass_cut.py` reruns #100's whole order on 257 alone with the cut at 5,000, 10,000 and 20,000 triples, each in its
own folder, and compares each with #95 and #100. Every committee build still refines every triple from the current
values; only the cut, the number of the first pass's best triples also refined from the coarse optimum, changes.

The rule, fixed in #101 before running: take the smallest cut that keeps 257 exact; if it is under a fifth of 257's
116,354 triples, rerun the 16 cases at that cut as a later item, and adopt it there only if no case leaves the line and
no exact is lost against #95.

```bash
python experiments/locate-repair/two_pass_cut.py --keep 5000 --output runs/w101-5000 --only 257   # and 10000, 20000
python experiments/locate-repair/two_pass_cut.py --keep 5000 --repair runs/w101-5000 --only 257
python experiments/locate-repair/two_pass_cut.py --keep 5000 --score runs/w101-5000
cp runs/w101-5000/case-257.json experiments/locate-repair/evidence/two-pass-cut/5000/first-part/
python experiments/locate-repair/two_pass_cut.py --summary 5000 10000 20000
```

Evidence is in `evidence/two-pass-cut/` (`summary.json`, 257 at each cut against #95 and #100; for each cut,
`first-part/case-257.json` with its seconds, `two-pass-cut-<cut>.json` with the search, duel and result, `check.json`,
the score, and `labels/`).

## Results (measured)

| Case 257 | Cut, share of triples | Pick arm | Pick | Result | First part, core-hours |
|---|---|---|---|---|---|
| #95 | all | #65's repair | 0.0406%, 1 | 0.0004%, 3 | 5.56 |
| #100 | 2,000, 1.7% | boundary | 0.0439%, 0 | 0.0439%, 0 | 2.85 |
| #101 | 5,000, 4.3% | #68's pick | 0.0254%, 1 | 0.0002%, 2 | 2.83 |
| #101 | 10,000, 8.6% | #65's repair | 0.0406%, 1 | 0.0004%, 3 | 2.86 |
| #101 | 20,000, 17.2% | #65's repair | 0.0406%, 1 | 0.0004%, 3 | 2.95 |

Each pick and result cell is the disagreement on a million probe inputs and the faults found of 3. Every run took
three stages and used the keep-one search.

1. **10,000 is the smallest cut that keeps 257 exact.** At 10,000 and 20,000 the pick is the same arm and edits the
   same three weights as #95's (two hidden biases and one hidden weight), with values that differ only in the fourth
   decimal place, and the keep-one search and duel reach #95's exact result, 0.0004% with all three faults found.
2. **5,000 keeps 257 under the line but not exact.** Its pick came from #68's arm and edits a different set of weights
   that still includes one broken weight, so the keep-one search had an edit to keep: the result is 0.0002% with two
   of three faults found. Against #100's 2,000, that is the difference between a pick with one true edit and one with
   none.
3. **The rule allows the rerun.** 10,000 is 8.6% of 257's 116,354 triples, under a fifth.
4. **The cut barely changes the first part's time on 257.** It took 10,195 seconds at 5,000, 10,282 at 10,000 and
   10,617 at 20,000, against 10,264 for #100's 2,000 and 20,005 for #95.
5. **Cost.** 9.46 core-hours: 8.64 for the three first parts, 0.81 for the keep-one searches and 0.01 for the duels
   and line steps. The roadmap asked to run the cuts smallest first and stop at the first exact one; the three ran at
   once instead, on four cores, which spent the 20,000 run (3.24 core-hours) to save wall time.

## Interpretation

- A larger cut puts 257 back on #95's path: the same pick, so the same labels and the same result (inferred: the
  stages' labels match #95's, since the pick is the same arm with the same edits; the labels were not compared).
- The cut size is not where the first part's hours go between 2,000 and 20,000 (inferred: the first pass, which
  refines every triple from the current values, dominates, so a larger cut costs little; the runs shared a machine
  and are not a controlled timing). That makes 10,000, or even 20,000, about as cheap as #100's 2,000 on 257,
  roughly half of #95's first part.
- One case is not the 16. #100 also changed 259's and 281's stage counts and worsened three picks that the search
  rescued; #102 reruns all 16 at 10,000 under #100's rule.
