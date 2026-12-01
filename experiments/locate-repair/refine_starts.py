"""Does one of the refine's two starts always win in the committee build? (roadmap #98)

#97 found no cut on the coarse order is worth making, so a cheaper committee build has to make each triple's refine
cheaper. ``batched_refine.committee`` refines every triple from two starts, the current values and the coarse optimum,
and keeps the better fit (``best_of``, which keeps the current-values fit on a tie). This rebuilds #71's committee (200
members, 1,000 pairs, on #95's last-stage labels plus its added region) on #95's 16 three-stage cases, refining the two
starts as two separate batches, timed apart, and records:

- for every triple, which start's fit is strictly better, and the same among the committee's members;
- the committee built from both starts (as #95), from the current values alone and from the coarse optimum alone:
  whether the members, their order and the first member are the same;
- whether #95's pick68 and restarts winners are in each committee, and their fit there.

The run was stopped after 9 cases: neither start alone had given #95's committee on any of the first 5, so the rule
had failed, and the 7 cases not yet started were marked ``SKIP`` and not run.

    python experiments/locate-repair/refine_starts.py --output runs/w98 --workers 4
    python experiments/locate-repair/refine_starts.py --score runs/w98
"""

import argparse
import json
from multiprocessing import Pool
from pathlib import Path
import time

import numpy as np

import width_32_screened  # noqa: F401  (H = 32)
import batched_refine as br
import early_values as ev
from committee_ranks import FIRST, RUN95, SEEDS, key
from wide_compare import EVIDENCE

tc = br.tc
OUT = EVIDENCE / "refine-starts"
SIZE, PAIRS = 200, 1000


def committee_from(triples, fits, rank7, size=SIZE):
    accuracy, cost = np.array([b[0][0] for b in fits]), np.array([-b[0][1] for b in fits])
    return [int(j) for j in tc.tr.order(accuracy, cost, rank7)[:size]]


def run(job):
    seed, out = job
    path = Path(out) / f"case-{seed}.json"
    if path.exists():
        return
    case = ev.rs.resize(ev.t3.corrupt(16, seed))
    z = np.load(RUN95 / f"case-{seed}.stage2.npz")
    px = np.concatenate([z["x"], z["added_region"]])
    py = np.concatenate([z["y"], ev.tf.predict(case["teacher"], z["added_region"])])
    clock = {}
    t0 = time.perf_counter()
    pairs = tc.sc.ranked_pairs(case["arrays"], px, py)
    ranked = [pairs[j] for j in tc.js.joint_order(tc.js.joint_scores(case, px, py, pairs, points=tc.ds.PAIR_POINTS))]
    triples = tc.t3.triples_from(ranked, tc.lr.entries(case["arrays"]), PAIRS)
    clock["joint"] = time.perf_counter() - t0
    t0 = time.perf_counter()
    coarse = [tc.t3.fit_triple(case, px, py, t, 7) for t in triples]
    acc7, cost7 = np.array([b[0][0] for b in coarse]), np.array([-b[0][1] for b in coarse])
    rank7 = np.empty(len(triples), int)
    rank7[tc.tr.order(acc7, cost7, None)] = np.arange(len(triples))
    clock["coarse"] = time.perf_counter() - t0
    jobs = br.starts(case, px, py, triples, coarse)
    n = len(triples)
    t0 = time.perf_counter()
    current = br.batch_refine(case, px, py, jobs[:n])
    clock["refine_current"] = time.perf_counter() - t0
    t0 = time.perf_counter()
    optimum = br.batch_refine(case, px, py, jobs[n:])
    clock["refine_coarse"] = time.perf_counter() - t0
    both = [br.ct.best_of(current[j], optimum[j]) for j in range(n)]
    better = np.array([1 if optimum[j][0] > current[j][0] else (-1 if current[j][0] > optimum[j][0] else 0)
                       for j in range(n)])
    builds = {"both": committee_from(triples, both, rank7), "current": committee_from(triples, current, rank7),
              "coarse": committee_from(triples, optimum, rank7)}
    tables = {"both": both, "current": current, "coarse": optimum}
    cands = json.loads((FIRST / f"case-{seed}.json").read_text())["candidates"]
    where = {key(t): j for j, t in enumerate(triples)}
    winners = {}
    for name in ("pick68", "restarts"):
        j = where.get(key(cands[name]["winner"]))
        winners[name] = {"rank7": None if j is None else int(rank7[j]),
                         **{b: {"in_committee": j is not None and j in builds[b],
                                "accuracy": None if j is None else float(tables[b][j][0][0])} for b in builds}}
    members = np.array(builds["both"])
    first = lambda b: [list(e) for e in triples[builds[b][0]]]
    row = {"seed": seed, "triples": n, "labels": int(len(py)),
           "coarse_better": int((better == 1).sum()), "current_better": int((better == -1).sum()),
           "equal": int((better == 0).sum()),
           "members_coarse_better": int((better[members] == 1).sum()),
           "members_current_better": int((better[members] == -1).sum()),
           "same_members": {b: sorted(builds[b]) == sorted(builds["both"]) for b in ("current", "coarse")},
           "same_order": {b: builds[b] == builds["both"] for b in ("current", "coarse")},
           "same_first": {b: builds[b][0] == builds["both"][0] for b in ("current", "coarse")},
           "shared_members": {b: len(set(builds[b]) & set(builds["both"])) for b in ("current", "coarse")},
           "top_accuracy": {b: float(max(tables[b][j][0][0] for j in builds[b])) for b in builds},
           "first": {b: first(b) for b in builds}, "winners": winners,
           "seconds": {k: round(v, 1) for k, v in clock.items()}}
    path.write_text(json.dumps(row) + "\n")
    print("done", seed, flush=True)


