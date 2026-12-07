"""Run the gated width-32 pipeline end to end on fresh seeds, with the refit as its own step (roadmap #119).

#118 adopted a gate for #71's stage on seeds 350 to 399: run the stage only where #65's triple, refitted to #65's own
final labels (``rebuilt65``), misses a label. There the refit ran inside #71's stage, which ran on every case, so its
own cost was not measured. This runs the gated pipeline as it would be used, on seeds 400 to 449, which nothing has
been run on at H = 32:

1. #65's stages (with #102's two-pass committee, saving the network #65 ends with);
2. the refit of #65's triple to its final labels, timed on its own;
3. where the refit misses a label: #71's stage and #81's gated pick (#113's first part); where it fits every label:
   #65's saved repair (``repair65``) is the pick and #71's stage does not run;
4. the adopted search on every case: #95's search, refit duel and line step, with #106's restarts (reusing the stock
   search's fits, #108) where a keep-two search leaves at most one perfect fit (#110) or a keep-one search finds none
   (#116).

The rule, fixed in #119 before running: keep the gated pipeline as the width-32 default if at least 48 of the 50 end
under the line; otherwise return to #71's stage on every case and look for the cases the gate let through.

    python experiments/locate-repair/gated_pipeline.py --output runs/w119 --part 0 --parts 4   # first part, 4 parts
    python experiments/locate-repair/gated_pipeline.py --repair runs/w119 --workers 4          # the search
    python experiments/locate-repair/gated_pipeline.py --summary runs/w119

On a case that misses, #71's stage (``saved_65.run_seed``) refits #65's triple again to record ``rebuilt65``, so its
recorded seconds include a second refit.
"""

import json
from multiprocessing import Pool
from pathlib import Path
import shutil
import sys
import time

import gate_71 as g  # H = 32; #118's search job (#110's gate and #116's flag, reusing fits)
import adopted_fresh as af
import early_values as ev
import fresh_end as fe
import fresh_line as fl
import saved_65 as s65

NAME = "gated-pipeline"
SEEDS = tuple(range(400, 450))
OUT = af.tp.w.EVIDENCE / NAME
af.SEEDS, af.OUT, af.NAME = SEEDS, OUT, NAME
af.k.SOURCES[400] = OUT  # labels are found by seed // 100 * 100; 400 would be an earlier width-16 run's
LINE = af.LINE


def first_case(seed, out):
    """#65's stages, the timed refit, then #71's stage only where the refit misses a label."""
    path = out / f"case-{seed}.gate.json"
    if path.exists():
        return
    case = ev.rs.resize(ev.t3.corrupt(16, seed))
    r65 = ev.two_step(case, 2, saved=lambda k: out / f"case-{seed}.stage{k}.json", middle=True, extra=True)
    x0, y0 = fl.final_labels(case, out, seed, r65["stages_run"])
    saved, recorded, found_65, t65 = s65.final_65(r65)
    clock = time.perf_counter()
    f = s65.pf.wt.fit(case, x0, y0, t65)
    seconds_refit = round(time.perf_counter() - clock, 1)
    fits = bool(f[0][0] == 1.0)
    row = {"seed": seed, "stages_run": r65["stages_run"], "seconds_65": r65["seconds"], "fits_65": fits,
           "refit": {"practice_accuracy": float(f[0][0]), "seconds": seconds_refit}}
    if fits:
        probe = ev.bs.make_probe(case, ev.bs.PROBE)
        row["pick"] = {"pick": "repair65", "winner": [list(e) for e in t65], "edits": saved,
                       "disagreement": ev.aq.disagreement(case, s65.as_edits(saved), probe), "faults_found": found_65,
                       "recorded_disagreement": recorded}
        row["seconds_71"] = 0.0
    else:
        s65.run_seed(seed, out)  # #71's stage; resumes #65's stages from their saved rows
        full = json.loads((out / f"case-{seed}.json").read_text())
        row["pick"] = fe.pick_of(full)
        row["seconds_71"] = full["seconds_71"]
        row["seconds_65_in_71"] = full["seconds_65"]
    path.write_text(json.dumps(row) + "\n")


def first(folder, part, parts):
    af.k.cr.install("columns")
    af.k.br.install()  # puts #102's two-pass committee in place
    ev.SAVE_EDITS = True
    folder.mkdir(parents=True, exist_ok=True)
    for seed in SEEDS[part::parts]:
        start = time.time()
        first_case(seed, folder)
        print("done", seed, round(time.time() - start), time.strftime("%H:%M:%S"), flush=True)
    print("finished", flush=True)


