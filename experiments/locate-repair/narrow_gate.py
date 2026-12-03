"""Restrict the gated restarts to keep-two searches (roadmap #110).

#107's gate restarts the fitter from its grid's 20 best points where the stock search leaves at most one perfect fit;
#108 has the restarts reuse the stock search's fits. Over #95's 50 width-32 cases (#108) and #92's and #93's 50
(#109), the gate fired on 15 and changed one result for the better (281, a keep-two case), and the five gated
keep-one cases ended as without the restarts while carrying most of the cost. This reads, from #108's and #109's
runs, each gated case's stock and restarted results, duel labels and restarted-search seconds, and compares #109's
gate with a narrower one that restarts only keep-two searches.

The rule, fixed in #110 before computing: adopt the narrower gate if, on all 100 cases, it gives the same results as
#109's gate and cuts the restarted-search core-hours by at least half.

    python experiments/locate-repair/narrow_gate.py --table runs/w108 runs/w109
"""

import json
from pathlib import Path
import sys

from wide_compare import EVIDENCE
import fresh_end as fe

OUT = EVIDENCE / "narrow-gate"


def load(folder, sub, s):
    return json.loads((folder / sub / f"case-{s}.repair.json").read_text())


def table(run108, run109):
    rows95 = {r["seed"]: r for r in json.loads((EVIDENCE / "width-32-screened" / "width-32-screened.json").read_text())}
    fresh = json.loads((EVIDENCE / "gated-fresh" / "gated-fresh.json").read_text())
    reuse = json.loads((EVIDENCE / "reuse-fits" / "reuse-fits.json").read_text())
    cases = {}
    for s in sorted(rows95):  # #95's cases: stock rows from #95, restarted rows from #108's restart pass
        gated = str(s) in reuse["cases"]
        cases[s] = {"set": "95", "search": rows95[s]["search"], "gated": gated, "stock": rows95[s],
                    "restart": load(run108, "restart", s) if gated else None}
    for s in fresh["seeds"]:  # #109's cases
        gated = s in fresh["gated"]
        stock = load(run109, "stock", s)
        cases[s] = {"set": "109", "search": stock["search"], "gated": gated, "stock": stock,
                    "restart": load(run109, "restart", s) if gated else None}
    seeds = sorted(cases)
    duel = lambda row: row["duel"]["asked"] if row["duel"] else 0

    def gate(narrow):
        use = {s: c["gated"] and not (narrow and c["search"] == "keep-one") for s, c in cases.items()}
        rows = {s: cases[s]["restart"] if use[s] else cases[s]["stock"] for s in seeds}
        return use, rows

    use_wide, wide = gate(False)
    use_narrow, narrow = gate(True)
    res_wide = {s: tuple(wide[s]["every_winner"]) for s in seeds}
    res_narrow = {s: tuple(narrow[s]["every_winner"]) for s in seeds}
    hours = lambda use: round(sum(cases[s]["restart"]["search_seconds"] for s in seeds if use[s]) / 3600, 3)
    by_set = lambda res, name: fe.tally({s: res[s] for s in seeds if cases[s]["set"] == name})
    same = all(res_wide[s] == res_narrow[s] for s in seeds)
    return {"seeds": seeds, "gated_wide": [s for s in seeds if use_wide[s]],
            "gated_narrow": [s for s in seeds if use_narrow[s]],
            "dropped": [s for s in seeds if use_wide[s] and not use_narrow[s]],
            "result_wide": {"95": by_set(res_wide, "95"), "109": by_set(res_wide, "109")},
            "result_narrow": {"95": by_set(res_narrow, "95"), "109": by_set(res_narrow, "109")},
            "same_results": same, "differ": [s for s in seeds if res_wide[s] != res_narrow[s]],
            "duel_labels_wide": sum(duel(wide[s]) for s in seeds),
            "duel_labels_narrow": sum(duel(narrow[s]) for s in seeds),
            "duel_labels_stock": sum(duel(cases[s]["stock"]) for s in seeds),
            "restart_core_hours_wide": hours(use_wide), "restart_core_hours_narrow": hours(use_narrow),
            "stock_search_core_hours": round(sum(cases[s]["stock"]["search_seconds"] for s in seeds) / 3600, 3),
            "rule_holds": same and hours(use_narrow) <= hours(use_wide) / 2,
            "per_gated_case": {str(s): {"set": cases[s]["set"], "search": cases[s]["search"],
                                        "stock": cases[s]["stock"]["every_winner"],
                                        "restart": cases[s]["restart"]["every_winner"],
                                        "restart_search_seconds": cases[s]["restart"]["search_seconds"],
                                        "duel_stock": duel(cases[s]["stock"]),
                                        "duel_restart": duel(cases[s]["restart"])}
                               for s in seeds if use_wide[s]}}


if __name__ == "__main__":
    i = sys.argv.index("--table")
    result = table(Path(sys.argv[i + 1]), Path(sys.argv[i + 2]))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "narrow-gate.json").write_text(json.dumps(result, indent=1) + "\n")
    print(json.dumps({key: v for key, v in result.items() if key != "seeds"}, indent=1))
