"""Restart the fitter from more of its grid's best points (roadmap #105).

#104 found that case 281's true triple fits 12 of #95's 1,096 final labels short because the fit lands in another
basin, 3.07 spreads from the original value on one weight, where the nudge's small steps cannot leave it. The fitter
(#85's, as #95 ran it) takes a 21-per-weight grid within 2.5 spreads of the current values, runs two local grids and a
polish from the grid's single best point, then a Nelder-Mead refine and, on a fit 1 to 3 labels short, the nudge. This
reruns the local grids, polish, refine and nudge from each of the grid's ``STARTS`` (20) best points, ranked by the
grid's own score (labels right, then the smaller change), on 281's true triple and, as a control, on every other
triple in 281's keep-two list. Nothing uses the original values.

The rule, fixed in #105 before running: if a start other than the best point fits 281's true triple perfectly and
fewer than 10 of the control triples become perfect fits that the stock fitter left short, a later item adds the
restarts to fits that miss 1 to 30 labels in #95's search and reruns its 50 cases.

    python experiments/locate-repair/grid_restarts.py --run --workers 4
"""

import json
from multiprocessing import Pool
import sys
import time

import numpy as np

import width_32_screened as ws  # H = 32
import early_values as ev
import fresh_end as fe
import keep_one as k
import perfect_fit as pfit
import three_faults as t3
from keep_two import triples as keep_two_triples
from wide_compare import EVIDENCE

RUN95 = EVIDENCE / "width-32-screened"
OUT = EVIDENCE / "grid-restarts"
SEED = 281
STARTS = 20
k.SOURCES[200] = RUN95
wt = k.wt


def grid_points(case, x, y, triple, points=t3.FINE, span=t3.SPAN):
    """Every point of ``three_faults.fit_triple``'s grid with its key, best first in the grid's own order."""
    arrays, scale = case["arrays"], case["scale"]
    current = [float(arrays[n].flat[i]) for n, i in triple]
    offsets = np.linspace(-span, span, points)
    grids = [c + offsets * scale[n] for c, (n, _) in zip(current, triple)]
    (n1, i1), (n2, i2), (n3, i3) = triple
    rows = []
    for v1 in grids[0]:
        for v2 in grids[1]:
            trial = {n: a.copy() for n, a in arrays.items()}
            trial[n1].flat[i1] = np.float32(v1)
            trial[n2].flat[i2] = np.float32(v2)
            accuracy = (t3.lr.Evaluator(trial, x).predict(n3, i3, grids[2]) == y).mean(axis=1)
            cost = (abs(v1 - current[0]) / scale[n1] + abs(v2 - current[1]) / scale[n2]
                    + np.abs(grids[2] - current[2]) / scale[n3])
            rows += [(float(a), float(c), float(v1), float(v2), float(v3))
                     for a, c, v3 in zip(accuracy, cost, grids[2])]
    rows.sort(key=lambda r: (-r[0], r[1]))
    return rows


def from_start(case, x, y, triple, values):
    """The stock fitter's steps after its grid, from ``values``: local grids and polish, refine, then the nudge."""
    best = wt.local(case, x, y, triple, values)
    best = max(best, wt.refine(case, x, y, triple, best), key=lambda b: b[0])
    missed = int(round((1 - best[0][0]) * len(y)))
    if 0 < missed <= pfit.NEAR:
        best = max(best, pfit.nudge(case, x, y, triple, best), key=lambda b: b[0])
    return best


def run_triple(t):
    case, x, y = k.load(SEED)
    start = time.perf_counter()
    stock = pfit.fit(case, x, y, t)
    rows = grid_points(case, x, y, t)[:STARTS]
    missed = []
    for r in rows:
        best = from_start(case, x, y, t, list(r[2:]))
        missed.append(int(round((1 - best[0][0]) * len(y))))
    return {"triple": [list(p) for p in t], "true": len(ev.t3.hits(t, case["faults"], case["width"])) == 3,
            "stock_missed": int(round((1 - stock[0][0]) * len(y))), "grid_missed": [int(round((1 - r[0]) * len(y)))
                                                                                    for r in rows],
            "start_missed": missed, "seconds": round(time.perf_counter() - start, 2)}


def summarize(rows, labels):
    true = [r for r in rows if r["true"]]
    control = [r for r in rows if not r["true"]]
    newly = [r for r in control if r["stock_missed"] > 0 and 0 in r["start_missed"]]
    true_starts = [j for j, m in enumerate(true[0]["start_missed"]) if m == 0] if true else []
    return {"seed": SEED, "starts": STARTS, "labels": labels, "triples": len(rows), "control": len(control),
            "true": true, "true_perfect_starts": true_starts,
            "control_perfect_stock": sorted(r["triple"] for r in control if r["stock_missed"] == 0),
            "control_newly_perfect": [r["triple"] for r in newly],
            "rule_holds": any(j > 0 for j in true_starts) and len(newly) < 10,
            "core_hours": round(sum(r["seconds"] for r in rows) / 3600, 3), "per_triple": rows}


if __name__ == "__main__":
    workers = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 1
    k.cr.install("columns")
    k.br.install()
    case, x, y = k.load(SEED)
    pick = fe.pick_of(json.loads((RUN95 / "first-part" / f"case-{SEED}.json").read_text()))
    listed = keep_two_triples(case, pick["winner"])
    rows = []
    with Pool(workers) as pool:  # forked after the installs above
        for j, row in enumerate(pool.imap_unordered(run_triple, listed)):
            rows.append(row)
            if row["true"] or j % 50 == 0:
                print(j, row["triple"], row["stock_missed"], row["start_missed"], time.strftime("%H:%M:%S"),
                      flush=True)
    result = summarize(sorted(rows, key=lambda r: r["triple"]), int(len(y)))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "grid-restarts.json").write_text(json.dumps(result) + "\n")
    print(json.dumps({key: v for key, v in result.items() if key != "per_triple"}, indent=1))
