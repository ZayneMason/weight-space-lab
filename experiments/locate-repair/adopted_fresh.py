"""Run the adopted width-32 repair on 50 fresh seeds (roadmap #113).

Two changes were adopted on the width-32 cases they were chosen on: #102's two-pass committee at 10,000 triples in
every committee build of the first part (chosen on #95's 16 three-stage cases), and #110's narrow gate in the search,
which restarts the fitter from its grid's 20 best points, reusing the stock search's fits (#108), only where a keep-two
search leaves at most one perfect fit (chosen on #95's and #109's 100 cases). This runs the whole repair with both on
seeds 300 to 349, which nothing has been run on at H = 32:

1. #102's first part (#65's stages and #71's stage with the two-pass committee, #81's gated duel);
2. #95's search (screened keep-one search where the pick misses a final label, keep-two search elsewhere), refit duel
   and line step, caching every search fit;
3. where the search is keep-two and leaves at most one perfect fit, #108's restarted search with reuse, duel and line
   step again.

The rule, fixed in #113 before running: keep both changes if at least 48 of the 50 end under the line; otherwise a
later item reruns the failing cases with #95's first part and stock search to find which change is at fault.

    python experiments/locate-repair/adopted_fresh.py --output runs/w113 --part 0 --parts 4    # first part, 4 parts
    python experiments/locate-repair/adopted_fresh.py --repair runs/w113 --workers 4           # search to line step
    python experiments/locate-repair/adopted_fresh.py --summary runs/w113
    python experiments/locate-repair/adopted_fresh.py --ranks runs/w113    # true triple's screen rank, no-fit cases

``--ranks`` reruns #94's coarse screen on each keep-one case whose search found no perfect fit and writes where the
true triple ranks among every keep-one triple (the search refits the best 2,000).
"""

import json
from multiprocessing import Pool
from pathlib import Path
import shutil
import sys
import time

import two_pass_repair as tp  # H = 32, #94's screened keep-one search, the two-pass committee
import early_values as ev
import fresh_end as fe
import keep_one as k

tp.KEEP = 10000  # #102's cut
GATE = 1
SEEDS = tuple(range(300, 350))
NAME = "adopted-fresh"
OUT = tp.w.EVIDENCE / NAME
k.SOURCES[300] = OUT  # labels are found by seed // 100 * 100; 300 would be an earlier width-16 run's
LINE = k.LINE


def first(folder, part, parts):
    k.cr.install("columns")
    k.br.install()  # puts #102's two-pass committee in place
    ev.SAVE_EDITS = True
    folder.mkdir(parents=True, exist_ok=True)
    for seed in SEEDS[part::parts]:
        if (folder / f"case-{seed}.json").exists():
            continue
        start = time.time()
        fe.first_part(seed, folder)
        print("done", seed, round(time.time() - start), time.strftime("%H:%M:%S"), flush=True)
    print("finished", flush=True)


def prepare(folder):
    (OUT / "labels").mkdir(parents=True, exist_ok=True)
    (OUT / "first-part").mkdir(parents=True, exist_ok=True)
    for sub in ("stock", "restart"):
        (folder / sub).mkdir(parents=True, exist_ok=True)
    for s in SEEDS:
        row = json.loads((folder / f"case-{s}.json").read_text())
        shutil.copy(folder / f"case-{s}.stage{row['stages_run'] - 1}.npz", OUT / "labels" / f"case-{s}.npz")
        shutil.copy(folder / f"case-{s}.json", OUT / "first-part" / f"case-{s}.json")
        for sub in ("stock", "restart"):
            shutil.copy(folder / f"case-{s}.json", folder / sub / f"case-{s}.json")


def job(args):
    import reuse_fits as rf
    rs = rf.rs
    seed, pick, folder = args
    rf.CACHE.clear()
    for key in rf.COUNTS:
        rf.COUNTS[key] = 0
    rf.STAGE["name"] = "stock"
    rs.k.wt.fit = rf.stock_fit
    fe.repair((seed, pick, folder / "stock"))
    stock = json.loads((folder / "stock" / f"case-{seed}.repair.json").read_text())
    gated = stock["search"] == "keep-two" and len(stock["perfect"]) <= GATE  # #110's narrow gate
    if gated:
        rf.STAGE["name"] = "restart"
        rs.k.wt.fit = rs.fit
        for key in rs.CALLS:
            rs.CALLS[key] = 0
        fe.repair((seed, pick, folder / "restart"))
    (folder / f"case-{seed}.counts.json").write_text(json.dumps(
        {"gated": gated, "cache": rf.COUNTS, "calls": rs.CALLS if gated else None}) + "\n")
    return seed, gated


def repair(folder, workers):
    import reuse_fits as rf
    rs = rf.rs
    rs.k.SOURCES[300] = OUT
    prepare(folder)
    rs.k.cr.install("columns")
    rs.k.br.install()
    rs.pfit.install()
    rs.pfit.fit = rf.cached
    fe.rd.run_seed = rs.duel
    jobs = [(s, fe.pick_of(json.loads((folder / "stock" / f"case-{s}.json").read_text())), folder) for s in SEEDS
            if not (folder / f"case-{s}.counts.json").exists()]
    with Pool(workers) as pool:  # forked after the installs above
        for s, gated in pool.imap_unordered(job, jobs):
            print("done", s, "gated" if gated else "", time.strftime("%H:%M:%S"), flush=True)
    print("finished", flush=True)


