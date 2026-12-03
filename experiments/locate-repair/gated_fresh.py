"""Test the gated restarts on #92's and #93's 50 width-32 cases (roadmap #109).

#107 chose a gate after seeing #95's 50 width-32 cases (seeds 250 to 299): restart the fitter from its grid's 20 best
points only where the stock search leaves at most ``GATE`` (1) perfect fit. #108 made it cheap by having the restarted
search reuse the stock search's fits. Seeds 200 to 249 at H = 32 have first parts and final labels from #92 and #93,
which ran #95's order without #94's screened keep-one search. From those, this runs #95's search, duel and line step
(screen included) on each case, caching every search fit, and, where that search leaves at most one perfect fit, #108's
restarted search with reuse, duel and line step.

The rule, fixed in #109 before running: adopt the gated restarts for later runs if no case that #95's pipeline puts
under the line leaves it and no exact is lost.

    python experiments/locate-repair/gated_fresh.py --repair runs/w109 --workers 4
    python experiments/locate-repair/gated_fresh.py --summary runs/w109
"""

import json
from multiprocessing import Pool
from pathlib import Path
import shutil
import sys
import time

import reuse_fits as rf  # #108's cache; sets H = 32, #94's screen and #106's restarts
import fresh_end as fe

rs = rf.rs
GATE = 1
SEEDS = tuple(range(200, 250))
SOURCES = {s: rs.EVIDENCE / ("width-32-repair" if s < 212 else "width-32-more") for s in SEEDS}
OUT = rs.EVIDENCE / "gated-fresh"
TIMING = ("search_seconds", "seconds")


def prepare(folder):
    (OUT / "labels").mkdir(parents=True, exist_ok=True)
    for sub in ("stock", "restart"):
        (folder / sub).mkdir(parents=True, exist_ok=True)
    for s in SEEDS:
        shutil.copy(SOURCES[s] / "labels" / f"case-{s}.npz", OUT / "labels" / f"case-{s}.npz")
        for sub in ("stock", "restart"):
            shutil.copy(SOURCES[s] / "first-part" / f"case-{s}.json", folder / sub / f"case-{s}.json")


def job(args):
    seed, pick, folder = args
    rf.CACHE.clear()
    for key in rf.COUNTS:
        rf.COUNTS[key] = 0
    rf.STAGE["name"] = "stock"
    rs.k.wt.fit = rf.stock_fit
    fe.repair((seed, pick, folder / "stock"))
    stock = json.loads((folder / "stock" / f"case-{seed}.repair.json").read_text())
    gated = len(stock["perfect"]) <= GATE
    if gated:
        rf.STAGE["name"] = "restart"
        rs.k.wt.fit = rs.fit
        for key in rs.CALLS:
            rs.CALLS[key] = 0
        fe.repair((seed, pick, folder / "restart"))
    (folder / f"case-{seed}.counts.json").write_text(json.dumps(
        {"gated": gated, "cache": rf.COUNTS, "calls": rs.CALLS if gated else None}) + "\n")
    return seed, gated


def summary(folder):
    earlier = {}
    for name in ("width-32-repair", "width-32-more"):
        earlier.update({r["seed"]: r for r in json.loads((rs.EVIDENCE / name / f"{name}.json").read_text())})
    stock, restart, counts = {}, {}, {}
    for s in SEEDS:
        stock[s] = json.loads((folder / "stock" / f"case-{s}.repair.json").read_text())
        counts[s] = json.loads((folder / f"case-{s}.counts.json").read_text())
        if counts[s]["gated"]:
            restart[s] = json.loads((folder / "restart" / f"case-{s}.repair.json").read_text())
    gated = sorted(restart)
    chosen = {s: restart.get(s, stock[s]) for s in SEEDS}
    res_earlier = {s: tuple(earlier[s]["every_winner"]) for s in SEEDS}
    res_stock = {s: tuple(stock[s]["every_winner"]) for s in SEEDS}
    res = {s: tuple(chosen[s]["every_winner"]) for s in SEEDS}
    moves = fe.moves(list(SEEDS), res_stock, res)
    stock_hours = sum(stock[s]["search_seconds"] for s in SEEDS) / 3600
    restart_hours = sum(restart[s]["search_seconds"] for s in gated) / 3600
    duel = lambda row: row["duel"]["asked"] if row["duel"] else 0
    for s in SEEDS:
        shutil.copy(folder / f"case-{s}.counts.json", OUT / "counts" / f"case-{s}.json")
    return {"seeds": list(SEEDS), "gate": GATE, "gated": gated,
            "gated_search": {str(s): stock[s]["search"] for s in gated},
            "result_92_93": fe.tally(res_earlier), "result_stock": fe.tally(res_stock), "result": fe.tally(res),
            "stock_vs_92_93": fe.moves(list(SEEDS), res_earlier, res_stock), "result_vs_stock": moves,
            "rule_holds": not moves["lost"] and not moves["lost_exact"],
            "true_perfect_stock": sorted(s for s in SEEDS if stock[s]["true_perfect"]),
            "true_perfect": sorted(s for s in SEEDS if chosen[s]["true_perfect"]),
            "duel_labels_stock": sum(duel(stock[s]) for s in SEEDS), "duel_labels": sum(duel(chosen[s]) for s in SEEDS),
            "core_hours": {"stock_search": round(stock_hours, 3), "restart_search": round(restart_hours, 3),
                           "search": round(stock_hours + restart_hours, 3),
                           "stock_pipeline": round(sum(stock[s]["seconds"] for s in SEEDS) / 3600, 3),
                           "restart_pipeline": round(sum(restart[s]["seconds"] for s in gated) / 3600, 3)},
            "per_case": {str(s): {"search": stock[s]["search"], "perfect_stock": len(stock[s]["perfect"]),
                                  "perfect": len(chosen[s]["perfect"]), "result_92_93": res_earlier[s],
                                  "result_stock": res_stock[s], "result": res[s],
                                  "true_perfect_stock": stock[s]["true_perfect"],
                                  "true_perfect": chosen[s]["true_perfect"], **counts[s]} for s in SEEDS}}


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    if "--summary" in sys.argv:
        (OUT / "counts").mkdir(parents=True, exist_ok=True)
        result = summary(Path(sys.argv[sys.argv.index("--summary") + 1]))
        (OUT / "gated-fresh.json").write_text(json.dumps(result, indent=1) + "\n")
        print(json.dumps({key: v for key, v in result.items() if key not in ("per_case", "seeds")}, indent=1))
    else:
        folder = Path(sys.argv[sys.argv.index("--repair") + 1])
        workers = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 1
        rs.k.SOURCES[200] = OUT
        prepare(folder)
        rs.k.cr.install("columns")
        rs.k.br.install()
        rs.pfit.install()
        rs.pfit.fit = rf.cached
        fe.rd.run_seed = rs.duel
        jobs = [(s, fe.pick_of(json.loads((folder / "stock" / f"case-{s}.json").read_text())), folder) for s in SEEDS]
        with Pool(workers) as pool:  # forked after the installs above
            for s, gated in pool.imap_unordered(job, jobs):
                print("done", s, "gated" if gated else "", time.strftime("%H:%M:%S"), flush=True)
        print("finished", flush=True)
