"""Raise the nudge limit where a true triple fits a few labels short (roadmap #104).

#103 found that case 281's true triple is in both of #95's search lists but that the fitter gets 12 of #95's 1,096
final labels wrong on it, though the broken weights' original values get every label right. #85's nudge step, the
fitter's last step, only runs on a fit that misses 1 to ``NEAR`` (3) labels. This refits, on each of #95's 50 cases'
final labels, every true triple in the list that case's search draws from (keep-one where the pick misses a label,
keep-two elsewhere), counts the fits that miss 1 to ``RAISED`` (30) labels, and nudges each with the limit raised.

The rule, fixed in #104 before running: if the raised limit fits 281's true triple perfectly, a later item reruns
#95's search with that limit on every case where it changes a true triple's fit, and adopts it only if no case leaves
the line and no exact is lost.

    python experiments/locate-repair/nudge_limit.py --run --workers 4
    python experiments/locate-repair/nudge_limit.py --values 281     # the fit against the original values
"""

import json
from multiprocessing import Pool
import sys
import time

import width_32_screened as ws  # H = 32
import early_values as ev
import fresh_end as fe
import keep_one as k
import perfect_fit as pfit
from keep_two import triples as keep_two_triples
from wide_compare import EVIDENCE

RUN95 = EVIDENCE / "width-32-screened"
OUT = EVIDENCE / "nudge-limit"
SEEDS = tuple(range(250, 300))
RAISED = 30
k.SOURCES[200] = RUN95


def is_true(case, t):
    return len(ev.t3.hits(tuple(tuple(p) for p in t), case["faults"], case["width"])) == 3


def run_seed(seed):
    start = time.perf_counter()
    case, x, y = k.load(seed)
    pick = fe.pick_of(json.loads((RUN95 / "first-part" / f"case-{seed}.json").read_text()))
    missed_pick = k.wrong(case, pick["edits"], x, y)
    search = "keep-one" if missed_pick else "keep-two"
    listed = k.triples(case, pick["winner"]) if missed_pick else keep_two_triples(case, pick["winner"])
    fits = []
    for t in (t for t in listed if is_true(case, t)):
        stock = pfit.fit(case, x, y, t)  # #85's fitter as installed in #95: the original fit, then a nudge on 1 to 3
        missed = int(round((1 - stock[0][0]) * len(y)))
        row = {"triple": [list(p) for p in t], "missed": missed, "nudged": None}
        if 0 < missed <= RAISED:
            nudged = pfit.nudge(case, x, y, t, stock)
            row["nudged"] = int(round((1 - nudged[0][0]) * len(y))) if nudged[0] > stock[0] else missed
        fits.append(row)
    return seed, {"search": search, "labels": int(len(y)), "true_in_list": len(fits), "fits": fits,
                  "seconds": round(time.perf_counter() - start, 1)}


def summarize(per_case):
    short = {s: [f for f in v["fits"] if f["missed"] > 0] for s, v in per_case.items()}
    in_reach = {s: [f for f in fs if f["missed"] <= RAISED] for s, fs in short.items()}
    fixed = {s: [f for f in fs if f["nudged"] == 0] for s, fs in in_reach.items()}
    perfect = {s: any(f["missed"] == 0 for f in v["fits"]) for s, v in per_case.items()}
    screen = json.loads((RUN95 / "screen.json").read_text())
    return {"seeds": list(SEEDS), "raised": RAISED, "near": pfit.NEAR,
            "keep_one": sorted(int(s) for s, v in per_case.items() if v["search"] == "keep-one"),
            "keep_one_true_in_screen": sorted(int(s) for s in screen
                                              if min(screen[s]["true_ranks"]) <= screen[s]["kept"]),
            "no_true_in_list": sorted(int(s) for s, v in per_case.items() if not v["fits"]),
            "true_fits_perfectly": sorted(int(s) for s, p in perfect.items() if p),
            "true_short": {s: [f["missed"] for f in fs] for s, fs in sorted(short.items()) if fs},
            "short_with_no_perfect_true": sorted(int(s) for s, fs in short.items() if fs and not perfect[s]),
            "in_reach": sorted(int(s) for s, fs in in_reach.items() if fs),
            "fixed_by_raised_limit": sorted(int(s) for s, fs in fixed.items() if fs),
            "rule_holds": bool(fixed.get("281")),
            "core_hours": round(sum(v["seconds"] for v in per_case.values()) / 3600, 3),
            "per_case": per_case}


def values(seed):
    """Each true triple's fitted values against the broken weights' original and broken values, in spreads."""
    case, x, y = k.load(seed)
    rows = json.loads((OUT / "nudge-limit.json").read_text())["per_case"][str(seed)]["fits"]
    out = []
    for row in rows:
        t = tuple(tuple(p) for p in row["triple"])
        (accuracy, _), edits = pfit.fit(case, x, y, t)
        original = [float(case["teacher"][n].flat[i]) for n, i in t]
        (accuracy_original, _), _ = k.wt.score(case, x, y, t, original)
        out.append({"triple": row["triple"], "fit_accuracy": float(accuracy),
                    "original_accuracy": float(accuracy_original),
                    "weights": [{"weight": [n, i], "fit": round(float(v), 4), "original": round(o, 4),
                                 "broken": round(float(case["arrays"][n].flat[i]), 4),
                                 "fit_minus_original_spreads": round((float(v) - o) / case["scale"][n], 3)}
                                for (n, i, v), o in zip(edits, original)]})
    return out


if __name__ == "__main__":
    if "--values" in sys.argv:
        k.cr.install("columns")
        k.br.install()
        seed = int(sys.argv[sys.argv.index("--values") + 1])
        result = values(seed)
        (OUT / f"values-{seed}.json").write_text(json.dumps(result, indent=1) + "\n")
        print(json.dumps(result, indent=1))
        sys.exit()
    workers = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 1
    k.cr.install("columns")
    k.br.install()
    out = {}
    with Pool(workers) as pool:  # forked after the installs above
        for s, row in pool.imap_unordered(run_seed, SEEDS):
            out[str(s)] = row
            print("done", s, row["true_in_list"], [f["missed"] for f in row["fits"]], time.strftime("%H:%M:%S"),
                  flush=True)
    result = summarize({s: out[s] for s in sorted(out)})
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "nudge-limit.json").write_text(json.dumps(result, indent=1) + "\n")
    print(json.dumps({key: v for key, v in result.items() if key != "per_case"}, indent=1))
