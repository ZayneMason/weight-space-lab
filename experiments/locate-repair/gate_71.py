"""Run #71's stage only where #65's repair misses one of its own labels (roadmap #118).

#117 found, after the run, that every case losing the line or a fault without #71's stage is one where #65's triple,
refitted to #65's own final labels (``rebuilt65``), misses at least one label. This tests that split as a gate on seeds
350 to 399, which nothing has been run on at H = 32:

1. #113's first part on every case (#65's stages, then #71's stage with #102's two-pass committee and #81's gated
   duel); ``rebuilt65`` is recorded there and needs only #65's output;
2. the adopted search on every case with #113's pick: #95's search, refit duel and line step, with #106's restarts
   (reusing the stock search's fits, #108) where a keep-two search leaves at most one perfect fit (#110) or a keep-one
   search finds none (#116);
3. on every case where ``rebuilt65`` fits every label and #113's pick is another candidate, the same search with
   ``repair65`` as the pick (#117).

The rule, fixed in #118 before running: adopt the gate (#71's stage only where #65's refit misses a label) if, on the
cases that fit, ``repair65`` ends under the line and exact on at least as many as #113's pipeline; otherwise #71's
stage runs on every case.

    python experiments/locate-repair/gate_71.py --output runs/w118 --part 0 --parts 4    # first part, 4 parts
    python experiments/locate-repair/gate_71.py --repair runs/w118 --workers 4           # both arms of the search
    python experiments/locate-repair/gate_71.py --summary runs/w118
"""

import json
from multiprocessing import Pool
from pathlib import Path
import sys
import time

import adopted_fresh as af  # H = 32, #113's first part
import fresh_end as fe

NAME = "gate-71"
SEEDS = tuple(range(350, 400))
OUT = af.tp.w.EVIDENCE / NAME
af.SEEDS, af.OUT, af.NAME = SEEDS, OUT, NAME  # af's functions read these at call time
af.k.SOURCES[300] = OUT  # labels are found by seed // 100 * 100
LINE = af.LINE
GATE = af.GATE


def first_row(folder, seed):
    return json.loads((folder / f"case-{seed}.json").read_text())


def fits_65(row):
    return row["candidates"]["rebuilt65"]["practice_accuracy"] == 1.0


def repair65(row):
    c = row["candidates"]["repair65"]
    return {"pick": "repair65", "winner": c["winner"], "edits": c["edits"], "disagreement": c["disagreement"],
            "faults_found": c["faults_found"]}


def job(args):
    """The adopted search (#110's gate and #116's flag, reusing fits) on one case with the given pick."""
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


def arms(folder):
    """(seed, pick, arm folder) for both arms; the repair65 arm only where it fits and is not already the pick."""
    jobs = []
    for s in SEEDS:
        row = first_row(folder, s)
        jobs.append((s, fe.pick_of(row), folder / "pipeline"))
        if fits_65(row) and fe.pick_of(row)["pick"] != "repair65":
            jobs.append((s, repair65(row), folder / "repair65"))
    return jobs


def repair(folder, workers):
    import reuse_fits as rf
    rs = rf.rs
    af.prepare(folder)  # copies the labels and first-part rows into the evidence
    for arm in ("pipeline", "repair65"):
        for sub in ("stock", "restart"):
            (folder / arm / sub).mkdir(parents=True, exist_ok=True)
    rs.k.SOURCES[300] = OUT
    rs.k.cr.install("columns")
    rs.k.br.install()
    rs.pfit.install()
    rs.pfit.fit = rf.cached
    fe.rd.run_seed = rs.duel
    jobs = [j for j in arms(folder) if not (j[2] / f"case-{j[0]}.counts.json").exists()]
    with Pool(workers) as pool:  # forked after the installs above
        for s, gated in pool.imap_unordered(job, jobs):
            print("done", s, "gated" if gated else "", time.strftime("%H:%M:%S"), flush=True)
    print("finished", flush=True)


