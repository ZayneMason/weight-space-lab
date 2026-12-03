"""Reuse the stock search's fits in the gated restarts (roadmap #108).

#107 gated #106's grid restarts to the 5 of #95's 50 cases where the stock search leaves at most one perfect fit
(250, 252, 272, 281, 292). It kept #106's 50 under the line and 32 exact, but its search took 7.54 core-hours, over
the 7.21 (a third of #106's) its rule allowed, because a gated case's restarted search refits every triple before
restarting. This runs each gated case twice in one process: first #95's stock search, pipeline and all, caching every
search fit; then #106's restarted search, which takes each triple's stock fit from the cache and only restarts the
fits that miss 1 to 30 labels. The two searches are timed separately.

The rule, fixed in #108 before running: adopt the gate with reuse if all 5 cases' results match #106's and the gated
search (#95's stock search on the other 45, plus the measured stock search and restarts on the 5) is under a third of
#106's 21.62 core-hours.

    python experiments/locate-repair/reuse_fits.py --repair runs/w108 --workers 4
    python experiments/locate-repair/reuse_fits.py --summary runs/w108
"""

import copy
import hashlib
import json
from multiprocessing import Pool
from pathlib import Path
import sys
import time

import restart_search as rs  # sets H = 32 and #106's restarts
import fresh_end as fe

RUN95 = rs.RUN95
RUN106 = rs.w.OUT
GATED = json.loads((rs.EVIDENCE / "gated-restarts" / "gated-restarts.json").read_text())["gated"]
OUT = rs.EVIDENCE / "reuse-fits"
TIMING = ("search_seconds", "seconds")
CACHE = {}
COUNTS = {"stored": 0, "reused": 0, "missed": 0}
_stock = rs.pfit.fit


def key(x, y, triple, previous):
    return (tuple(tuple(p) for p in triple), hashlib.sha1(x.tobytes() + y.tobytes()).hexdigest(), repr(previous))


def cached(case, x, y, triple, previous=None):
    """#85's fitter, its search fits stored on the stock pass and read back on the restart pass."""
    if not rs.STATE["search"]:
        return _stock(case, x, y, triple, previous)
    k = key(x, y, triple, previous)
    if STAGE["name"] == "restart":
        if k in CACHE:
            COUNTS["reused"] += 1
            return copy.deepcopy(CACHE[k])
        COUNTS["missed"] += 1
        return _stock(case, x, y, triple, previous)
    best = _stock(case, x, y, triple, previous)
    CACHE[k] = copy.deepcopy(best)
    COUNTS["stored"] += 1
    return best


def stock_fit(case, x, y, triple, previous=None):
    return cached(case, x, y, triple, previous)


STAGE = {"name": "stock"}


def job(args):
    seed, pick, folder = args
    CACHE.clear()
    for k in COUNTS:
        COUNTS[k] = 0
    STAGE["name"] = "stock"
    rs.k.wt.fit = stock_fit
    fe.repair((seed, pick, folder / "stock"))
    STAGE["name"] = "restart"
    rs.k.wt.fit = rs.fit
    for k in rs.CALLS:
        rs.CALLS[k] = 0
    fe.repair((seed, pick, folder / "restart"))
    (folder / f"case-{seed}.counts.json").write_text(json.dumps({"cache": COUNTS, "calls": rs.CALLS}) + "\n")
    return seed


def summary(folder):
    rows95 = {r["seed"]: r for r in json.loads((RUN95 / "width-32-screened.json").read_text())}
    rows106 = {r["seed"]: r for r in json.loads((RUN106 / "restart-search.json").read_text())}
    cases = {}
    for s in GATED:
        stock = json.loads((folder / "stock" / f"case-{s}.repair.json").read_text())
        restart = json.loads((folder / "restart" / f"case-{s}.repair.json").read_text())
        keys = sorted(set(restart) - set(TIMING))
        cases[str(s)] = {
            "stock_matches_95": [key for key in keys if stock[key] != rows95[s].get(key)] == [],
            "restart_different_from_106": [key for key in keys if restart[key] != rows106[s].get(key)],
            "stock_search_seconds": stock["search_seconds"], "restart_search_seconds": restart["search_seconds"],
            "search_seconds_95": rows95[s]["search_seconds"], "search_seconds_106": rows106[s]["search_seconds"],
            **json.loads((folder / f"case-{s}.counts.json").read_text())}
    other = sum(r["search_seconds"] for s, r in rows95.items() if s not in GATED)
    gated = sum(v["stock_search_seconds"] + v["restart_search_seconds"] for v in cases.values())
    search_106 = sum(r["search_seconds"] for r in rows106.values()) / 3600
    hours = {"search_95_other_45": round(other / 3600, 3), "gated_5_stock_and_restarts": round(gated / 3600, 3),
             "gated_5_in_107": round(sum(rows95[s]["search_seconds"] + rows106[s]["search_seconds"]
                                         for s in GATED) / 3600, 3),
             "search_gated": round((other + gated) / 3600, 3), "search_106": round(search_106, 3)}
    match = all(not v["restart_different_from_106"] for v in cases.values())
    return {"gated": GATED, "cases": cases, "all_match_106": match,
            "all_stock_match_95": all(v["stock_matches_95"] for v in cases.values()),
            "core_hours": hours, "third_of_106": round(search_106 / 3, 3),
            "rule_holds": match and hours["search_gated"] < search_106 / 3}


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    if "--summary" in sys.argv:
        result = summary(Path(sys.argv[sys.argv.index("--summary") + 1]))
        (OUT / "reuse-fits.json").write_text(json.dumps(result, indent=1) + "\n")
        print(json.dumps(result, indent=1))
    else:
        folder = Path(sys.argv[sys.argv.index("--repair") + 1])
        workers = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 1
        rs.w.SEEDS = tuple(GATED)
        rs.w.NAME, rs.w.OUT = "reuse-fits-run", OUT / "run"
        rs.k.SOURCES[200] = rs.w.OUT
        for sub in ("stock", "restart"):
            rs.prepare(folder / sub)
        rs.k.cr.install("columns")
        rs.k.br.install()
        rs.pfit.install()
        rs.pfit.fit = cached
        fe.rd.run_seed = rs.duel
        jobs = [(s, fe.pick_of(json.loads((folder / "stock" / f"case-{s}.json").read_text())), folder)
                for s in GATED]
        with Pool(workers) as pool:  # forked after the installs above
            for s in pool.imap_unordered(job, jobs):
                print("done", s, time.strftime("%H:%M:%S"), flush=True)
        print("finished", flush=True)
