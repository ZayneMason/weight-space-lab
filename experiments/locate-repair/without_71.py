"""Rerun the search with #65's repair as the pick, without #71's stage (roadmap #117).

In #113 the first part cost 66.9 of 76 core-hours, and 32.9 of those are recorded as #71's stage (``seconds_71``),
which builds the candidates (#68's pick, restarts, boundary, bigger) and the duel among them. #65's stages alone end
with a saved repair (``repair65``) and the final labels the search uses. On #113's 50 cases this reruns #113's search,
duel and line step with ``repair65`` as the pick wherever #113's pick was another candidate; where it already was,
#113's result stands. The search is #113's with #116's change: where a keep-two search leaves at most one perfect fit
(#110's gate) or a keep-one search finds none (#116's flag), the search is rerun with #106's restarts, reusing the
stock search's fits (#108).

The rule, fixed in #117 before running: if at least 48 of the 50 end under the line with ``repair65`` as the pick, a
later item tests a first part without #71's stage on fresh seeds; otherwise #71's stage stays.

    python experiments/locate-repair/without_71.py --repair runs/w117 --workers 4
    python experiments/locate-repair/without_71.py --summary runs/w117
"""

import json
from multiprocessing import Pool
from pathlib import Path
import sys
import time

import adopted_fresh as af  # #113's seeds, labels and results; H = 32
import fresh_end as fe

EVIDENCE = af.tp.w.EVIDENCE
NAME = "without-71"
OUT = EVIDENCE / NAME
SEEDS = af.SEEDS
LINE = af.LINE
GATE = af.GATE


def first_row(seed):
    return json.loads((af.OUT / "first-part" / f"case-{seed}.json").read_text())


def repair65(row):
    c = row["candidates"]["repair65"]
    return {"pick": "repair65", "winner": c["winner"], "edits": c["edits"], "disagreement": c["disagreement"],
            "faults_found": c["faults_found"]}


def job(args):
    import reuse_fits as rf
    rs = rf.rs
    seed, folder = args
    pick = repair65(first_row(seed))
    rf.CACHE.clear()
    for key in rf.COUNTS:
        rf.COUNTS[key] = 0
    rf.STAGE["name"] = "stock"
    rs.k.wt.fit = rf.stock_fit
    fe.repair((seed, pick, folder / "stock"))
    stock = json.loads((folder / "stock" / f"case-{seed}.repair.json").read_text())
    gated = ((stock["search"] == "keep-two" and len(stock["perfect"]) <= GATE)  # #110's narrow gate
             or (stock["search"] == "keep-one" and not stock["perfect"]))  # #116's no-fit flag
    if gated:
        rf.STAGE["name"] = "restart"
        rs.k.wt.fit = rs.fit
        for key in rs.CALLS:
            rs.CALLS[key] = 0
        fe.repair((seed, pick, folder / "restart"))
    (folder / f"case-{seed}.counts.json").write_text(json.dumps(
        {"gated": gated, "cache": rf.COUNTS, "calls": rs.CALLS if gated else None}) + "\n")
    return seed, gated


def changed():
    """Seeds whose #113 pick was not #65's repair."""
    return [s for s in SEEDS if fe.pick_of(first_row(s))["pick"] != "repair65"]


def repair(folder, workers):
    import reuse_fits as rf
    rs = rf.rs
    rs.k.SOURCES[300] = af.OUT  # #113's final labels
    for sub in ("stock", "restart"):
        (folder / sub).mkdir(parents=True, exist_ok=True)
    rs.k.cr.install("columns")
    rs.k.br.install()
    rs.pfit.install()
    rs.pfit.fit = rf.cached
    fe.rd.run_seed = rs.duel
    jobs = [(s, folder) for s in changed() if not (folder / f"case-{s}.counts.json").exists()]
    with Pool(workers) as pool:  # forked after the installs above
        for s, gated in pool.imap_unordered(job, jobs):
            print("done", s, "gated" if gated else "", time.strftime("%H:%M:%S"), flush=True)
    print("finished", flush=True)