def summary(folder):
    firsts, stock, restart, counts = {}, {}, {}, {}
    for s in SEEDS:
        firsts[s] = json.loads((folder / f"case-{s}.json").read_text())
        stock[s] = json.loads((folder / "stock" / f"case-{s}.repair.json").read_text())
        counts[s] = json.loads((folder / f"case-{s}.counts.json").read_text())
        if counts[s]["gated"]:
            restart[s] = json.loads((folder / "restart" / f"case-{s}.repair.json").read_text())
    gated = sorted(restart)
    chosen = {s: restart.get(s, stock[s]) for s in SEEDS}
    res_stock = {s: tuple(stock[s]["every_winner"]) for s in SEEDS}
    res = {s: tuple(chosen[s]["every_winner"]) for s in SEEDS}
    picks = {s: (stock[s]["pick"]["disagreement"], stock[s]["pick"]["faults_found"]) for s in SEEDS}
    hours = lambda rows, key: round(sum(r[key] for r in rows) / 3600, 3)
    first_hours = round(sum(f["seconds_65"] + f["seconds_71"] for f in firsts.values()) / 3600, 3)
    duel = lambda row: row["duel"]["asked"] if row["duel"] else 0
    tally = fe.tally(res)
    (OUT / "counts").mkdir(parents=True, exist_ok=True)
    for s in SEEDS:
        shutil.copy(folder / f"case-{s}.counts.json", OUT / "counts" / f"case-{s}.json")
    under = sum(1 for s in SEEDS if res[s][0] < LINE)
    return {"seeds": list(SEEDS), "keep": tp.KEEP, "gate": GATE, "gated": gated,
            "pick": fe.tally(picks), "result_stock": fe.tally(res_stock), "result": tally,
            "under_line": under, "exact": sum(1 for s in SEEDS if res[s][1] == 3),
            "over_line": {str(s): res[s][0] for s in SEEDS if res[s][0] >= LINE},
            "result_vs_stock": fe.moves(list(SEEDS), res_stock, res), "rule_holds": under >= 48,
            "keep_one": sorted(s for s in SEEDS if stock[s]["search"] == "keep-one"),
            "three_stage": sorted(s for s in SEEDS if firsts[s]["stages_run"] == 3),
            "pick_holds": {str(h): sum(1 for s in SEEDS if picks[s][1] == h) for h in range(4)},
            "true_perfect": sorted(s for s in SEEDS if chosen[s]["true_perfect"]),
            "duel_labels_stock": sum(duel(stock[s]) for s in SEEDS), "duel_labels": sum(duel(chosen[s]) for s in SEEDS),
            "core_hours": {"first_part": first_hours, "stock_search": hours(stock.values(), "search_seconds"),
                           "restart_search": hours(restart.values(), "search_seconds"),
                           "stock_pipeline": hours(stock.values(), "seconds"),
                           "restart_pipeline": hours(restart.values(), "seconds")},
            "per_case": {str(s): {"stages_run": firsts[s]["stages_run"], "pick": picks[s], "search": stock[s]["search"],
                                  "perfect_stock": len(stock[s]["perfect"]), "result_stock": res_stock[s],
                                  "result": res[s],
                                  "first_part_seconds": firsts[s]["seconds_65"] + firsts[s]["seconds_71"],
                                  **counts[s]} for s in SEEDS}}


def ranks(folder):
    import width_32_screened as ws
    ws.k.SOURCES[300] = OUT
    no_fit = [s for s in SEEDS if (lambda r: r["search"] == "keep-one" and not r["perfect"])(
        json.loads((folder / "stock" / f"case-{s}.repair.json").read_text()))]
    result = {str(s): ws.rank((s, folder))[1] for s in no_fit}
    (OUT / "screen.json").write_text(json.dumps(result, indent=1) + "\n")
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    if "--ranks" in sys.argv:
        ranks(Path(sys.argv[sys.argv.index("--ranks") + 1]))
    elif "--summary" in sys.argv:
        OUT.mkdir(parents=True, exist_ok=True)
        result = summary(Path(sys.argv[sys.argv.index("--summary") + 1]))
        (OUT / f"{NAME}.json").write_text(json.dumps(result, indent=1) + "\n")
        print(json.dumps({key: v for key, v in result.items() if key not in ("per_case", "seeds")}, indent=1))
    elif "--repair" in sys.argv:
        workers = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 1
        repair(Path(sys.argv[sys.argv.index("--repair") + 1]), workers)
    else:
        i = sys.argv.index("--output")
        part = int(sys.argv[sys.argv.index("--part") + 1]) if "--part" in sys.argv else 0
        parts = int(sys.argv[sys.argv.index("--parts") + 1]) if "--parts" in sys.argv else 1
        first(Path(sys.argv[i + 1]), part, parts)
