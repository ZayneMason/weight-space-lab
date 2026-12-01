"""Find where the first part's hours go at width 32, and cut them (roadmap #96), the cheaper version.

``first_part_time.py`` found the committee build (``batched_refine.committee``) is almost all of #71's stage: it
coarse-fits every triple from the ranked pairs (about 22,000 to 30,000 at #65's first two stages and 114,000 to
132,000 at the third, which keeps 1,000 pairs), then refines each of them from two start points, though only the best
200 or 1,000 are kept. The same build runs in each of #65's stages. The one change, fixed before running: refine only
the ``KEEP`` (5,000) triples with the best coarse fit, in the committee's own coarse order, and keep the committee from
those. Every other step is #95's.

It reruns the whole first part with that change on #95's 16 cases that ran three of #65's stages (66.5 of #95's 95.0
first-part core-hours), so a case may now stop after fewer stages, then the rest of #95's order (screened keep-one
search or keep-two search, refit duel, line step), and compares each case with #95.

    python experiments/locate-repair/first_part_screen.py --output runs/w96s --part 0 --parts 4    # first part
    python experiments/locate-repair/first_part_screen.py --repair runs/w96s --workers 4           # search, duel, line
    python experiments/locate-repair/first_part_screen.py --score runs/w96s
    python experiments/locate-repair/first_part_screen.py --compare runs/w96s
"""

import json
import sys

import numpy as np

import width_32_screened  # noqa: F401  (H = 32 and #94's screened keep-one search)
import batched_refine as br
import early_values as ev
import fresh_end as fe
import keep_one as k
import width_32 as w
from wide_compare import EVIDENCE

KEEP = 5000
RUN95 = EVIDENCE / "width-32-screened"
THREE_STAGE = (250, 251, 252, 257, 258, 259, 260, 262, 265, 266, 267, 277, 279, 281, 284, 291)
w.NAME = "first-part-screen"
w.OUT = EVIDENCE / w.NAME
w.SEEDS = THREE_STAGE
k.SOURCES[200] = w.OUT
tc = br.tc
CALLS = {"built": 0, "triples": 0, "refined": 0}


def committee(case, px, py, size=tc.COMMITTEE, pairs_kept=None, tie_break="coarse"):
    """``batched_refine.committee`` refining only the ``KEEP`` triples ranked best by the coarse fit."""
    if tie_break not in ("coarse", "largest-edit"):
        raise ValueError(f"unknown tie_break {tie_break!r}")
    pairs = tc.sc.ranked_pairs(case["arrays"], px, py)
    ranked = [pairs[j] for j in tc.js.joint_order(tc.js.joint_scores(case, px, py, pairs, points=tc.ds.PAIR_POINTS))]
    triples = tc.t3.triples_from(ranked, tc.lr.entries(case["arrays"]), pairs_kept or tc.t3.PAIRS)
    coarse = [tc.t3.fit_triple(case, px, py, t, 7) for t in triples]
    acc7, cost7 = np.array([b[0][0] for b in coarse]), np.array([-b[0][1] for b in coarse])
    rank7 = np.empty(len(triples), int)
    rank7[tc.tr.order(acc7, cost7, None)] = np.arange(len(triples))
    kept = np.sort(np.flatnonzero(rank7 < KEEP))
    sub = [triples[j] for j in kept]
    refined = br.batch_refine(case, px, py, br.starts(case, px, py, sub, [coarse[j] for j in kept]))
    n = len(sub)
    fits = [br.ct.best_of(refined[j], refined[n + j]) for j in range(n)]
    accuracy, cost = np.array([b[0][0] for b in fits]), np.array([-b[0][1] for b in fits])
    if tie_break == "largest-edit":
        top = tc.tr.order(accuracy, cost, np.array([tc.largest_edit(case, b) for b in fits]))[:size]
    else:
        top = tc.tr.order(accuracy, cost, rank7[kept])[:size]
    CALLS["built"] += 1
    CALLS["triples"] += len(triples)
    CALLS["refined"] += n
    return [sub[j] for j in top], {sub[j]: fits[j] for j in top}, len(triples)


br.committee = committee  # ``batched_refine.install``, which width_32.main calls, puts it in place


def compare(folder):
    """Each case against #95: stages run, the pick, the result and the first part's seconds."""
    first95 = {s: json.loads((RUN95 / "first-part" / f"case-{s}.json").read_text()) for s in THREE_STAGE}
    rows95 = {r["seed"]: r for r in json.loads((RUN95 / "width-32-screened.json").read_text())}
    rows = {r["seed"]: r for r in json.loads((w.OUT / f"{w.NAME}.json").read_text())}
    first = {s: json.loads((folder / f"case-{s}.json").read_text()) for s in THREE_STAGE}
    per = {}
    for s in THREE_STAGE:
        p95, p = fe.pick_of(first95[s]), fe.pick_of(first[s])
        per[str(s)] = {
            "stages_run": [first95[s]["stages_run"], first[s]["stages_run"]],
            "pick": [[p95["disagreement"], p95["faults_found"]], [p["disagreement"], p["faults_found"]]],
            "same_pick_network": p95["edits"] == p["edits"],
            "result": [rows95[s]["every_winner"], rows[s]["every_winner"]],
            "same_result_network": rows95[s]["chosen"]["edits"] == rows[s]["chosen"]["edits"]
            and rows95[s]["every_winner"] == rows[s]["every_winner"],
            "core_hours_first": [round((first95[s]["seconds_65"] + first95[s]["seconds_71"]) / 3600, 3),
                                 round((first[s]["seconds_65"] + first[s]["seconds_71"]) / 3600, 3)]}
    picks95 = {s: tuple(per[str(s)]["pick"][0]) for s in THREE_STAGE}
    picks = {s: tuple(per[str(s)]["pick"][1]) for s in THREE_STAGE}
    res95 = {s: tuple(per[str(s)]["result"][0]) for s in THREE_STAGE}
    res = {s: tuple(per[str(s)]["result"][1]) for s in THREE_STAGE}
    hours95 = sum(v["core_hours_first"][0] for v in per.values())
    hours = sum(v["core_hours_first"][1] for v in per.values())
    return {"seeds": list(THREE_STAGE), "keep": KEEP,
            "pick_95": fe.tally(picks95), "pick": fe.tally(picks), "result_95": fe.tally(res95), "result": fe.tally(res),
            "pick_vs_95": fe.moves(list(THREE_STAGE), picks95, picks),
            "result_vs_95": fe.moves(list(THREE_STAGE), res95, res),
            "same_pick_network": sorted(s for s in THREE_STAGE if per[str(s)]["same_pick_network"]),
            "same_result_network": sorted(s for s in THREE_STAGE if per[str(s)]["same_result_network"]),
            "stages_changed": sorted(s for s in THREE_STAGE if per[str(s)]["stages_run"][0] != per[str(s)]["stages_run"][1]),
            "core_hours_first_95": round(hours95, 2), "core_hours_first": round(hours, 2),
            "speedup_first": round(hours95 / hours, 2), "per_case": per}


if __name__ == "__main__":
    if "--compare" in sys.argv:
        from pathlib import Path
        result = compare(Path(sys.argv[sys.argv.index("--compare") + 1]))
        (w.OUT / "compare.json").write_text(json.dumps(result, indent=1) + "\n")
        print(json.dumps({key: v for key, v in result.items() if key != "per_case"}, indent=1))
    else:
        w.main()