def arm_row(folder, seed):
    counts = json.loads((folder / f"case-{seed}.counts.json").read_text())
    stock = json.loads((folder / "stock" / f"case-{seed}.repair.json").read_text())
    row = json.loads((folder / ("restart" if counts["gated"] else "stock") / f"case-{seed}.repair.json").read_text())
    return {"pick": [row["pick"]["disagreement"], row["pick"]["faults_found"]], "search": stock["search"],
            "perfect_stock": len(stock["perfect"]), "gated": counts["gated"], "result": row["every_winner"],
            "seconds": stock["seconds"] + (row["seconds"] if counts["gated"] else 0)}


def summary(folder):
    firsts = {s: first_row(folder, s) for s in SEEDS}
    fits = [s for s in SEEDS if fits_65(firsts[s])]
    pipe = {s: arm_row(folder / "pipeline", s) for s in SEEDS}
    r65 = {s: arm_row(folder / "repair65", s) if fe.pick_of(firsts[s])["pick"] != "repair65" else pipe[s]
           for s in fits}
    under = lambda rows, seeds: sum(1 for s in seeds if rows[s]["result"][0] < LINE)
    exact = lambda rows, seeds: sum(1 for s in seeds if rows[s]["result"][1] == 3)
    gated_res = {s: (r65[s] if s in fits else pipe[s])["result"] for s in SEEDS}
    hours = lambda xs: round(sum(xs) / 3600, 3)
    holds = under(r65, fits) >= under(pipe, fits) and exact(r65, fits) >= exact(pipe, fits)
    return {"seeds": list(SEEDS), "fits_65": fits, "misses_65": [s for s in SEEDS if s not in fits],
            "repair65_already_pick": [s for s in fits if fe.pick_of(firsts[s])["pick"] == "repair65"],
            "fits": {"pipeline": {"under_line": under(pipe, fits), "exact": exact(pipe, fits)},
                     "repair65": {"under_line": under(r65, fits), "exact": exact(r65, fits)}},
            "lost_line": [s for s in fits if r65[s]["result"][0] >= LINE > pipe[s]["result"][0]],
            "gained_line": [s for s in fits if r65[s]["result"][0] < LINE <= pipe[s]["result"][0]],
            "lost_exact": [s for s in fits if r65[s]["result"][1] < 3 == pipe[s]["result"][1]],
            "gained_exact": [s for s in fits if r65[s]["result"][1] == 3 > pipe[s]["result"][1]],
            "fewer_faults": [s for s in fits if r65[s]["result"][1] < pipe[s]["result"][1]],
            "rule_holds": holds,
            "all_50": {"pipeline": {"under_line": under(pipe, SEEDS), "exact": exact(pipe, SEEDS),
                                    "over_line": {str(s): pipe[s]["result"][0] for s in SEEDS
                                                  if pipe[s]["result"][0] >= LINE}},
                       "gated": {"under_line": sum(1 for s in SEEDS if gated_res[s][0] < LINE),
                                 "exact": sum(1 for s in SEEDS if gated_res[s][1] == 3)}},
            "pipeline_tally": fe.tally({s: tuple(pipe[s]["result"]) for s in SEEDS}),
            "core_hours": {"seconds_65": hours(f["seconds_65"] for f in firsts.values()),
                           "seconds_71": hours(f["seconds_71"] for f in firsts.values()),
                           "seconds_71_fits": hours(firsts[s]["seconds_71"] for s in fits),
                           "search_pipeline": hours(r["seconds"] for r in pipe.values()),
                           "search_pipeline_fits": hours(pipe[s]["seconds"] for s in fits),
                           "search_repair65_fits": hours(r65[s]["seconds"] for s in fits)},
            "per_case": {str(s): {"stages_run": firsts[s]["stages_run"], "fits_65": s in fits,
                                  "pick_113": fe.pick_of(firsts[s])["pick"], "pipeline": pipe[s],
                                  "repair65": r65.get(s)} for s in SEEDS}}


if __name__ == "__main__":
    if "--summary" in sys.argv:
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
        af.first(Path(sys.argv[i + 1]), part, parts)
