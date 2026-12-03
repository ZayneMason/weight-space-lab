"""Read the duel rounds where the repair ends with fewer faults than the pick held (roadmap #112).

#111 found 7 of the 100 width-32 cases (216, 239, 241, 243, 246, 276, 295) where the duel takes a refit holding fewer
broken weights than the pick, all still under the line. The duel's winner is the candidate getting the most asked
labels right; on a tie it is the pick if the pick is tied, otherwise the first tied refit in the search's order. This
reads every duel among the 100 (#95's and #109's rows, with #110's restarted rows where its gate fires) and, where the
pick is not tied, applies a tie-break known at run time: keep the tied refit sharing the most weights with the pick,
then the search's order. It counts, on the 7 and on the other 93, which winners change and how many broken weights
each holds.

The rule, fixed in #112 before computing: if the tie-break keeps a candidate with more broken weights on at least 4 of
the 7 and changes no other case's winner to one holding fewer, a later item reruns the duel with it; otherwise the
duel's choice is recorded as sound for behaviour and exactness is left as it is.

    python experiments/locate-repair/duel_ties.py --table runs/w108 runs/w109
"""

import json
from pathlib import Path
import sys

from wide_compare import EVIDENCE
import early_values as ev

OUT = EVIDENCE / "duel-ties"
SEVEN = [216, 239, 241, 243, 246, 276, 295]


def held(triple, faults, width=32):
    return len(ev.t3.hits(tuple(tuple(w) for w in triple), faults, width))


def winner(duel, perfect, pick, tie_break):
    """The duel's winner: the stock rule, or the tie-break by weights shared with the pick."""
    top = max(duel["correct"].values())
    tied = [name for name, n in duel["correct"].items() if n == top]
    if "pick" in tied:
        return "pick", tied
    refits = [name for name in tied if name != "pick"]
    if not tie_break:
        return refits[0], tied
    shared = lambda name: len({tuple(w) for w in perfect[int(name[1:])]} & {tuple(w) for w in pick})
    return max(refits, key=lambda name: (shared(name), -refits.index(name))), tied


def table(run108, run109):
    rows95 = {r["seed"]: r for r in json.loads((EVIDENCE / "width-32-screened" / "width-32-screened.json").read_text())}
    narrow = json.loads((EVIDENCE / "narrow-gate" / "narrow-gate.json").read_text())
    cases = {}
    for s in narrow["seeds"]:
        run, sub = (run108, "restart") if s in rows95 else (run109, "restart")
        if s in narrow["gated_narrow"]:
            row = json.loads((run / sub / f"case-{s}.repair.json").read_text())
        elif s in rows95:
            row = rows95[s]
        else:
            row = json.loads((run109 / "stock" / f"case-{s}.repair.json").read_text())
        if row["duel"] is None:
            cases[s] = {"duel": False}
            continue
        pick, perfect, faults = row["pick"]["winner"], row["perfect"], row["faults"]
        hold = lambda name: held(pick if name == "pick" else perfect[int(name[1:])], faults)
        stock, tied = winner(row["duel"], perfect, pick, False)
        broken, _ = winner(row["duel"], perfect, pick, True)
        assert stock == row["duel"]["winner"], s
        cases[s] = {"duel": True, "asked": row["duel"]["asked"], "tied": tied, "pick_tied": "pick" in tied,
                    "held": {name: hold(name) for name in tied}, "pick_holds": hold("pick"),
                    "stock": stock, "tie_break": broken, "stock_holds": hold(stock), "tie_break_holds": hold(broken),
                    "true_tied": any(hold(name) == 3 for name in tied)}
    seeds = sorted(cases)
    duels = [s for s in seeds if cases[s]["duel"]]
    changed = [s for s in duels if cases[s]["stock"] != cases[s]["tie_break"]]
    more = [s for s in changed if cases[s]["tie_break_holds"] > cases[s]["stock_holds"]]
    fewer = [s for s in changed if cases[s]["tie_break_holds"] < cases[s]["stock_holds"]]
    more_seven = [s for s in more if s in SEVEN]
    fewer_other = [s for s in fewer if s not in SEVEN]
    return {"seeds": seeds, "duels": len(duels), "no_duel": [s for s in seeds if not cases[s]["duel"]],
            "tied_top": [s for s in duels if len(cases[s]["tied"]) > 1],
            "pick_tied": [s for s in duels if cases[s]["pick_tied"]],
            "refits_tied_without_pick": [s for s in duels if len(cases[s]["tied"]) > 1 and not cases[s]["pick_tied"]],
            "seven": {str(s): cases[s] for s in SEVEN},
            "changed": changed, "more": more, "fewer": fewer, "more_seven": more_seven, "fewer_other": fewer_other,
            "rule_holds": len(more_seven) >= 4 and not fewer_other,
            "per_case": {str(s): cases[s] for s in seeds}}


if __name__ == "__main__":
    i = sys.argv.index("--table")
    result = table(Path(sys.argv[i + 1]), Path(sys.argv[i + 2]))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "duel-ties.json").write_text(json.dumps(result, indent=1) + "\n")
    print(json.dumps({key: v for key, v in result.items() if key not in ("seeds", "per_case")}, indent=1))
