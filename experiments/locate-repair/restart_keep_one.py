"""Add restarts to the keep-one search where it finds no perfect fit (roadmap #116).

#115 found that #106's restarts fit 219's and 220's true triples where the keep-one search's stock fits miss 18 to 23
labels. On the seven width-32 keep-one cases whose screened search found no perfect fit (219, 220, 228, 252, 302,
304, 339), this reruns the screened keep-one search on its 2,000 triples with #106's restarted fitter (restarts from the
grid's 20 best points on fits missing 1 to 30 labels; the duel's and line step's fits stay stock), then the duel and
line step as usual.

The rule, fixed in #116 before running and the same as #114's: adopt the restarts on the no-fit flag if they leave
none of the seven further from the original or with fewer faults found; otherwise the keep-one search stays as it is
and the width-32 search line of work closes.

    python experiments/locate-repair/restart_keep_one.py --repair runs/w116 --workers 4
    python experiments/locate-repair/restart_keep_one.py --summary runs/w116
"""

import json
from multiprocessing import Pool
from pathlib import Path
import sys
import time

import wide_keep_one as wk  # the seven cases, their sources and earlier results; sets H = 32 and #94's screen

rs = wk.rs
fe = wk.fe
NAME = "restart-keep-one"
OUT = wk.EVIDENCE / NAME
SEEDS = wk.SEEDS
LINE = wk.LINE


def job(args):
    seed, folder = args
    rs.k.SOURCES[seed // 100 * 100] = wk.source(seed)  # labels are found by seed // 100 * 100
    pick = fe.pick_of(json.loads((wk.source(seed) / "first-part" / f"case-{seed}.json").read_text()))
    for key in rs.CALLS:
        rs.CALLS[key] = 0
    fe.repair((seed, pick, folder))
    row = json.loads((folder / f"case-{seed}.repair.json").read_text())
    row["calls"] = dict(rs.CALLS)
    (folder / f"case-{seed}.repair.json").write_text(json.dumps(row) + "\n")
    return seed, len(row["perfect"])


def repair(folder, workers):
    folder.mkdir(parents=True, exist_ok=True)
    rs.k.cr.install("columns")
    rs.k.br.install()
    rs.pfit.install()
    rs.k.wt.fit = rs.fit  # #106's restarted fitter in the search
    fe.rd.run_seed = rs.duel  # stock fits in the duel
    jobs = [(s, folder) for s in SEEDS if not (folder / f"case-{s}.repair.json").exists()]
    with Pool(workers) as pool:  # forked after the installs above
        for s, n in pool.imap_unordered(job, jobs):
            print("done", s, n, time.strftime("%H:%M:%S"), flush=True)
    print("finished", flush=True)


def summary(folder):
    rows = {s: json.loads((folder / f"case-{s}.repair.json").read_text()) for s in SEEDS}
    before = wk.earlier()
    after = {s: tuple(rows[s]["every_winner"]) for s in SEEDS}
    further = [s for s in SEEDS if after[s][0] > before[s][0]]
    fewer = [s for s in SEEDS if after[s][1] < before[s][1]]
    holds = lambda s, p: len(wk.ev.t3.hits(tuple(tuple(w) for w in p), rows[s]["faults"], 32))
    return {"seeds": list(SEEDS), "found_perfect": [s for s in SEEDS if rows[s]["perfect"]],
            "true_perfect": [s for s in SEEDS if rows[s]["true_perfect"]],
            "further": further, "fewer": fewer, "closer": [s for s in SEEDS if after[s][0] < before[s][0]],
            "under_line": [s for s in SEEDS if after[s][0] < LINE], "rule_holds": not further and not fewer,
            "core_hours": round(sum(r["seconds"] for r in rows.values()) / 3600, 3),
            "per_case": {str(s): {"source": wk.CASES[s], "pick": [rows[s]["pick"]["disagreement"],
                                                                   rows[s]["pick"]["faults_found"]],
                                  "before": before[s], "after": after[s], "perfect": len(rows[s]["perfect"]),
                                  "perfect_holds": [holds(s, p) for p in rows[s]["perfect"]],
                                  "true_perfect": rows[s]["true_perfect"],
                                  "duel": ({k: rows[s]["duel"][k] for k in ("winner", "asked", "correct")}
                                           if rows[s]["duel"] else None),
                                  "calls": rows[s]["calls"], "seconds": rows[s]["seconds"]} for s in SEEDS}}


if __name__ == "__main__":
    if "--summary" in sys.argv:
        OUT.mkdir(parents=True, exist_ok=True)
        result = summary(Path(sys.argv[sys.argv.index("--summary") + 1]))
        (OUT / f"{NAME}.json").write_text(json.dumps(result, indent=1) + "\n")
        print(json.dumps({key: v for key, v in result.items() if key != "per_case"}, indent=1))
    else:
        workers = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 1
        repair(Path(sys.argv[sys.argv.index("--repair") + 1]), workers)
