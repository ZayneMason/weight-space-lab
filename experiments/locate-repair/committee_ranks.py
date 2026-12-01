"""Where #95's picks rank under the committee build's coarse fit (roadmap #97, first part).

#96 found that refining only the 5,000 triples the coarse 7-point fit ranks best loses the line on 4 of #95's 16
three-stage cases. This reruns only the coarse half of each committee build #95 made on those cases, with #95's own
inputs, and records where each triple #95 went on to pick ranks in the coarse order:

- #65's stages 0 to 2 (on the case's practice labels; stages 0 and 1 share one coarse order, since they keep the same
  pairs): every winner the stage's rounds and its extra round chose;
- #71's committee (on #95's last-stage labels plus its added region, 1,000 pairs): the pick68 and restarts winners;
- the bigger committee where #95 gated it: its winner, ranked on the same labels with 2,000 pairs (an approximation:
  #95 built it after #68's rounds had added labels, which were not saved).

It also records the true triple's rank. Nothing is refined, so the cost is the coarse fit and the joint scores.

    python experiments/locate-repair/committee_ranks.py --output runs/w97 --workers 4
    python experiments/locate-repair/committee_ranks.py --score runs/w97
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
from wide_compare import EVIDENCE

tc = br.tc
RUN95 = Path("/home/claude/runs/w95")
SEEDS = (250, 251, 252, 257, 258, 259, 260, 262, 265, 266, 267, 277, 279, 281, 284, 291)
FIRST = EVIDENCE / "width-32-screened" / "first-part"
OUT = EVIDENCE / "committee-ranks"


def key(t):
    return frozenset(tuple(e) for e in t)


def coarse_ranks(case, px, py, pairs_kept, targets):
    """The coarse order of the committee build, and the rank (from 0) of each target triple in it."""
    pairs = tc.sc.ranked_pairs(case["arrays"], px, py)
    ranked = [pairs[j] for j in tc.js.joint_order(tc.js.joint_scores(case, px, py, pairs, points=tc.ds.PAIR_POINTS))]
    triples = tc.t3.triples_from(ranked, tc.lr.entries(case["arrays"]), pairs_kept or tc.t3.PAIRS)
    coarse = [tc.t3.fit_triple(case, px, py, t, 7) for t in triples]
    acc7, cost7 = np.array([b[0][0] for b in coarse]), np.array([-b[0][1] for b in coarse])
    rank7 = np.empty(len(triples), int)
    rank7[tc.tr.order(acc7, cost7, None)] = np.arange(len(triples))
    where = {key(t): j for j, t in enumerate(triples)}
    return len(triples), {name: (int(rank7[where[key(t)]]) if key(t) in where else None) for name, t in targets.items()}


def stage_targets(row):
    targets = {f"round{k}": h["winner"] for k, h in enumerate(row["switch"])}
    targets.update({f"extra_{arm}": r["winner"] for arm, r in (row.get("extra") or {}).items()})
    return targets


def jobs():
    for s in SEEDS:
        yield s, "65-01"
        yield s, "65-2"
        yield s, "71"
        if json.loads((FIRST / f"case-{s}.json").read_text())["gate"]:
            yield s, "bigger"


def run(job):
    seed, call = job
    path = OUT_RUN / f"{seed}-{call}.json"
    if path.exists():
        return
    case = ev.rs.resize(ev.t3.corrupt(16, seed))
    true = {"true": [list(f[:2]) for f in case["faults"]]}
    start = time.perf_counter()
    if call.startswith("65"):
        px, py, _ = ev.lr.split(case["practice"])
        stages = (0, 1) if call == "65-01" else (2,)
        targets = {**true}
        for k in stages:
            row = json.loads((RUN95 / f"case-{seed}.stage{k}.json").read_text())
            targets.update({f"stage{k}_{n}": t for n, t in stage_targets(row).items()})
        pairs_kept = ev.TWO_STEP[stages[0]].get("pairs_kept")
    else:
        z = np.load(RUN95 / f"case-{seed}.stage2.npz")
        px = np.concatenate([z["x"], z["added_region"]])
        py = np.concatenate([z["y"], ev.tf.predict(case["teacher"], z["added_region"])])
        cands = json.loads((FIRST / f"case-{seed}.json").read_text())["candidates"]
        names = ("pick68", "restarts") if call == "71" else ("bigger",)
        targets = {**true, **{n: cands[n]["winner"] for n in names}}
        pairs_kept = 1000 if call == "71" else 2000
    count, ranks = coarse_ranks(case, px, py, pairs_kept, targets)
    path.write_text(json.dumps({"seed": seed, "call": call, "pairs_kept": pairs_kept, "triples": count, "ranks": ranks,
                                "seconds": round(time.perf_counter() - start, 1)}) + "\n")
    print("done", seed, call, flush=True)


def score(folder):
    rows = [json.loads(p.read_text()) for p in sorted(folder.glob("*.json"))]
    picks, per = [], {}
    for r in rows:
        chosen = {n: v for n, v in r["ranks"].items() if n != "true"}
        per.setdefault(str(r["seed"]), {})[r["call"]] = {"triples": r["triples"], "ranks": r["ranks"]}
        picks += [(r["seed"], r["call"], n, v, r["triples"]) for n, v in chosen.items()]
    found = [p for p in picks if p[3] is not None]
    worst = sorted(found, key=lambda p: -p[3])[:10]
    share = sorted(found, key=lambda p: -p[3] / p[4])[:10]
    return {"seeds": list(SEEDS), "calls": len(rows), "picks": len(picks), "not_in_list": [p[:3] for p in picks if p[3] is None],
            "over_5000": sorted({(p[0], p[1]) for p in found if p[3] >= 5000}),
            "largest_rank": [list(p) for p in worst], "largest_share": [[*p[:4], round(p[3] / p[4], 4)] for p in share],
            "core_hours": round(sum(r["seconds"] for r in rows) / 3600, 2), "per_case": per}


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
        OUT_RUN = a.output
        OUT_RUN.mkdir(parents=True, exist_ok=True)
        order = sorted(jobs(), key=lambda j: j[1] == "65-01")  # big builds first
        with Pool(a.workers) as pool:
            list(pool.imap_unordered(run, order))
        print("finished")
