"""Rerun #95's repair with a two-pass committee at 2,000 triples (roadmap #100).

#99 found that no two-pass committee build keeps #71's committee and saves much: a few members per case rank far down
when the triples are ordered by their fit from the current values alone. But every cut it tried kept #95's first member
and both winners. This asks whether the repair notices. The one change, fixed before running: every committee build
(in each of #65's stages and in #71's stage) refines all triples from the current values, ranks them by that fit in
the committee's own order, refines only the best ``KEEP`` (2,000) from the coarse optimum, and keeps the better fit
for those. Every other step is #95's.

It reruns the whole first part with that change on #95's 16 three-stage cases, then the rest of #95's order (screened
keep-one search or keep-two search, refit duel, line step), and compares each case with #95. The rule, fixed in #100
before running: adopt it only if no case leaves the line and no exact is lost against #95.

    python experiments/locate-repair/two_pass_repair.py --output runs/w100 --part 0 --parts 4    # first part
    python experiments/locate-repair/two_pass_repair.py --repair runs/w100 --workers 4           # search, duel, line
    python experiments/locate-repair/two_pass_repair.py --score runs/w100
    python experiments/locate-repair/two_pass_repair.py --compare runs/w100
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

KEEP = 2000
RUN95 = EVIDENCE / "width-32-screened"
THREE_STAGE = (250, 251, 252, 257, 258, 259, 260, 262, 265, 266, 267, 277, 279, 281, 284, 291)
w.NAME = "two-pass-repair"
w.OUT = EVIDENCE / w.NAME
w.SEEDS = THREE_STAGE
k.SOURCES[200] = w.OUT
tc = br.tc
CALLS = {"built": 0, "triples": 0, "refined": 0}


def committee(case, px, py, size=tc.COMMITTEE, pairs_kept=None, tie_break="coarse"):
    """``batched_refine.committee`` with the coarse-optimum start refined only for the ``KEEP`` triples the
    current-values refine ranks best."""
    if tie_break not in ("coarse", "largest-edit"):
        raise ValueError(f"unknown tie_break {tie_break!r}")
    pairs = tc.sc.ranked_pairs(case["arrays"], px, py)
    ranked = [pairs[j] for j in tc.js.joint_order(tc.js.joint_scores(case, px, py, pairs, points=tc.ds.PAIR_POINTS))]
    triples = tc.t3.triples_from(ranked, tc.lr.entries(case["arrays"]), pairs_kept or tc.t3.PAIRS)
    coarse = [tc.t3.fit_triple(case, px, py, t, 7) for t in triples]
    acc7, cost7 = np.array([b[0][0] for b in coarse]), np.array([-b[0][1] for b in coarse])
    rank7 = np.empty(len(triples), int)
    rank7[tc.tr.order(acc7, cost7, None)] = np.arange(len(triples))
    jobs = br.starts(case, px, py, triples, coarse)
    n = len(triples)

    def order(fits):
        accuracy, cost = np.array([b[0][0] for b in fits]), np.array([-b[0][1] for b in fits])
        if tie_break == "largest-edit":
            return tc.tr.order(accuracy, cost, np.array([tc.largest_edit(case, b) for b in fits]))
        return tc.tr.order(accuracy, cost, rank7)

    current = br.batch_refine(case, px, py, jobs[:n])
    chosen = [int(j) for j in order(current)[:KEEP]]
    second = br.batch_refine(case, px, py, [jobs[n + j] for j in chosen])
    fits = list(current)
    for i, j in enumerate(chosen):
        fits[j] = br.ct.best_of(current[j], second[i])
    top = order(fits)[:size]
    CALLS["built"] += 1
    CALLS["triples"] += n
    CALLS["refined"] += len(chosen)
    return [triples[j] for j in top], {triples[j]: fits[j] for j in top}, n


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
