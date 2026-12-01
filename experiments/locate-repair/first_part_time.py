"""Find where the first part's hours go at width 32 (roadmap #96), timing pass.

In #95 the first part took 95.0 of 104.2 core-hours, 66.5 of them on the 16 cases that run three of #65's stages:
their third stage (median 73.5 minutes) and their #71 stage (median 87.5 minutes, up to 4.5 hours). #65's stages
already record their own seconds. This replays #71's stage on chosen #95 cases from copies of their saved #65 stages
(so #65 does not rerun) with every step of ``saved_65.run_seed`` timed, and checks the replay rebuilds #95's
candidates exactly.

Each top-level step's time is exclusive (a step called inside another is counted in the outer one); a few inner
functions are also timed inclusively wherever they are called.

    python experiments/locate-repair/first_part_time.py --output runs/w96 --only 284 291 277 255 --workers 4
    python experiments/locate-repair/first_part_time.py --score runs/w96
"""

import argparse
from collections import defaultdict
import functools
import json
from multiprocessing import Pool
from pathlib import Path
import shutil
import time

import width_32_screened  # noqa: F401  (H = 32, #95's seeds and labels)
import early_values as ev
import keep_one as k
import pick_fixes as pf
import saved_65
import tied_labels
import width_32 as w
from wide_compare import EVIDENCE

OUT = EVIDENCE / "first-part-time"
RUN95 = Path("/home/claude/runs/w95")  # #95's saved stages (not committed: 1 to 3 MB a case)
FIRST95 = EVIDENCE / "width-32-screened" / "first-part"
TOP = [(tied_labels, "run_case"), (pf, "pick"), (pf, "restarts"), (pf, "boundary"), (pf, "bigger"), (pf.wt, "fit"),
       (pf, "final_edits"), (ev.aq, "disagreement"), (pf, "choosers"), (saved_65, "with_65"), (saved_65, "duel"),
       (saved_65, "final_65")]
INNER = [(ev.tc, "committee"), (ev.tc.sc, "ranked_pairs"), (ev.tc.js, "joint_scores"), (ev.tc.t3, "fit_triple"),
         (k.br, "batch_refine"), (ev.tc.t3, "triples_from")]
CLOCK = {"top": defaultdict(float), "calls": defaultdict(int), "inner": defaultdict(float)}
DEPTH = [0]


def timed(owner, name, top):
    f = getattr(owner, name)

    @functools.wraps(f)
    def g(*a, **kw):
        start = time.perf_counter()
        DEPTH[0] += top
        try:
            return f(*a, **kw)
        finally:
            DEPTH[0] -= top
            spent = time.perf_counter() - start
            if not top:
                CLOCK["inner"][name] += spent
            elif DEPTH[0] == 0:
                CLOCK["top"][name] += spent
                CLOCK["calls"][name] += 1
    setattr(owner, name, g)


def install():
    for owner, name in TOP:
        if hasattr(owner, name):
            timed(owner, name, 1)
    for owner, name in INNER:
        timed(owner, name, 0)


def replay(args):
    seed, out = args
    path = out / f"case-{seed}.time.json"
    if path.exists():
        return seed
    folder = out / "stages"
    folder.mkdir(parents=True, exist_ok=True)
    for f in RUN95.glob(f"case-{seed}.stage*"):
        shutil.copy(f, folder / f.name)
    (folder / f"case-{seed}.json").unlink(missing_ok=True)
    for c in CLOCK.values():
        c.clear()
    start = time.perf_counter()
    saved_65.run_seed(seed, folder)
    wall = time.perf_counter() - start
    new = json.loads((folder / f"case-{seed}.json").read_text())
    old = json.loads((FIRST95 / f"case-{seed}.json").read_text())
    same = {n: new["candidates"][n]["edits"] == old["candidates"][n]["edits"] for n in old["candidates"]}
    path.write_text(json.dumps({
        "seed": seed, "stages_run": new["stages_run"], "seconds_71": new["seconds_71"], "seconds_71_in_95": old["seconds_71"],
        "wall": round(wall, 1), "steps": {n: round(v, 1) for n, v in CLOCK["top"].items()}, "calls": dict(CLOCK["calls"]),
        "inner": {n: round(v, 1) for n, v in CLOCK["inner"].items()}, "same_candidates": same,
        "same_picks": new["without"]["pick"] == old["without"]["pick"]}) + "\n")
    return seed


def score(folder):
    rows = {int(p.name.split("-")[1].split(".")[0]): json.loads(p.read_text()) for p in folder.glob("case-*.time.json")}
    steps = defaultdict(float)
    for r in rows.values():
        for n, v in r["steps"].items():
            steps[n] += v
    total = sum(r["seconds_71"] for r in rows.values())
    return {"seeds": sorted(rows), "seconds_71": round(total, 1),
            "share": {n: round(v / total, 3) for n, v in sorted(steps.items(), key=lambda kv: -kv[1])},
            "committee_share": round(sum(r["inner"]["committee"] for r in rows.values()) / total, 3),
            "all_same_candidates": all(all(r["same_candidates"].values()) for r in rows.values()),
            "per_case": {str(s): rows[s] for s in sorted(rows)}}


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--output", type=Path)
    p.add_argument("--only", type=int, nargs="*")
    p.add_argument("--workers", type=int, default=1)
    p.add_argument("--score", type=Path)
    a = p.parse_args()
    if a.score:
        result = score(a.score)
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / "time.json").write_text(json.dumps(result, indent=1) + "\n")
        print(json.dumps({key: v for key, v in result.items() if key != "per_case"}, indent=1))
        return
    k.cr.install("columns")
    k.br.install()
    ev.SAVE_EDITS = True
    install()
    a.output.mkdir(parents=True, exist_ok=True)
    with Pool(a.workers) as pool:  # forked after the installs above
        for s in pool.imap_unordered(replay, [(s, a.output) for s in a.only]):
            print("done", s, time.strftime("%H:%M:%S"), flush=True)
    print("finished", flush=True)


if __name__ == "__main__":
    main()
