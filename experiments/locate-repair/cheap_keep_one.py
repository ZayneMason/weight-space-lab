"""Make the keep-one search cheap at width 32 (roadmap #94).

In #93 the keep-one search ran on 9 of 38 cases at H = 32 (a pick that misses one of #65's final labels), fitted
38,161 triples each and took 37.7 of 98.9 core-hours, yet moved no case across the 0.01% line or to exact. This
replays those 9 cases from #93's saved first parts with cheaper versions of the search, chosen before running:

- ``keep-two``: #89's keep-two search (478 triples) in place of the keep-one search; on these 9 cases this is also
  the version that runs the keep-one search only when the pick is over the line, since all 9 picks are under it;
- ``screened``: the keep-one search on only the ``TOP`` triples ranked best by a coarse 7-point grid fit (the first
  grid of #27's fit, with 7 points a side in place of 21), refitted in full;
- ``none``: no search; the pick goes straight to #82's line step.

Everything after the search is #93's: #85's fitter, #88's refit duel on the pick and the perfect fits, and the line
step on any flat winner. The score compares each version with #93's result on the same 9 cases, and reports where
#93's perfect fits and the true triple rank in the coarse screen. As the roadmap asks, the keep-two and no-search
versions, and the screened one, are also checked on #90's three keep-one cases at H = 16 (709, 724, 744).

    python experiments/locate-repair/cheap_keep_one.py --screen runs/w94 --workers 4
    python experiments/locate-repair/cheap_keep_one.py --arm keep-two --output runs/w94 --workers 4
    python experiments/locate-repair/cheap_keep_one.py --arm screened --output runs/w94 --workers 4
    python experiments/locate-repair/cheap_keep_one.py --arm none --output runs/w94 --workers 4
    python experiments/locate-repair/cheap_keep_one.py --arm keep-two --width-16 --output runs/w94 --workers 3
    python experiments/locate-repair/cheap_keep_one.py --arm none --width-16 --output runs/w94 --workers 3
    python experiments/locate-repair/cheap_keep_one.py --screen runs/w94 --width-16 --workers 3
    python experiments/locate-repair/cheap_keep_one.py --arm screened --width-16 --output runs/w94 --workers 3
    python experiments/locate-repair/cheap_keep_one.py --score runs/w94
"""

import argparse
import json
from multiprocessing import Pool
from pathlib import Path
import time

import numpy as np

import width_32_more  # noqa: F401  (builds every case at H = 32 and reads #93's labels)
import early_values as ev
import fresh_end as fe
import keep_one as k
import perfect_fit as pfit
from keep_two import triples as keep_two_triples
import width_32 as w
from wide_compare import EVIDENCE

OUT = EVIDENCE / "cheap-keep-one"
FIRST = EVIDENCE / "width-32-more" / "first-part"
RUN93 = EVIDENCE / "width-32-more" / "width-32-more.json"
SEEDS = (219, 220, 225, 226, 228, 231, 242, 244, 249)
H16 = (709, 724, 744)  # #90's keep-one cases at H = 16
COARSE = 7
TOP = 2000
RANKS = (500, 1000, 2000, 5000)
ALL_TRIPLES = k.triples
ARMS = ("keep-two", "screened", "none")


def width_16():
    """Point every stage back at #90's fresh cases at H = 16, for the check on #90's keep-one cases."""
    global FIRST
    ev.t3.corrupt = w._corrupt
    k.SOURCES[700] = fe.OUT
    FIRST = EVIDENCE / "fresh-end" / "first-part"


def pick(seed):
    return fe.pick_of(json.loads((FIRST / f"case-{seed}.json").read_text()))


def order(acc, cost):
    """Indices of the triples, best coarse fit first: highest accuracy, then smallest change, then list order."""
    return np.lexsort((np.arange(len(acc)), cost, -acc))


def screen(args):
    seed, folder = args
    path = folder / "screen" / f"case-{seed}.npz"
    if path.exists():
        return seed
    start = time.perf_counter()
    case, x, y = k.load(seed)
    ts = ALL_TRIPLES(case, pick(seed)["winner"])
    acc = np.empty(len(ts))
    cost = np.empty(len(ts))
    for j, t in enumerate(ts):
        (acc[j], negative), _ = ev.t3.fit_triple(case, x, y, t, COARSE)
        cost[j] = -negative
    np.savez(path, acc=acc, cost=cost, seconds=time.perf_counter() - start)
    return seed


def screened(folder):
    def triples(case, winner):
        ts = ALL_TRIPLES(case, winner)
        s = np.load(folder / "screen" / f"case-{case['seed']}.npz")
        keep = np.sort(order(s["acc"], s["cost"])[:TOP])
        return [ts[j] for j in keep]
    return triples


def install(arm, folder):
    """Swap the keep-one list that ``fresh_end.repair`` searches for the arm's list."""
    if arm == "keep-two":
        k.triples = keep_two_triples
    elif arm == "screened":
        k.triples = screened(folder)
    else:
        k.triples = lambda case, winner: []


def ranks(folder, rows):
    """Where #93's perfect fits and the true triple sit in each case's coarse screen (1 = best)."""
    out = {}
    for seed in SEEDS:
        case, _, _ = k.load(seed)
        ts = ALL_TRIPLES(case, pick(seed)["winner"])
        s = np.load(folder / "screen" / f"case-{seed}.npz")
        rank = np.empty(len(ts), dtype=int)
        rank[order(s["acc"], s["cost"])] = np.arange(1, len(ts) + 1)
        at = {t: rank[j] for j, t in enumerate(ts)}
        true_key = next((t for t in ts if len(ev.t3.hits(t, case["faults"], case["width"])) == 3), None)
        perfect = [int(at[tuple(tuple(p) for p in t)]) for t in rows[seed]["perfect"]]
        out[str(seed)] = {"perfect_ranks": sorted(perfect), "true_rank": None if true_key is None else int(at[true_key]),
                          "searched": len(ts), "screen_seconds": round(float(s["seconds"]), 1)}
    return out


