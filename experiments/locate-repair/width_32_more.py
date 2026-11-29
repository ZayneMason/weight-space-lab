"""Run the fixed repair on 38 more fresh seeds at width 32 (roadmap #93).

#92 ran #90's fixed order on #60's 12 seeds at H = 32 (12 of 12 under the 0.01% line, 9 exact), too few for a rate.
This runs ``width_32.py`` unchanged on seeds 212 to 249, which nothing has been run on at H = 32, with its own
evidence folder; the score adds #92's 12 for 50 in all.

    python experiments/locate-repair/width_32_more.py --output runs/w93 --part 0 --parts 4    # first part
    python experiments/locate-repair/width_32_more.py --repair runs/w93 --workers 4           # search, duel, line step
    python experiments/locate-repair/width_32_more.py --score runs/w93
"""

import keep_one as k
import width_32 as w
from wide_compare import EVIDENCE

w.NAME = "width-32-more"
w.OUT = EVIDENCE / w.NAME
w.SEEDS = tuple(range(212, 250))
k.SOURCES[200] = w.OUT

if __name__ == "__main__":
    w.main()
