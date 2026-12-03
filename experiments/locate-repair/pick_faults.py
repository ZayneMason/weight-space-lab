"""Count the picks that hold fewer than two broken weights (roadmap #111).

The one case still over the line after #109, 224, has a pick that holds none of its three broken weights. The
keep-two search keeps two of the pick's weights and refits a third, and the keep-one search keeps one and refits two,
so a keep-two search can hold all three faults only if the pick holds at least two, and a keep-one search only if it
holds at least one. Over #95's 50 width-32 cases and #109's 50, this counts how many picks hold 0, 1, 2 or 3 broken
weights, which search each case ran, whether that search could reach all three faults, and where each case ends under
#110's pipeline (the stock search, with restarts on keep-two cases that leave at most one perfect fit).

The rule, fixed in #111 before computing: if at least 3 of the 100 picks hold no broken weight, a later item tries a
search not anchored on the pick on those cases; otherwise 224 is recorded as a rare failure and this line stops.

    python experiments/locate-repair/pick_faults.py --table runs/w109
"""

from collections import Counter
import json
from pathlib import Path
import sys

from wide_compare import EVIDENCE

OUT = EVIDENCE / "pick-faults"
LINE = 1e-4
NEEDED = {"keep-two": 2, "keep-one": 1}


def table(run109):
    rows95 = {r["seed"]: r for r in json.loads((EVIDENCE / "width-32-screened" / "width-32-screened.json").read_text())}
    rows106 = {r["seed"]: r for r in json.loads((EVIDENCE / "restart-search" / "restart-search.json").read_text())}
    narrow = json.loads((EVIDENCE / "narrow-gate" / "narrow-gate.json").read_text())
    restarted = {int(s): v["restart"] for s, v in narrow["per_gated_case"].items() if int(s) in narrow["gated_narrow"]}
    cases = {}
    for s in narrow["seeds"]:
        row = rows95[s] if s in rows95 else json.loads((run109 / "stock" / f"case-{s}.repair.json").read_text())
        final = restarted.get(s, row["every_winner"])
        if s in rows95 and s in restarted:
            assert final == rows106[s]["every_winner"]
        held = row["pick"]["faults_found"]
        cases[s] = {"set": "95" if s in rows95 else "109", "search": row["search"], "pick_holds": held,
                    "pick_wrong": row["pick_wrong"], "reachable": held >= NEEDED[row["search"]],
                    "result": final, "under_line": final[0] < LINE, "exact": final[1] == 3}
    seeds = sorted(cases)
    holds = Counter(c["pick_holds"] for c in cases.values())
    count = lambda h, test: sum(1 for c in cases.values() if c["pick_holds"] == h and test(c))
    by_holds = {str(h): {"cases": count(h, lambda c: True),
                         "keep_one": count(h, lambda c: c["search"] == "keep-one"),
                         "under_line": count(h, lambda c: c["under_line"]),
                         "exact": count(h, lambda c: c["exact"]),
                         "seeds": [s for s in seeds if cases[s]["pick_holds"] == h]} for h in range(4)}
    unreachable = [s for s in seeds if not cases[s]["reachable"]]
    return {"seeds": seeds, "pick_holds": {str(h): holds.get(h, 0) for h in range(4)}, "by_holds": by_holds,
            "unreachable": unreachable,
            "unreachable_under_line": [s for s in unreachable if cases[s]["under_line"]],
            "reachable_not_exact": [s for s in seeds if cases[s]["reachable"] and not cases[s]["exact"]],
            "over_line": [s for s in seeds if not cases[s]["under_line"]],
            "exact": sum(c["exact"] for c in cases.values()),
            "under_line": sum(c["under_line"] for c in cases.values()),
            "rule_holds": holds.get(0, 0) >= 3, "per_case": {str(s): cases[s] for s in seeds}}


if __name__ == "__main__":
    result = table(Path(sys.argv[sys.argv.index("--table") + 1]))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "pick-faults.json").write_text(json.dumps(result, indent=1) + "\n")
    print(json.dumps({key: v for key, v in result.items() if key not in ("seeds", "per_case")}, indent=1))
