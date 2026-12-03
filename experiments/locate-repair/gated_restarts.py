"""Restart only where the stock search finds at most one perfect fit (roadmap #107).

#106 restarted the fitter from its grid's 20 best points on every search fit that misses 1 to 30 labels, on all of
#95's 50 cases: every case ended under the line and 32 were exact, but the search cost 4.4 times #95's, and only case
281 needed the restarts. On 281 #95's stock search left the pick as its only perfect fit. This gates the restarts:
the stock search runs on every case, and only on a case where it leaves at most ``GATE`` (1) perfect fit is the search
rerun with #106's restarts. ``--table`` reads the gated pipeline's results, duel labels and cost from #95's and #106's
evidence; ``--repair`` reruns the gated cases with #106's restarts and ``--match`` checks they match #106's.

The rule, fixed in #107 before computing: adopt the gate if it keeps #106's 50 under the line and 32 exact with a
search under a third of #106's core-hours.

    python experiments/locate-repair/gated_restarts.py --table
    python experiments/locate-repair/gated_restarts.py --repair runs/w107 --workers 4
    python experiments/locate-repair/gated_restarts.py --match runs/w107
"""

import json
from multiprocessing import Pool
from pathlib import Path
import sys
import time

import restart_search as rs  # sets H = 32 and #106's restarts
import fresh_end as fe

GATE = 1
RUN95 = rs.RUN95
RUN106 = rs.w.OUT
OUT = rs.EVIDENCE / "gated-restarts"
TIMING = ("search_seconds", "seconds")


def rows(folder, name):
    return {r["seed"]: r for r in json.loads((folder / f"{name}.json").read_text())}


def gated(rows95):
    return sorted(s for s, r in rows95.items() if len(r["perfect"]) <= GATE)


def duel_labels(row):
    return row["duel"]["asked"] if row["duel"] else 0


def table():
    rows95, rows106 = rows(RUN95, "width-32-screened"), rows(RUN106, "restart-search")
    seeds = sorted(rows95)
    gate = gated(rows95)
    chosen = {s: rows106[s] if s in gate else rows95[s] for s in seeds}
    res95 = {s: tuple(rows95[s]["every_winner"]) for s in seeds}
    res106 = {s: tuple(rows106[s]["every_winner"]) for s in seeds}
    res = {s: tuple(chosen[s]["every_winner"]) for s in seeds}
    hours = {
        "search_95": sum(rows95[s]["search_seconds"] for s in seeds) / 3600,
        "search_106": sum(rows106[s]["search_seconds"] for s in seeds) / 3600,
        # the stock search on every case, then the restarted search on the gated cases
        "search_gated": (sum(rows95[s]["search_seconds"] for s in seeds)
                         + sum(rows106[s]["search_seconds"] for s in gate)) / 3600,
        # the same, if the gated cases' restarted search reused the stock search's fits
        "search_gated_reusing_fits": (sum(rows95[s]["search_seconds"] for s in seeds)
                                      + sum(rows106[s]["search_seconds"] - rows95[s]["search_seconds"]
                                            for s in gate)) / 3600}
    hours = {key: round(v, 3) for key, v in hours.items()}
    result = fe.tally(res)
    result["median"] = round(result["median"], 9)
    return {"gate": GATE, "seeds": seeds, "gated": gate,
            "gated_search": {str(s): rows95[s]["search"] for s in gate},
            "result_95": fe.tally(res95), "result_106": fe.tally(res106), "result": result,
            "result_vs_106": fe.moves(seeds, res106, res),
            "same_as_106": sorted(s for s in seeds if res[s] == res106[s]),
            "duel_labels_95": sum(duel_labels(rows95[s]) for s in seeds),
            "duel_labels_106": sum(duel_labels(rows106[s]) for s in seeds),
            "duel_labels": sum(duel_labels(chosen[s]) for s in seeds),
            "core_hours": hours, "third_of_106": round(hours["search_106"] / 3, 3),
            "rule_holds": (result["under_0.01%"] == 50 and result["exact"] == 32
                           and hours["search_gated"] < hours["search_106"] / 3)}


def match(folder):
    out = {}
    for s in json.loads((OUT / "gated-restarts.json").read_text())["gated"]:
        again = json.loads((folder / f"case-{s}.repair.json").read_text())
        before = json.loads((Path(sys.argv[sys.argv.index("--from") + 1]) / f"case-{s}.repair.json").read_text()
                            ) if "--from" in sys.argv else rows(RUN106, "restart-search")[s]
        keys = sorted(set(again) - set(TIMING))
        out[str(s)] = {"same": [key for key in keys if again[key] == before.get(key)],
                       "different": [key for key in keys if again[key] != before.get(key)],
                       "search_seconds": again["search_seconds"], "search_seconds_106": before["search_seconds"]}
    return {"cases": out, "all_match": all(not v["different"] for v in out.values())}


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    if "--table" in sys.argv:
        result = table()
        (OUT / "gated-restarts.json").write_text(json.dumps(result, indent=1) + "\n")
        print(json.dumps({key: v for key, v in result.items() if key not in ("seeds", "same_as_106")}, indent=1))
    elif "--match" in sys.argv:
        result = match(Path(sys.argv[sys.argv.index("--match") + 1]))
        (OUT / "match.json").write_text(json.dumps(result, indent=1) + "\n")
        print(json.dumps(result, indent=1))
    else:
        folder = Path(sys.argv[sys.argv.index("--repair") + 1])
        workers = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 1
        rs.w.SEEDS = tuple(json.loads((OUT / "gated-restarts.json").read_text())["gated"])
        rs.w.NAME, rs.w.OUT = "gated-restarts-rerun", OUT / "rerun"
        rs.k.SOURCES[200] = rs.w.OUT
        rs.prepare(folder)
        rs.k.cr.install("columns")
        rs.k.br.install()
        rs.pfit.install()
        rs.k.wt.fit = rs.fit
        fe.rd.run_seed = rs.duel
        jobs = [(s, fe.pick_of(json.loads((folder / f"case-{s}.json").read_text())), folder) for s in rs.w.SEEDS]
        with Pool(workers) as pool:  # forked after the installs above
            for s in pool.imap_unordered(rs.job, jobs):
                print("done", s, time.strftime("%H:%M:%S"), flush=True)
        print("finished", flush=True)
