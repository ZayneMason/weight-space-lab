"""Run the keep-one search on #95's picks where the keep-two search fell short (roadmap #103).

#102 made case 281 exact without a better pick: its pick missed one of #65's final labels, so #95's order ran the
screened keep-one search instead of the keep-two search, and that found the true triple. In #95, 281's pick fit every
final label, so the keep-two search ran and its only perfect fit was the pick itself. This reruns the rest of #95's
order (search, refit duel and line step) on #95's own first parts and final labels for 281, and for 258 and 267, the
two cases every run leaves at two faults found, with one change: the screened keep-one search runs whatever the pick
misses. It also records, for each case, whether a true triple was in #95's keep-two list and how well the fitter fits
it on #95's labels.

The rule, fixed in #103 before running: if the keep-one search makes 281 exact on #95's pick, a later item tests
running both searches on every case where the pick is not exact.

    python experiments/locate-repair/keep_one_95.py --repair runs/w103 --workers 3
    python experiments/locate-repair/keep_one_95.py --summary runs/w103
"""

import json
from multiprocessing import Pool
from pathlib import Path
import shutil
import sys
import time

import width_32_screened as ws  # H = 32 and #94's screened keep-one search
import early_values as ev
import fresh_end as fe
import keep_one as k
import perfect_fit as pfit
import width_32 as w
from keep_two import triples as keep_two_triples
from wide_compare import EVIDENCE

RUN95 = EVIDENCE / "width-32-screened"
SEEDS = (258, 267, 281)
w.NAME = "keep-one-95"
w.OUT = EVIDENCE / w.NAME
w.SEEDS = SEEDS
k.SOURCES[200] = w.OUT
REAL_WRONG = k.wrong


def forced(case, edits, x, y):
    """Count the pick as wrong on at least one label, so ``fresh_end.repair`` runs the keep-one search."""
    return max(REAL_WRONG(case, edits, x, y), 1)


def prepare(folder):
    (w.OUT / "labels").mkdir(parents=True, exist_ok=True)
    folder.mkdir(parents=True, exist_ok=True)
    for s in SEEDS:
        shutil.copy(RUN95 / "labels" / f"case-{s}.npz", w.OUT / "labels" / f"case-{s}.npz")
        shutil.copy(RUN95 / "first-part" / f"case-{s}.json", folder / f"case-{s}.json")


def is_true(case, t):
    return len(ev.t3.hits(tuple(tuple(p) for p in t), case["faults"], case["width"])) == 3


def diagnose(seed):
    """Whether a true triple is in #95's keep-two list and the screened keep-one list, and the fit of each true one."""
    case, x, y = k.load(seed)
    pick = fe.pick_of(json.loads((RUN95 / "first-part" / f"case-{seed}.json").read_text()))
    two = [t for t in keep_two_triples(case, pick["winner"]) if is_true(case, t)]
    one = [t for t in ws.screened(case, pick["winner"]) if is_true(case, t)]
    fits = {}
    for t in two + [t for t in one if t not in two]:
        (acc, _), _ = k.wt.fit(case, x, y, t)
        fits[json.dumps([list(p) for p in t])] = float(acc)
    return {"pick_wrong_95": REAL_WRONG(case, pick["edits"], x, y), "labels": int(len(y)),
            "true_in_keep_two": [[list(p) for p in t] for t in two],
            "true_in_screened_keep_one": [[list(p) for p in t] for t in one], "true_fit_accuracy": fits}


def job(args):
    seed = fe.repair(args)
    return seed, diagnose(seed)


def summary(folder):
    rows95 = {r["seed"]: r for r in json.loads((RUN95 / "width-32-screened.json").read_text())}
    diag = json.loads((w.OUT / "diagnose.json").read_text())
    per_case = {}
    for s in SEEDS:
        row = json.loads((folder / f"case-{s}.repair.json").read_text())
        shutil.copy(folder / f"case-{s}.repair.json", w.OUT / f"case-{s}.repair.json")
        per_case[str(s)] = {"result_95": rows95[s]["every_winner"], "search_95": rows95[s]["search"],
                            "perfect_95": rows95[s]["perfect"], "pick": [row["pick"]["disagreement"],
                                                                         row["pick"]["faults_found"]],
                            "searched": row["searched"], "perfect": row["perfect"],
                            "true_perfect": row["true_perfect"],
                            "duel_winner": row["duel"]["winner"] if row["duel"] else None,
                            "duel_asked": row["duel"]["asked"] if row["duel"] else 0,
                            "result": row["every_winner"], "exact": row["every_winner"][1] == 3,
                            "seconds": row["seconds"], **diag[str(s)]}
    return {"seeds": list(SEEDS), "per_case": per_case,
            "exact": sorted(s for s in SEEDS if per_case[str(s)]["exact"]),
            "rule_holds": per_case["281"]["exact"],
            "core_hours": round(sum(v["seconds"] for v in per_case.values()) / 3600, 3)}


if __name__ == "__main__":
    if "--summary" in sys.argv:
        result = summary(Path(sys.argv[sys.argv.index("--summary") + 1]))
        (w.OUT / "summary.json").write_text(json.dumps(result, indent=1) + "\n")
        print(json.dumps(result, indent=1))
    else:
        folder = Path(sys.argv[sys.argv.index("--repair") + 1])
        workers = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 1
        prepare(folder)
        k.cr.install("columns")
        k.br.install()
        pfit.install()
        k.wrong = forced
        jobs = [(s, fe.pick_of(json.loads((folder / f"case-{s}.json").read_text())), folder) for s in SEEDS]
        out = {}
        with Pool(workers) as pool:  # forked after the installs above
            for s, d in pool.imap_unordered(job, jobs):
                out[str(s)] = d
                print("done", s, time.strftime("%H:%M:%S"), flush=True)
        (w.OUT / "diagnose.json").write_text(json.dumps({s: out[s] for s in sorted(out)}, indent=1) + "\n")
        print("finished", flush=True)