def gate_row(folder, seed):
    return json.loads((folder / f"case-{seed}.gate.json").read_text())


def prepare(folder):
    """Copy the final labels and the first-part rows into the evidence; the search reads labels from there."""
    for sub in ("labels", "first-part"):
        (OUT / sub).mkdir(parents=True, exist_ok=True)
    for sub in ("stock", "restart"):
        (folder / "search" / sub).mkdir(parents=True, exist_ok=True)
    for s in SEEDS:
        row = gate_row(folder, s)
        shutil.copy(folder / f"case-{s}.stage{row['stages_run'] - 1}.npz", OUT / "labels" / f"case-{s}.npz")
        out = {key: v for key, v in row.items() if key != "pick"}
        out["pick"] = {key: v for key, v in row["pick"].items() if key != "edits"}
        (OUT / "first-part" / f"case-{s}.json").write_text(json.dumps(out) + "\n")


def repair(folder, workers):
    import reuse_fits as rf
    rs = rf.rs
    prepare(folder)
    rs.k.SOURCES[400] = OUT
    rs.k.cr.install("columns")
    rs.k.br.install()
    rs.pfit.install()
    rs.pfit.fit = rf.cached
    fe.rd.run_seed = rs.duel
    jobs = [(s, gate_row(folder, s)["pick"], folder / "search") for s in SEEDS
            if not (folder / "search" / f"case-{s}.counts.json").exists()]
    with Pool(workers) as pool:  # forked after the installs above
        for s, gated in pool.imap_unordered(g.job, jobs):
            print("done", s, "gated" if gated else "", time.strftime("%H:%M:%S"), flush=True)
    print("finished", flush=True)


def summary(folder):
    rows = {s: gate_row(folder, s) for s in SEEDS}
    arm = {s: g.arm_row(folder / "search", s) for s in SEEDS}
    res = {s: tuple(arm[s]["result"]) for s in SEEDS}
    fits = [s for s in SEEDS if rows[s]["fits_65"]]
    hours = lambda xs: round(sum(xs) / 3600, 3)
    under = sum(1 for s in SEEDS if res[s][0] < LINE)
    split = lambda seeds: {"under_line": sum(1 for s in seeds if res[s][0] < LINE),
                           "exact": sum(1 for s in seeds if res[s][1] == 3)}
    core = {"seconds_65": hours(r["seconds_65"] for r in rows.values()),
            "refit": hours(r["refit"]["seconds"] for r in rows.values()),
            "seconds_71": hours(r["seconds_71"] for r in rows.values()),
            "search": hours(a["seconds"] for a in arm.values())}
    core["total"] = round(sum(core.values()), 3)
    return {"seeds": list(SEEDS), "fits_65": fits, "misses_65": [s for s in SEEDS if s not in fits],
            "under_line": under, "exact": sum(1 for s in SEEDS if res[s][1] == 3),
            "over_line": {str(s): res[s][0] for s in SEEDS if res[s][0] >= LINE}, "rule_holds": under >= 48,
            "by_gate": {"fits": split(fits), "misses": split([s for s in SEEDS if s not in fits])},
            "pick": fe.tally({s: (rows[s]["pick"]["disagreement"], rows[s]["pick"]["faults_found"]) for s in SEEDS}),
            "result": fe.tally(res), "picks": {n: sum(1 for r in rows.values() if r["pick"]["pick"] == n)
                                               for n in sorted({r["pick"]["pick"] for r in rows.values()})},
            "gated_searches": sorted(s for s in SEEDS if arm[s]["gated"]),
            "three_stage": sorted(s for s in SEEDS if rows[s]["stages_run"] == 3),
            "refit_seconds_max": max(r["refit"]["seconds"] for r in rows.values()),
            "core_hours": core,
            "per_case": {str(s): {"stages_run": rows[s]["stages_run"], "fits_65": rows[s]["fits_65"],
                                  "refit": rows[s]["refit"], "pick": rows[s]["pick"]["pick"],
                                  "seconds_65": rows[s]["seconds_65"], "seconds_71": rows[s]["seconds_71"],
                                  "search": arm[s]} for s in SEEDS}}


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
        first(Path(sys.argv[i + 1]), part, parts)