def score(folder):
    """Score the cases that ran. A case file that is not a JSON row (``SKIP``) marks a case not run: the run was cut
    short once the rule had failed on every case so far."""
    rows, skipped = [], []
    for s in SEEDS:
        text = (folder / f"case-{s}.json").read_text()
        if text.startswith("{"):
            rows.append(json.loads(text))
        else:
            skipped.append(s)
    sec = {k: round(sum(r["seconds"][k] for r in rows), 1) for k in rows[0]["seconds"]}
    total = sum(sec.values())
    tally = lambda f: {b: sorted(r["seed"] for r in rows if f(r, b)) for b in ("current", "coarse")}
    member_share = [r["members_coarse_better"] / SIZE for r in rows]
    return {"seeds": [r["seed"] for r in rows], "skipped": skipped, "size": SIZE, "pairs_kept": PAIRS,
            "members_coarse_better_share": [round(min(member_share), 3), round(max(member_share), 3)],
            "shared_members_least": {b: min(r["shared_members"][b] for r in rows) for b in ("current", "coarse")},
            "shared_members_median": {b: float(np.median([r["shared_members"][b] for r in rows]))
                                      for b in ("current", "coarse")},
            "triples": sum(r["triples"] for r in rows),
            "coarse_better": sum(r["coarse_better"] for r in rows), "current_better": sum(r["current_better"] for r in rows),
            "equal": sum(r["equal"] for r in rows),
            "members": SIZE * len(rows),
            "members_coarse_better": sum(r["members_coarse_better"] for r in rows),
            "members_current_better": sum(r["members_current_better"] for r in rows),
            "same_members": tally(lambda r, b: r["same_members"][b]), "same_order": tally(lambda r, b: r["same_order"][b]),
            "same_first": tally(lambda r, b: r["same_first"][b]),
            "winners_in_both": sorted(r["seed"] for r in rows if all(w["both"]["in_committee"] for w in r["winners"].values())),
            "winners_kept": tally(lambda r, b: all(w[b]["in_committee"] for w in r["winners"].values())),
            "seconds": sec, "share": {k: round(v / total, 3) for k, v in sec.items()},
            "core_hours": round(total / 3600, 2), "per_case": {str(r["seed"]): r for r in rows}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--score", type=Path)
    a = parser.parse_args()
    if a.score:
        OUT.mkdir(parents=True, exist_ok=True)
        result = score(a.score)
        (OUT / "starts.json").write_text(json.dumps(result, indent=1) + "\n")
        print(json.dumps({k: v for k, v in result.items() if k != "per_case"}, indent=1))
    else:
        a.output.mkdir(parents=True, exist_ok=True)
        with Pool(a.workers) as pool:
            list(pool.imap_unordered(run, [(s, a.output) for s in SEEDS]))
        print("finished")
