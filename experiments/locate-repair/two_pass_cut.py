"""Find a two-pass cut that keeps 257 exact (roadmap #101).

#100 reran #95's whole order on its 16 three-stage cases with a two-pass committee: every committee build refines all
triples from the current values and only the first pass's best 2,000 from the coarse optimum. It kept 14 of 16 cases
under the line but lost 257, where the changed committees led to a pick that shares no edit with the broken weights.
This reruns #100's order on 257 alone with the cut at 5,000, 10,000 and 20,000 triples, each in its own folder, and
records which cuts keep 257 exact.

The rule, fixed in #101 before running: take the smallest cut that keeps 257 exact; if it is under a fifth of 257's
triples, rerun the 16 cases at that cut (a later item) and adopt it only if no case leaves the line and no exact is
lost against #95.

    python experiments/locate-repair/two_pass_cut.py --keep 5000 --output runs/w101-5000 --only 257
    python experiments/locate-repair/two_pass_cut.py --keep 5000 --repair runs/w101-5000 --only 257
    python experiments/locate-repair/two_pass_cut.py --keep 5000 --score runs/w101-5000
    cp runs/w101-5000/case-257.json experiments/locate-repair/evidence/two-pass-cut/5000/first-part/
    python experiments/locate-repair/two_pass_cut.py --summary 5000 10000 20000
"""

import json
import sys

import two_pass_repair as tp
import fresh_end as fe
import keep_one as k
import width_32 as w
from wide_compare import EVIDENCE

SEED = 257
OUT = EVIDENCE / "two-pass-cut"


def configure(keep):
    tp.KEEP = keep
    w.NAME = f"two-pass-cut-{keep}"
    w.OUT = OUT / str(keep)
    w.SEEDS = (SEED,)
    k.SOURCES[200] = w.OUT


def summary(keeps):
    """257 at each cut against #95 and #100: the pick, the result, the stages and the first part's time."""
    first95 = json.loads((tp.RUN95 / "first-part" / f"case-{SEED}.json").read_text())
    row95 = {r["seed"]: r for r in json.loads((tp.RUN95 / "width-32-screened.json").read_text())}[SEED]
    first100 = json.loads((EVIDENCE / "two-pass-repair" / "first-part" / f"case-{SEED}.json").read_text())
    rows100 = json.loads((EVIDENCE / "two-pass-repair" / "two-pass-repair.json").read_text())
    row100 = {r["seed"]: r for r in rows100}[SEED]
    triples = json.loads((EVIDENCE / "two-pass" / "ranks.json").read_text())["per_case"][str(SEED)]["triples"]

    def entry(first, row):
        p = fe.pick_of(first)
        return {"stages_run": first["stages_run"], "pick_arm": row["pick"]["pick"],
                "pick": [p["disagreement"], p["faults_found"]], "search": row["search"],
                "result": row["every_winner"], "exact": row["every_winner"][1] == 3,
                "under_line": row["every_winner"][0] < 1e-4,
                "core_hours_first": round((first["seconds_65"] + first["seconds_71"]) / 3600, 3),
                "core_hours_rest": round(row["seconds"] / 3600, 3)}

    cuts = {}
    for keep in keeps:
        first = json.loads((OUT / str(keep) / "first-part" / f"case-{SEED}.json").read_text())
        row = json.loads((OUT / str(keep) / f"two-pass-cut-{keep}.json").read_text())[0]
        cuts[str(keep)] = {"share_of_71_triples": round(keep / triples, 4), **entry(first, row)}
    exact = [int(c) for c, v in cuts.items() if v["exact"]]
    return {"seed": SEED, "triples_71_in_99": triples,
            "run_95": entry(first95, row95), "run_100": entry(first100, row100),
            "cuts": cuts, "smallest_exact": min(exact) if exact else None,
            "rerun_allowed": bool(exact) and min(exact) < triples / 5,
            "core_hours": round(sum(v["core_hours_first"] + v["core_hours_rest"] for v in cuts.values()), 2)}


if __name__ == "__main__":
    if "--summary" in sys.argv:
        i = sys.argv.index("--summary")
        result = summary([int(x) for x in sys.argv[i + 1:]])
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / "summary.json").write_text(json.dumps(result, indent=1) + "\n")
        print(json.dumps(result, indent=1))
    else:
        i = sys.argv.index("--keep")
        configure(int(sys.argv[i + 1]))
        del sys.argv[i:i + 2]
        w.main()
