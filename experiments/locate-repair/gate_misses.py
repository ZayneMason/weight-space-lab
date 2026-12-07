"""Run #71's stage on the cases the gate let through in #119 (roadmap #120).

In #119 the gated width-32 pipeline ended under the line on 47 of 50 fresh cases (seeds 400 to 449), and two of the
three losses (433 and 449) are among the 23 where #65's triple, refitted to its own final labels, fits every label, so
#71's stage did not run. This runs #113's pipeline on those 23, resuming from #119's saved rows:

1. #71's stage (``saved_65.run_seed``, with #102's two-pass committee) and #81's gated pick;
2. the adopted search (#118's job: #95's search, refit duel and line step, with #106's restarts where #110's gate or
   #116's flag fires, reusing fits) with that pick, where it is not ``repair65``; where it is, #119's search stands.

The 27 cases that miss already ran #113's pipeline in #119 and keep their results.

The rule, fixed in #120 before running: if #113's pipeline ends under the line on at least 48 of the 50, it stays the
width-32 default and a narrower gate is tested only on fresh seeds; otherwise neither pipeline meets the 48 here, and
#121 compares the two pipelines' tallies over all 100 fresh cases before choosing between them.

    python experiments/locate-repair/gate_misses.py --output runs/w119 --part 0 --parts 4    # #71's stage, 4 parts
    python experiments/locate-repair/gate_misses.py --repair runs/w119 --workers 4
    python experiments/locate-repair/gate_misses.py --summary runs/w119
"""

import json
from multiprocessing import Pool
from pathlib import Path
import sys
import time

import gated_pipeline as gp  # H = 32, seeds 400 to 449, labels in #119's evidence
import gate_71 as g
import early_values as ev
import fresh_end as fe
import saved_65 as s65

NAME = "gate-misses"
OUT = gp.af.tp.w.EVIDENCE / NAME
LINE = gp.LINE
SEARCH = "search71"


def fit_seeds():
    return json.loads((gp.OUT / "gated-pipeline.json").read_text())["fits_65"]


def first(folder, part, parts):
    gp.af.k.cr.install("columns")
    gp.af.k.br.install()  # #102's two-pass committee
    ev.SAVE_EDITS = True
    for seed in fit_seeds()[part::parts]:
        start = time.time()
        s65.run_seed(seed, folder)  # resumes #65's stages from #119's saved rows
        print("done", seed, round(time.time() - start), time.strftime("%H:%M:%S"), flush=True)
    print("finished", flush=True)


def full_row(folder, seed):
    return json.loads((folder / f"case-{seed}.json").read_text())


def repair(folder, workers):
    import reuse_fits as rf
    rs = rf.rs
    for sub in ("stock", "restart"):
        (folder / SEARCH / sub).mkdir(parents=True, exist_ok=True)
    rs.k.SOURCES[400] = gp.OUT
    rs.k.cr.install("columns")
    rs.k.br.install()
    rs.pfit.install()
    rs.pfit.fit = rf.cached
    fe.rd.run_seed = rs.duel
    jobs = []
    for s in fit_seeds():
        pick = fe.pick_of(full_row(folder, s))
        if pick["pick"] != "repair65" and not (folder / SEARCH / f"case-{s}.counts.json").exists():
            jobs.append((s, pick, folder / SEARCH))
    with Pool(workers) as pool:  # forked after the installs above
        for s, gated in pool.imap_unordered(g.job, jobs):
            print("done", s, "gated" if gated else "", time.strftime("%H:%M:%S"), flush=True)
    print("finished", flush=True)


