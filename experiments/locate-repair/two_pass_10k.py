"""Rerun #95's repair with a two-pass committee at 10,000 triples (roadmap #102).

#100 reran #95's whole order on its 16 three-stage cases with a 2,000-triple two-pass committee and lost case 257.
#101 found that 10,000 triples is the smallest cut that keeps 257 exact, on #95's pick, at about the same first-part
cost. This reruns #100's experiment with the cut at 10,000 and nothing else changed, and compares each case with #95
and with #100. The rule, from #100 and fixed in #102 before running: adopt the cut only if no case leaves the line and
no exact is lost against #95.

    python experiments/locate-repair/two_pass_10k.py --output runs/w102 --part 0 --parts 4    # first part, parts 0 to 3
    python experiments/locate-repair/two_pass_10k.py --repair runs/w102 --workers 4           # search, duel, line
    python experiments/locate-repair/two_pass_10k.py --score runs/w102
    python experiments/locate-repair/two_pass_10k.py --compare runs/w102
"""

import json
import shutil
import sys
from pathlib import Path

import two_pass_repair as tp
import fresh_end as fe
import keep_one as k
import width_32 as w
from wide_compare import EVIDENCE

tp.KEEP = 10000
w.NAME = "two-pass-10k"
w.OUT = EVIDENCE / w.NAME
k.SOURCES[200] = w.OUT
RUN100 = EVIDENCE / "two-pass-repair"


def compare(folder):
    """#100's comparison with #95, plus each case's result against #100's, and the first parts saved as evidence."""
    result = tp.compare(folder)
    rows100 = {r["seed"]: r for r in json.loads((RUN100 / "two-pass-repair.json").read_text())}
    res100 = {s: tuple(rows100[s]["every_winner"]) for s in tp.THREE_STAGE}
    res = {s: tuple(result["per_case"][str(s)]["result"][1]) for s in tp.THREE_STAGE}
    result["result_100"] = fe.tally(res100)
    result["result_vs_100"] = fe.moves(list(tp.THREE_STAGE), res100, res)
    result["rule_holds"] = not result["result_vs_95"]["lost"] and not result["result_vs_95"]["lost_exact"]
    saved = w.OUT / "first-part"
    saved.mkdir(parents=True, exist_ok=True)
    for s in tp.THREE_STAGE:
        shutil.copy(folder / f"case-{s}.json", saved / f"case-{s}.json")
    return result


if __name__ == "__main__":
    if "--compare" in sys.argv:
        result = compare(Path(sys.argv[sys.argv.index("--compare") + 1]))
        (w.OUT / "compare.json").write_text(json.dumps(result, indent=1) + "\n")
        print(json.dumps({key: v for key, v in result.items() if key != "per_case"}, indent=1))
    else:
        w.main()
