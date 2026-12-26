"""Turn a Row schedule into replayed Minecraft inputs, a few jumps at a time.

Requires NumPy, SciPy and //evaluation/plan. All files are ordinary
stone rows along +X. A failed fit is inconclusive.
"""

from math import degrees
from subprocess import check_output

import numpy as np
from contact_fit import PLAN, dbl, objective
from scipy.optimize import minimize


def fit(path, row, schedule):
    """Return a key sequence reaching the goal at the scheduled time."""
    ticks, legs = schedule
    moves = [move for leg in legs for move in row.moves(leg)]
    jump = np.array([(k, r) == row.jump for k, r, _, _ in moves])
    ground = np.array([(k, r) != row.air for k, r, _, _ in moves])
    cap = np.full((ticks + 1, 2, 2), np.inf)
    for i, (_, _, lo, hi) in enumerate(moves, 1):
        cap[i, 0] = [-lo, hi]
        if lo != -np.inf and hi != np.inf:
            cap[i, 1] = [row.rim, row.rim]

    word = []
    origin = []
    p = v = np.zeros(2)
    while len(word) < ticks:
        start = len(word)
        stop = min(ticks, start + 160)
        part = slice(start, stop)
        count = stop - start if stop == ticks else 80
        # The free motion from this actual arrival translates every
        # gate. The heading derivatives stay exactly as at spawn.
        drag = np.where(ground[part][:-1], float(row.run[0]), float(row.air[0]))
        free = p + np.outer(np.cumprod(np.r_[1, drag]).cumsum(), v)
        gates = cap[start : stop + 1].copy()
        gates[1:, :, 0] += free
        gates[1:, :, 1] -= free
        loss = objective(jump[part], ground[part], gates, [], 0.012)
        for bend in (0.55, -0.55, 1.1, -1.1):
            res = minimize(
                loss,
                bend * (-1.0) ** np.arange(stop - start),
                jac=True,
                method="L-BFGS-B",
                options={"maxiter": 160, "ftol": 1e-13, "gtol": 1e-7},
            )
            keys = [
                ("wrj" if j else "war")
                + str(
                    round((degrees(q) - (90 if j else 45)) * 65536 / 360) * 360 / 65536
                )
                for q, j in zip(res.x, jump[part], strict=True)
            ]
            trace = check_output(
                [PLAN, path, *origin, "--replay", ",".join(keys)], text=True
            )
            rows = [x.split() for x in trace.splitlines()]
            if len(rows) != len(keys) or any(
                (r[7] == "1") != g
                for r, g in zip(rows[:-1], ground[start + 1 : stop], strict=True)
            ):
                continue
            if any(
                (r[10] == "1") != (start + i == ticks) for i, r in enumerate(rows, 1)
            ):
                continue
            # Keep the overlap provisional. The replay hands off motion,
            # flags and the full memory even if we split in midair.
            last = rows[count - 1]
            origin = ["--from", " ".join(last[1:10] + last[11:12])]
            p = np.array([dbl(last[i]) - 0.5 for i in (1, 3)])
            v = np.array([dbl(last[i]) for i in (4, 6)])
            word += keys[:count]
            break
        else:
            return None
    return ",".join(word)
