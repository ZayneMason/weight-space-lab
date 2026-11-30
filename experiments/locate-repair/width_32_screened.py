"""Run the repair with the screened keep-one search on 50 fresh seeds at width 32 (roadmap #95).

#94 adopted one change to the fixed order of #92 and #93: where the pick misses one of #65's final labels, the
keep-one search fits only the ``TOP`` (2,000) triples that a coarse 7-point grid ranks best, not all of them. This runs
``width_32.py`` with that change, fixed in advance, on seeds 250 to 299, which nothing has been run on at H = 32, with
its own evidence folder. A gated case's ``searched`` is the 2,000 refitted; its ``search_seconds`` include the screen.

    python experiments/locate-repair/width_32_screened.py --output runs/w95 --part 0 --parts 4    # first part
    python experiments/locate-repair/width_32_screened.py --repair runs/w95 --workers 4           # search, duel, line
    python experiments/locate-repair/width_32_screened.py --score runs/w95
    python experiments/locate-repair/width_32_screened.py --ranks runs/w95 --workers 4         # true triple's screen rank

``--ranks`` reruns the coarse screen on each gated case and writes where the true triple ranks (several triples count
as true where a weight has an equivalent twin; the best rank is the one that decides whether the screen keeps it).
"""

import json
from multiprocessing import Pool
from pathlib import Path
import sys
import time

import numpy as np

import cheap_keep_one as ck  # builds every case at H = 32
import early_values as ev
import keep_one as k
import width_32 as w
from wide_compare import EVIDENCE

w.NAME = "width-32-screened"
w.OUT = EVIDENCE / w.NAME
w.SEEDS = tuple(range(250, 300))
k.SOURCES[200] = w.OUT


def screened(case, winner):
    """#94's screened keep-one list: every keep-one triple scored by one coarse grid, the best ``ck.TOP`` kept in the
    keep-one search's own order."""
    ts = ck.ALL_TRIPLES(case, winner)
    _, x, y = k.load(case["seed"])
    acc = np.empty(len(ts))
    cost = np.empty(len(ts))
    for j, t in enumerate(ts):
        (acc[j], negative), _ = ev.t3.fit_triple(case, x, y, t, ck.COARSE)
        cost[j] = -negative
    return [ts[j] for j in np.sort(ck.order(acc, cost)[:ck.TOP])]


k.triples = screened


def rank(args):
    seed, folder = args
    case, x, y = k.load(seed)
    winner = w.fe.pick_of(json.loads((folder / f"case-{seed}.json").read_text()))["winner"]
    ts = ck.ALL_TRIPLES(case, winner)
    acc = np.empty(len(ts))
    cost = np.empty(len(ts))
    start = time.perf_counter()
    for j, t in enumerate(ts):
        (acc[j], negative), _ = ev.t3.fit_triple(case, x, y, t, ck.COARSE)
        cost[j] = -negative
    at = np.empty(len(ts), dtype=int)
    at[ck.order(acc, cost)] = np.arange(1, len(ts) + 1)
    true = sorted(int(at[j]) for j, t in enumerate(ts) if len(ev.t3.hits(t, case["faults"], case["width"])) == 3)
    return seed, {"true_ranks": true, "searched": len(ts), "kept": ck.TOP,
                  "screen_seconds": round(time.perf_counter() - start, 1)}


def ranks(folder, workers):
    gated = json.loads((w.OUT / "check.json").read_text())["keep_one"]
    with Pool(workers) as pool:
        out = dict(pool.imap_unordered(rank, [(s, folder) for s in gated]))
    result = {str(s): out[s] for s in gated}
    (w.OUT / "screen.json").write_text(json.dumps(result, indent=1) + "\n")
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    if "--ranks" in sys.argv:
        i = sys.argv.index("--ranks")
        workers = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 1
        ranks(Path(sys.argv[i + 1]), workers)
    else:
        w.main()
