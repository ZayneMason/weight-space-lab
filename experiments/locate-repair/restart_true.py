"""Refit the true triple with restarts where the keep-one search could not fit it (roadmap #115).

On 219 and 220 the screened keep-one search refitted the true triple (screen ranks 2,923 and 99, #114) and found no
perfect fit: the stock fitter did not fit it to every final label. #106's restarted fitter starts again from its grid's
``grid_restarts.STARTS`` (20) best points on a fit that misses 1 to ``restart_search.RAISED`` (30) labels. This refits
each case's true triple, every equivalent form of it in the keep-one list, with the stock fitter and with #106's
restarted fitter on the same final labels, and reports the labels each misses and, where one fits every label, its
disagreement with the original. It also records the best of the 20 restarts where the stock fit misses more than 30,
which #106's fitter would not restart.

The rule, fixed in #115 before computing: if the restarts fit the true triple to every label on both cases, a later
item adds restarts to the keep-one search where it finds no perfect fit; otherwise the two are recorded as fitter
limits and the width-32 search line of work closes.

    python experiments/locate-repair/restart_true.py
"""

import json
import time

import reuse_fits as rf  # sets H = 32, #94's screen and #106's restarts
import cheap_keep_one as ck
import early_values as ev
import fresh_end as fe
import grid_restarts as gr

rs = rf.rs
EVIDENCE = rs.EVIDENCE
OUT = EVIDENCE / "restart-true"
CASES = {219: "width-32-more", 220: "width-32-more"}


def missed(fit, n):
    return int(round((1 - fit[0][0]) * n))


def refit(seed):
    rs.k.SOURCES[seed // 100 * 100] = EVIDENCE / CASES[seed]
    pick = fe.pick_of(json.loads((EVIDENCE / CASES[seed] / "first-part" / f"case-{seed}.json").read_text()))
    case, x, y = rs.k.load(seed)
    probe = ev.bs.make_probe(case, ev.bs.PROBE)
    forms = [t for t in ck.ALL_TRIPLES(case, pick["winner"]) if len(ev.t3.hits(t, case["faults"], case["width"])) == 3]
    rows = []
    for t in forms:
        start = time.perf_counter()
        stock = rs.pfit.fit(case, x, y, t)
        best = stock
        for row in gr.grid_points(case, x, y, t)[:gr.STARTS]:
            trial = gr.from_start(case, x, y, t, list(row[2:]))
            if trial[0] > best[0]:
                best = trial
        restarted = best if 0 < missed(stock, len(y)) <= rs.RAISED else stock
        rows.append({"triple": [list(w) for w in t], "labels": len(y),
                     "stock_missed": missed(stock, len(y)), "restart_missed": missed(restarted, len(y)),
                     "best_of_starts_missed": missed(best, len(y)),
                     "restart_disagreement": (ev.aq.disagreement(case, restarted[1], probe)
                                              if restarted[0][0] == 1.0 else None),
                     "seconds": round(time.perf_counter() - start, 1)})
    return {"faults": case["faults"], "pick": pick["winner"], "pick_wrong": rs.k.wrong(case, pick["edits"], x, y),
            "forms": rows, "restart_fits": any(r["restart_missed"] == 0 for r in rows)}


if __name__ == "__main__":
    rs.k.cr.install("columns")
    rs.k.br.install()
    rs.pfit.install()
    result = {str(s): refit(s) for s in CASES}
    summary = {"cases": result, "rule_holds": all(c["restart_fits"] for c in result.values())}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "restart-true.json").write_text(json.dumps(summary, indent=1) + "\n")
    print(json.dumps(summary, indent=1))