def summary(folder):
    earlier = json.loads((af.OUT / "adopted-fresh.json").read_text())["per_case"]
    rows = {}
    for s in changed():
        counts = json.loads((folder / f"case-{s}.counts.json").read_text())
        sub = "restart" if counts["gated"] else "stock"
        stock = json.loads((folder / "stock" / f"case-{s}.repair.json").read_text())
        row = json.loads((folder / sub / f"case-{s}.repair.json").read_text())
        rows[s] = {"pick_113": fe.pick_of(first_row(s))["pick"], "pick": [row["pick"]["disagreement"],
                                                                         row["pick"]["faults_found"]],
                   "search": stock["search"], "perfect_stock": len(stock["perfect"]), "gated": counts["gated"],
                   "result": row["every_winner"], "result_113": earlier[str(s)]["result"],
                   "seconds": stock["seconds"] + (row["seconds"] if counts["gated"] else 0)}
    res = {s: tuple(rows[s]["result"]) if s in rows else tuple(earlier[str(s)]["result"]) for s in SEEDS}
    picks = {s: tuple(rows[s]["pick"]) if s in rows else tuple(earlier[str(s)]["pick"]) for s in SEEDS}
    under = sum(1 for s in SEEDS if res[s][0] < LINE)
    seconds_71 = sum(first_row(s)["seconds_71"] for s in SEEDS)
    # Found after the run, not part of the rule: #65's triple refitted to #65's own final labels (``rebuilt65``).
    fits = [s for s in SEEDS if first_row(s)["candidates"]["rebuilt65"]["practice_accuracy"] == 1.0]
    mixed = {s: res[s] if s in fits else tuple(earlier[str(s)]["result"]) for s in SEEDS}
    return {"seeds": list(SEEDS), "changed": sorted(rows), "pick": fe.tally(picks), "result": fe.tally(res),
            "under_line": under, "exact": sum(1 for s in SEEDS if res[s][1] == 3),
            "over_line": {str(s): res[s][0] for s in SEEDS if res[s][0] >= LINE},
            "under_line_113": sum(1 for s in SEEDS if earlier[str(s)]["result"][0] < LINE),
            "lost_line": [s for s in rows if res[s][0] >= LINE > rows[s]["result_113"][0]],
            "gained_line": [s for s in rows if res[s][0] < LINE <= rows[s]["result_113"][0]],
            "lost_exact": [s for s in rows if res[s][1] < 3 == rows[s]["result_113"][1]],
            "gained_exact": [s for s in rows if res[s][1] == 3 > rows[s]["result_113"][1]],
            "gated": sorted(s for s in rows if rows[s]["gated"]), "rule_holds": under >= 48,
            "core_hours": {"seconds_71": round(seconds_71 / 3600, 3),
                           "search": round(sum(r["seconds"] for r in rows.values()) / 3600, 3)},
            "after_the_fact": {"fits_65": fits, "misses_65": [s for s in SEEDS if s not in fits],
                               "under_line": sum(1 for s in SEEDS if mixed[s][0] < LINE),
                               "exact": sum(1 for s in SEEDS if mixed[s][1] == 3),
                               "seconds_71_fits": round(sum(first_row(s)["seconds_71"] for s in fits) / 3600, 3),
                               "search_fits": round(sum(rows[s]["seconds"] for s in fits if s in rows) / 3600, 3)},
            "per_case": {str(s): rows[s] for s in sorted(rows)}}


if __name__ == "__main__":
    if "--summary" in sys.argv:
        OUT.mkdir(parents=True, exist_ok=True)
        result = summary(Path(sys.argv[sys.argv.index("--summary") + 1]))
        (OUT / f"{NAME}.json").write_text(json.dumps(result, indent=1) + "\n")
        print(json.dumps({key: v for key, v in result.items() if key not in ("per_case", "seeds")}, indent=1))
    else:
        workers = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 1
        repair(Path(sys.argv[sys.argv.index("--repair") + 1]), workers)
