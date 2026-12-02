"""Add grid restarts to #95's search (roadmap #106).

#105 found that restarting the fitter from its grid's 20 best points fits case 281's true triple perfectly on #95's
final labels, where the stock fitter's single start leaves it 12 labels short, and makes only one other triple of 477
perfect. This reruns #95's search, refit duel and line step on its 50 cases, from #95's own first parts and final
labels, with one change: in the keep-one or keep-two search, every fit that misses 1 to ``RAISED`` (30) labels is
refitted from the grid's ``grid_restarts.STARTS`` best points and the best of all the fits kept. The duel's and the
line step's own fits are #95's.

The rule, fixed in #106 before running: adopt the restarts only if no case leaves the line and no exact is lost
against #95.

    python experiments/locate-repair/restart_search.py --repair runs/w106 --workers 4
    python experiments/locate-repair/restart_search.py --score runs/w106
    python experiments/locate-repair/restart_search.py --compare runs/w106
"""

import json
from multiprocessing import Pool
from pathlib import Path
import shutil
import sys
import time

import width_32_screened as ws  # H = 32 and #94's screened keep-one search
import fresh_end as fe
import grid_restarts as gr
import keep_one as k
import perfect_fit as pfit
import width_32 as w
from wide_compare import EVIDENCE

RUN95 = EVIDENCE / "width-32-screened"
RAISED = 30
w.NAME = "restart-search"
w.OUT = EVIDENCE / w.NAME
w.SEEDS = tuple(range(250, 300))
k.SOURCES[200] = w.OUT
STATE = {"search": True}
CALLS = {"fits": 0, "restarted": 0, "improved": 0, "made_perfect": 0}
_duel = fe.rd.run_seed


def fit(case, x, y, triple, previous=None):
    """#85's fitter, then, inside the search, the restarts on a fit that misses 1 to ``RAISED`` labels."""
    best = pfit.fit(case, x, y, triple, previous)
    if not STATE["search"]:
        return best
    CALLS["fits"] += 1
    missed = int(round((1 - best[0][0]) * len(y)))
    if 0 < missed <= RAISED:
        CALLS["restarted"] += 1
        for row in gr.grid_points(case, x, y, triple)[:gr.STARTS]:
            trial = gr.from_start(case, x, y, triple, list(row[2:]))
            if trial[0] > best[0]:
                CALLS["improved"] += trial[0][0] > best[0][0]
                best = trial
        CALLS["made_perfect"] += best[0][0] == 1.0
    return best


def duel(args):
    """#95's duel and fits: the restarts stay off outside the search."""
    STATE["search"] = False
    try:
        return _duel(args)
    finally:
        STATE["search"] = True


def prepare(folder):
    (w.OUT / "labels").mkdir(parents=True, exist_ok=True)
    folder.mkdir(parents=True, exist_ok=True)
    for s in w.SEEDS:
        shutil.copy(RUN95 / "labels" / f"case-{s}.npz", w.OUT / "labels" / f"case-{s}.npz")
        shutil.copy(RUN95 / "first-part" / f"case-{s}.json", folder / f"case-{s}.json")


def job(args):
    for key in CALLS:
        CALLS[key] = 0
    seed = fe.repair(args)
    path = args[2] / f"case-{seed}.calls.json"
    if not path.exists():
        path.write_text(json.dumps(CALLS) + "\n")
    return seed


def compare(folder):
    rows95 = {r["seed"]: r for r in json.loads((RUN95 / "width-32-screened.json").read_text())}
    rows = {r["seed"]: r for r in json.loads((w.OUT / f"{w.NAME}.json").read_text())}
    seeds = list(w.SEEDS)
    res95 = {s: tuple(rows95[s]["every_winner"]) for s in seeds}
    res = {s: tuple(rows[s]["every_winner"]) for s in seeds}
    calls = {s: json.loads((folder / f"case-{s}.calls.json").read_text()) for s in seeds}
    for s in seeds:
        shutil.copy(folder / f"case-{s}.calls.json", w.OUT / "calls" / f"case-{s}.json")
    changed = [s for s in seeds if rows[s]["perfect"] != rows95[s]["perfect"]]
    moves = fe.moves(seeds, res95, res)
    return {"seeds": seeds, "raised": RAISED, "starts": gr.STARTS, "result_95": fe.tally(res95),
            "result": fe.tally(res), "result_vs_95": moves,
            "rule_holds": not moves["lost"] and not moves["lost_exact"],
            "perfect_changed": changed,
            "true_perfect_95": sorted(s for s in seeds if rows95[s]["true_perfect"]),
            "true_perfect": sorted(s for s in seeds if rows[s]["true_perfect"]),
            "same_result": sorted(s for s in seeds if res[s] == res95[s]),
            "calls": {key: sum(c[key] for c in calls.values()) for key in CALLS},
            "search_core_hours_95": round(sum(rows95[s]["search_seconds"] for s in seeds) / 3600, 3),
            "search_core_hours": round(sum(rows[s]["search_seconds"] for s in seeds) / 3600, 3),
            "per_case": {str(s): {"result_95": res95[s], "result": res[s], "perfect_95": len(rows95[s]["perfect"]),
                                  "perfect": len(rows[s]["perfect"]), "true_perfect_95": rows95[s]["true_perfect"],
                                  "true_perfect": rows[s]["true_perfect"], "search": rows[s]["search"],
                                  "duel_winner": rows[s]["duel"]["winner"] if rows[s]["duel"] else None,
                                  "calls": calls[s]} for s in seeds}}


if __name__ == "__main__":
    if "--compare" in sys.argv:
        (w.OUT / "calls").mkdir(parents=True, exist_ok=True)
        result = compare(Path(sys.argv[sys.argv.index("--compare") + 1]))
        (w.OUT / "compare.json").write_text(json.dumps(result, indent=1) + "\n")
        print(json.dumps({key: v for key, v in result.items() if key != "per_case"}, indent=1))
    elif "--score" in sys.argv:
        w.main()
    else:
        folder = Path(sys.argv[sys.argv.index("--repair") + 1])
        workers = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 1
        prepare(folder)
        k.cr.install("columns")
        k.br.install()
        pfit.install()
        k.wt.fit = fit
        fe.rd.run_seed = duel
        jobs = [(s, fe.pick_of(json.loads((folder / f"case-{s}.json").read_text())), folder) for s in w.SEEDS]
        with Pool(workers) as pool:  # forked after the installs above
            for s in pool.imap_unordered(job, jobs):
                print("done", s, time.strftime("%H:%M:%S"), flush=True)
        print("finished", flush=True)
