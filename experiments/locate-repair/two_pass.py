"""Refine from the coarse optimum only where the current-values refine ranks a triple high (roadmap #99, ranks).

#98 found the committee needs both of the refine's starts: the coarse optimum gives the better fit on about half of
the members. A two-pass build refines every triple from the current values, ranks the triples by that fit (the same
order the committee uses: accuracy, then cost, then the coarse rank), refines from the coarse optimum only the best
``K`` of them, and keeps the better fit for those. If every member of the both-starts committee ranks inside ``K``
after the first pass, the two-pass committee is the same, member for member and in the same order: every member gets
the same fit, and every other triple's fit is no better than before.

This rebuilds #71's committee (200 members, 1,000 pairs, on #95's last-stage labels plus its added region) on #95's
16 three-stage cases with both starts, as #98, and records:

- where each member of the both-starts committee ranks after the first pass, and so the smallest ``K`` that keeps the
  committee (the worst member's rank plus one);
- for a few fixed cuts (counts and shares), the two-pass committee against #95's: same members, order, first member
  and winners;
- the time of a second pass over just the smallest ``K``, refined as its own batch, and whether its fits match the
  full coarse-start refine's.

The run was stopped after 5 cases: the first case finished (252) needed 88% of its triples refined from both starts,
far past the share at which a two-pass build could save a fifth, so the 11 cases not yet started were marked ``SKIP``.

    python experiments/locate-repair/two_pass.py --output runs/w99 --workers 4
    python experiments/locate-repair/two_pass.py --score runs/w99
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
OUT = EVIDENCE / "two-pass"
SIZE, PAIRS = 200, 1000
COUNTS = (1000, 2000, 5000, 10000, 20000)
SHARES = (0.02, 0.05, 0.1, 0.2)


def order_of(fits, rank7):
    accuracy, cost = np.array([b[0][0] for b in fits]), np.array([-b[0][1] for b in fits])
    return tc.tr.order(accuracy, cost, rank7)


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
    committee = [int(j) for j in order_of(both, rank7)[:SIZE]]
    first_pass = np.empty(n, int)
    first_pass[order_of(current, rank7)] = np.arange(n)
    member_ranks = sorted(int(first_pass[j]) for j in committee)
    smallest = member_ranks[-1] + 1
    cands = json.loads((FIRST / f"case-{seed}.json").read_text())["candidates"]
    where = {key(t): j for j, t in enumerate(triples)}
    winners = [where.get(key(cands[name]["winner"])) for name in ("pick68", "restarts")]

    def two_pass(k):
        fits = [both[j] if first_pass[j] < k else current[j] for j in range(n)]
        built = [int(j) for j in order_of(fits, rank7)[:SIZE]]
        return {"k": int(k), "share": round(k / n, 4), "same_members": sorted(built) == sorted(committee),
                "same_order": built == committee, "same_first": built[0] == committee[0],
                "shared_members": len(set(built) & set(committee)),
                "winners_kept": all(w is not None and w in built for w in winners)}

    cuts = {f"count_{k}": two_pass(k) for k in COUNTS}
    cuts.update({f"share_{s}": two_pass(int(np.ceil(s * n))) for s in SHARES})
    chosen = np.flatnonzero(first_pass < smallest)
    t0 = time.perf_counter()
    second = br.batch_refine(case, px, py, [jobs[n + j] for j in chosen])
    clock["second_pass"] = time.perf_counter() - t0
    row = {"seed": seed, "triples": n, "labels": int(len(py)), "member_ranks": member_ranks,
           "smallest_k": smallest, "smallest_share": round(smallest / n, 4),
           "winners_first_pass_rank": [None if w is None else int(first_pass[w]) for w in winners],
           "winners_in_committee": [w is not None and w in committee for w in winners],
           "second_pass_same": all(second[i][0] == optimum[j][0] for i, j in enumerate(chosen)),
           "cuts": cuts, "seconds": {k: round(v, 1) for k, v in clock.items()}}
    path.write_text(json.dumps(row) + "\n")
    print("done", seed, flush=True)


def score(folder):
    """Score the cases that ran. A case file that is not a JSON row (``SKIP``) marks a case not run: the run was cut
    short once the rule had failed."""
    rows, skipped = [], []
    for s in SEEDS:
        text = (folder / f"case-{s}.json").read_text()
        if text.startswith("{"):
            rows.append(json.loads(text))
        else:
            skipped.append(s)
    build = {r["seed"]: sum(v for k, v in r["seconds"].items() if k != "second_pass") for r in rows}
    two = {r["seed"]: build[r["seed"]] - r["seconds"]["refine_coarse"] + r["seconds"]["second_pass"] for r in rows}
    largest_k = max(r["smallest_k"] for r in rows)
    largest_share = max(r["smallest_share"] for r in rows)
    cuts = {}
    for c in rows[0]["cuts"]:
        cuts[c] = {f: sorted(r["seed"] for r in rows if r["cuts"][c][f])
                   for f in ("same_members", "same_order", "same_first", "winners_kept")}
        cuts[c]["shared_members_least"] = min(r["cuts"][c]["shared_members"] for r in rows)
    return {"seeds": [r["seed"] for r in rows], "skipped": skipped, "size": SIZE, "pairs_kept": PAIRS,
            "smallest_k": {str(r["seed"]): r["smallest_k"] for r in rows},
            "smallest_share": {str(r["seed"]): r["smallest_share"] for r in rows},
            "largest_k": largest_k, "largest_share": largest_share,
            "median_member_rank": float(np.median([m for r in rows for m in r["member_ranks"]])),
            "members_ranked_under": {str(k): sum(m < k for r in rows for m in r["member_ranks"])
                                     for k in (SIZE, 1000, 5000, 20000)},
            "members_past_half": sum(m >= r["triples"] / 2 for r in rows for m in r["member_ranks"]),
            "winners_in_committee": sorted(r["seed"] for r in rows if all(r["winners_in_committee"])),
            "second_pass_same": sorted(r["seed"] for r in rows if r["second_pass_same"]),
            "cuts": cuts,
            "refine_coarse_share": round(sum(r["seconds"]["refine_coarse"] for r in rows) / sum(build.values()), 3),
            "build_seconds": round(sum(build.values()), 1), "two_pass_seconds": round(sum(two.values()), 1),
            "saving_at_smallest_k": round(1 - sum(two.values()) / sum(build.values()), 3),
            "core_hours": round(sum(sum(r["seconds"].values()) for r in rows) / 3600, 2),
            "per_case": {str(r["seed"]): r for r in rows}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--score", type=Path)
    a = parser.parse_args()
    if a.score:
        OUT.mkdir(parents=True, exist_ok=True)
        result = score(a.score)
        (OUT / "ranks.json").write_text(json.dumps(result, indent=1) + "\n")
        print(json.dumps({k: v for k, v in result.items() if k != "per_case"}, indent=1))
    else:
        a.output.mkdir(parents=True, exist_ok=True)
        with Pool(a.workers) as pool:
            list(pool.imap_unordered(run, [(s, a.output) for s in SEEDS]))
        print("finished")