def score(folder):
    rows = {r["seed"]: r for r in json.loads(RUN93.read_text()) if r["seed"] in SEEDS}
    arms = {"keep-one (#93)": {s: tuple(rows[s]["every_winner"]) for s in SEEDS},
            "pick (#93)": {s: (rows[s]["pick"]["disagreement"], rows[s]["pick"]["faults_found"]) for s in SEEDS}}
    runs = {}
    for arm in ARMS:
        got = {s: json.loads((folder / arm / f"case-{s}.repair.json").read_text()) for s in SEEDS
               if (folder / arm / f"case-{s}.repair.json").exists()}
        if len(got) == len(SEEDS):
            runs[arm] = got
            arms[arm] = {s: tuple(got[s]["every_winner"]) for s in SEEDS}
    rank = ranks(folder, rows) if all((folder / "screen" / f"case-{s}.npz").exists() for s in SEEDS) else {}
    hours = {"keep-one (#93)": sum(rows[s]["seconds"] for s in SEEDS) / 3600}
    for arm, got in runs.items():
        extra = sum(rank[str(s)]["screen_seconds"] for s in SEEDS) if arm == "screened" else 0
        hours[arm] = (sum(r["seconds"] for r in got.values()) + extra) / 3600
    base = arms["keep-one (#93)"]
    h16 = {}
    rows90 = {r["seed"]: r for r in json.loads((EVIDENCE / "fresh-end" / "fresh-end.json").read_text())}
    for arm in ARMS:
        got = {s: json.loads((folder / f"h16-{arm}" / f"case-{s}.repair.json").read_text()) for s in H16
               if (folder / f"h16-{arm}" / f"case-{s}.repair.json").exists()}
        if len(got) == len(H16):
            h16[arm] = {str(s): got[s]["every_winner"] for s in H16}
            extra = sum(float(np.load(folder / "screen" / f"case-{s}.npz")["seconds"]) for s in H16) if arm == "screened" else 0
            h16[arm + "_core_hours"] = (sum(r["seconds"] for r in got.values()) + extra) / 3600
    if h16:
        h16["keep-one (#90)"] = {str(s): rows90[s]["every_winner"] for s in H16}
        h16["pick (#90)"] = {str(s): [rows90[s]["pick"]["disagreement"], rows90[s]["pick"]["faults_found"]] for s in H16}
        h16["keep-one (#90)_core_hours"] = sum(rows90[s]["seconds"] for s in H16) / 3600
    return {
        "seeds": list(SEEDS), "width": w.WIDTH, "coarse_points": COARSE, "top": TOP,
        **{name: fe.tally(d) for name, d in arms.items()},
        "vs_keep_one": {arm: fe.moves(list(SEEDS), base, arms[arm]) for arm in runs},
        "same_network_as_keep_one": {arm: sorted(s for s in SEEDS if arms[arm][s] == base[s]) for arm in runs},
        "candidates": {arm: {str(s): len(got[s]["perfect"]) for s in SEEDS} for arm, got in runs.items()}
        | {"keep-one (#93)": {str(s): len(rows[s]["perfect"]) for s in SEEDS}},
        "searched": {arm: sum(got[s]["searched"] for s in SEEDS) for arm, got in runs.items()},
        "screen": rank,
        "perfect_within": {str(n): [sum(r <= n for r in v["perfect_ranks"]) for v in rank.values()] for n in RANKS}
        if rank else {},
        "perfect_total": [len(v["perfect_ranks"]) for v in rank.values()] if rank else [],
        "core_hours": hours,
        "width_16": h16,
        "per_case": {str(s): {name: arms[name][s] for name in arms} for s in SEEDS}}


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--screen", type=Path)
    p.add_argument("--arm", choices=ARMS)
    p.add_argument("--output", type=Path)
    p.add_argument("--workers", type=int, default=1)
    p.add_argument("--only", type=int, nargs="*")
    p.add_argument("--width-16", action="store_true", help="run the arm on #90's keep-one cases at H = 16")
    p.add_argument("--score", type=Path)
    a = p.parse_args()
    if a.score:
        result = score(a.score)
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / "check.json").write_text(json.dumps(result, indent=1) + "\n")
        print(json.dumps({key: v for key, v in result.items() if key not in ("per_case", "screen")}, indent=1))
        return
    seeds = a.only or (H16 if a.width_16 else SEEDS)
    if a.width_16:
        width_16()
    if a.screen:
        (a.screen / "screen").mkdir(parents=True, exist_ok=True)
        with Pool(a.workers) as pool:
            for s in pool.imap_unordered(screen, [(s, a.screen) for s in seeds]):
                print("screened", s, time.strftime("%H:%M:%S"), flush=True)
        print("finished", flush=True)
        return
    k.cr.install("columns")
    k.br.install()
    pfit.install()
    install(a.arm, a.output)
    out = a.output / (f"h16-{a.arm}" if a.width_16 else a.arm)
    out.mkdir(parents=True, exist_ok=True)
    jobs = [(s, pick(s), out) for s in seeds]
    with Pool(a.workers) as pool:  # forked after the installs above
        for s in pool.imap_unordered(fe.repair, jobs):
            print("done", a.arm, s, time.strftime("%H:%M:%S"), flush=True)
    print("finished", flush=True)


if __name__ == "__main__":
    main()
