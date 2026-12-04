"""Widen the screened keep-one search where it finds no perfect fit (roadmap #114).

#113's one failure (304) ran #94's screened keep-one search, found no perfect fit among the 2,000 triples refitted, and
had its true triple ranked 4,167th on the coarse screen. The same happened on 302 and 339 (3,964th, 6,937th) and on
#95's 252 (4,733rd), which end exact only because their picks already are the true triple. That no fit is perfect is
known at run time. On every width-32 keep-one case whose screened search found no perfect fit (219, 220 and 228 from
#109, 252 from #95, 302, 304 and 339 from #113), this reruns the screen, refits the next 6,000 triples by screen rank
(ranks 2,001 to 8,000, in the search's own order), and runs the duel and line step as usual on the pick and any new
perfect fits. None of the first 2,000 fit perfectly, so the perfect fits among the best 8,000 are those among the 6,000.

The rule, fixed in #114 before running: adopt the wider search on a no-fit flag if it puts 304 under the line and
leaves none of the other six further from the original or with fewer faults found; otherwise 304 is recorded as a
second rare failure beside 224.

    python experiments/locate-repair/wide_keep_one.py --repair runs/w114 --workers 4
    python experiments/locate-repair/wide_keep_one.py --summary runs/w114
"""

import json
from multiprocessing import Pool
from pathlib import Path
import sys
import time

import numpy as np

import reuse_fits as rf  # #108's cache; sets H = 32 and #94's screen
import fresh_end as fe
import cheap_keep_one as ck
import early_values as ev

rs = rf.rs
EVIDENCE = rs.EVIDENCE
NAME = "wide-keep-one"
OUT = EVIDENCE / NAME
CASES = {219: "width-32-more", 220: "width-32-more", 228: "width-32-more", 252: "width-32-screened",
         302: "adopted-fresh", 304: "adopted-fresh", 339: "adopted-fresh"}
SEEDS = tuple(sorted(CASES))
START, STOP = 2000, 8000
LINE = 1e-4


def source(seed):
    return EVIDENCE / CASES[seed]


def widened(stash):
    """The keep-one list at screen ranks START to STOP, in the search's own order; stores each triple's rank."""
    def triples(case, winner):
        ts = ck.ALL_TRIPLES(case, winner)
        _, x, y = rs.k.load(case["seed"])
        acc = np.empty(len(ts))
        cost = np.empty(len(ts))
        start = time.perf_counter()
        for j, t in enumerate(ts):
            (acc[j], negative), _ = ev.t3.fit_triple(case, x, y, t, ck.COARSE)
            cost[j] = -negative
        order = ck.order(acc, cost)
        at = np.empty(len(ts), dtype=int)
        at[order] = np.arange(1, len(ts) + 1)
        stash.update({"searched_all": len(ts), "screen_seconds": round(time.perf_counter() - start, 1),
                      "rank": {repr(ts[j]): int(at[j]) for j in order[START:STOP]},
                      "true_ranks": sorted(int(at[j]) for j, t in enumerate(ts)
                                           if len(ev.t3.hits(t, case["faults"], case["width"])) == 3)})
        return [ts[j] for j in np.sort(order[START:STOP])]
    return triples


def job(args):
    seed, folder = args
    rs.k.SOURCES[seed // 100 * 100] = source(seed)  # labels are found by seed // 100 * 100
    pick = fe.pick_of(json.loads((source(seed) / "first-part" / f"case-{seed}.json").read_text()))
    rf.CACHE.clear()
    rf.STAGE["name"] = "stock"
    rs.k.wt.fit = rf.stock_fit
    stash = {}
    rs.k.triples = widened(stash)
    fe.repair((seed, pick, folder))
    row = json.loads((folder / f"case-{seed}.repair.json").read_text())
    row["screen"] = {"searched_all": stash["searched_all"], "screen_seconds": stash["screen_seconds"],
                     "true_ranks": stash["true_ranks"],
                     "perfect_ranks": [stash["rank"][repr(tuple(tuple(w) for w in p))] for p in row["perfect"]]}
    (folder / f"case-{seed}.repair.json").write_text(json.dumps(row) + "\n")
    return seed, len(row["perfect"])


def repair(folder, workers):
    folder.mkdir(parents=True, exist_ok=True)
    rs.k.cr.install("columns")
    rs.k.br.install()
    rs.pfit.install()
    rs.pfit.fit = rf.cached
    fe.rd.run_seed = rs.duel
    jobs = [(s, folder) for s in SEEDS if not (folder / f"case-{s}.repair.json").exists()]
    with Pool(workers) as pool:  # forked after the installs above
        for s, n in pool.imap_unordered(job, jobs):
            print("done", s, n, time.strftime("%H:%M:%S"), flush=True)
    print("finished", flush=True)


def earlier():
    """Each case's result before widening: #110's pipeline for #95's and #109's, #113's for its own."""
    faults = json.loads((EVIDENCE / "pick-faults" / "pick-faults.json").read_text())["per_case"]
    fresh = json.loads((EVIDENCE / "adopted-fresh" / "adopted-fresh.json").read_text())["per_case"]
    return {s: tuple((faults if s < 300 else fresh)[str(s)]["result"]) for s in SEEDS}


def summary(folder):
    rows = {s: json.loads((folder / f"case-{s}.repair.json").read_text()) for s in SEEDS}
    before = earlier()
    after = {s: tuple(rows[s]["every_winner"]) for s in SEEDS}
    further = [s for s in SEEDS if s != 304 and after[s][0] > before[s][0]]
    fewer = [s for s in SEEDS if s != 304 and after[s][1] < before[s][1]]
    rescued = after[304][0] < LINE
    return {"seeds": list(SEEDS), "ranks": [START + 1, STOP],
            "found_perfect": [s for s in SEEDS if rows[s]["perfect"]],
            "true_perfect": [s for s in SEEDS if rows[s]["true_perfect"]],
            "further": further, "fewer": fewer, "rescued_304": rescued,
            "rule_holds": rescued and not further and not fewer,
            "core_hours": {"screen": round(sum(r["screen"]["screen_seconds"] for r in rows.values()) / 3600, 3),
                           "pipeline": round(sum(r["seconds"] for r in rows.values()) / 3600, 3)},
            "per_case": {str(s): {"source": CASES[s], "pick": [rows[s]["pick"]["disagreement"],
                                                                rows[s]["pick"]["faults_found"]],
                                  "before": before[s], "after": after[s], "perfect": len(rows[s]["perfect"]),
                                  "true_perfect": rows[s]["true_perfect"],
                                  "duel": rows[s]["duel"]["winner"] if rows[s]["duel"] else None,
                                  **rows[s]["screen"]} for s in SEEDS}}


if __name__ == "__main__":
    if "--summary" in sys.argv:
        OUT.mkdir(parents=True, exist_ok=True)
        result = summary(Path(sys.argv[sys.argv.index("--summary") + 1]))
        (OUT / f"{NAME}.json").write_text(json.dumps(result, indent=1) + "\n")
        print(json.dumps({key: v for key, v in result.items() if key != "per_case"}, indent=1))
    else:
        workers = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 1
        repair(Path(sys.argv[sys.argv.index("--repair") + 1]), workers)