def summary(folder):
    gated = json.loads((gp.OUT / "gated-pipeline.json").read_text())
    fits = gated["fits_65"]
    full = {s: full_row(folder, s) for s in fits}
    picks = {s: fe.pick_of(full[s]) for s in fits}
    old = {s: gated["per_case"][str(s)]["search"] for s in fits}
    new = {s: old[s] if picks[s]["pick"] == "repair65" else g.arm_row(folder / SEARCH, s) for s in fits}
    res_old = {s: tuple(old[s]["result"]) for s in fits}
    res_new = {s: tuple(new[s]["result"]) for s in fits}
    under = lambda res: sum(1 for s in fits if res[s][0] < LINE)
    exact = lambda res: sum(1 for s in fits if res[s][1] == 3)
    misses_under = gated["by_gate"]["misses"]["under_line"]
    misses_exact = gated["by_gate"]["misses"]["exact"]
    total = misses_under + under(res_new)
    hours = lambda xs: round(sum(xs) / 3600, 3)
    # after the fact, not part of the rule: #71's stage also where #65's stages ran three stages
    three = [s for s in fits if full[s]["stages_run"] == 3]
    res_narrow = {s: res_new[s] if s in three else res_old[s] for s in fits}
    swapped = [s for s in fits if picks[s]["pick"] != "repair65"]
    core = gated["core_hours"]
    pipeline_hours = round(core["seconds_65"] + core["seconds_71"] + core["search"]
                           + hours(full[s]["seconds_71"] for s in fits)
                           + hours(new[s]["seconds"] for s in swapped) - hours(old[s]["seconds"] for s in swapped), 3)
    narrow_hours = round(core["total"] + hours(full[s]["seconds_71"] for s in three)
                         + hours(new[s]["seconds"] for s in three if s in swapped)
                         - hours(old[s]["seconds"] for s in three if s in swapped), 3)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "first-part").mkdir(exist_ok=True)
    for s in fits:
        row = {key: v for key, v in full[s].items() if key != "candidates"}
        row["candidates"] = {n: {key: v for key, v in c.items() if key != "edits"}
                             for n, c in full[s]["candidates"].items()}
        (OUT / "first-part" / f"case-{s}.json").write_text(json.dumps(row) + "\n")
    return {"seeds": fits,
            "fits": {"repair65": {"under_line": under(res_old), "exact": exact(res_old)},
                     "pipeline": {"under_line": under(res_new), "exact": exact(res_new)}},
            "all_50": {"gated": {"under_line": gated["under_line"], "exact": gated["exact"]},
                       "pipeline": {"under_line": total, "exact": misses_exact + exact(res_new)}},
            "rule_holds": total >= 48,
            "picks": {n: sum(1 for p in picks.values() if p["pick"] == n)
                      for n in sorted({p["pick"] for p in picks.values()})},
            "pick_tally": fe.tally({s: (picks[s]["disagreement"], picks[s]["faults_found"]) for s in fits}),
            "lost_line": [s for s in fits if res_new[s][0] >= LINE > res_old[s][0]],
            "gained_line": [s for s in fits if res_new[s][0] < LINE <= res_old[s][0]],
            "lost_exact": [s for s in fits if res_new[s][1] < 3 == res_old[s][1]],
            "gained_exact": [s for s in fits if res_new[s][1] == 3 > res_old[s][1]],
            "over_line": {str(s): res_new[s][0] for s in fits if res_new[s][0] >= LINE},
            "three_stage": three,
            "narrower_after_the_fact": {"under_line": misses_under + under(res_narrow),
                                        "exact": misses_exact + exact(res_narrow)},
            "core_hours_all_50": {"gated": core["total"], "pipeline": pipeline_hours, "narrower": narrow_hours},
            "core_hours": {"seconds_71": hours(full[s]["seconds_71"] for s in fits),
                           "search": hours(new[s]["seconds"] for s in fits if picks[s]["pick"] != "repair65"),
                           "search_repair65": hours(old[s]["seconds"] for s in fits)},
            "per_case": {str(s): {"stages_run": full[s]["stages_run"], "pick": picks[s]["pick"],
                                  "pick_result": [picks[s]["disagreement"], picks[s]["faults_found"]],
                                  "repair65": old[s], "pipeline": new[s], "seconds_71": full[s]["seconds_71"]}
                         for s in fits}}


if __name__ == "__main__":
    if "--summary" in sys.argv:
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
