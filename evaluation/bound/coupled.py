"""Minimum peak push through rectangular windows at fixed ticks.

    python evaluation/bound/coupled.py --jumps 1,10 8:2:1 17:0:5

The command uses separate.py's stone windows without optional resets.
Use bends.Leg for other schedules. Each window is (center, half_width), both
(x, z) pairs in blocks. Use integers or Fractions for exact bounds. Start
at rest at the origin. Only the prescribed drags can discard speed.

A numerical solve suggests both a trajectory and prices. bracket() checks
them with rational arithmetic. See FINDINGS.md for the reduction.
"""

from dataclasses import dataclass
from fractions import Fraction as Q

import numpy as np
from bends import Leg, bends, dot
from scipy.linalg import solveh_banded
from scipy.sparse import csr_matrix, diags, hstack, kron
from separate import RADIUS, UNIT, arguments
from steering import norm


def operator(legs, widths):
    """Map push vectors and signed fractions of the box widths to bends."""
    m = len(legs)
    ends = np.cumsum([0] + [len(s.here) for s in legs])
    shift = diags(np.ones(m - 1), -1, shape=(m, m), format="csr")

    def rows(terms):
        return csr_matrix(
            (np.array(terms, float), np.arange(ends[-1]), ends), shape=(m, ends[-1])
        )

    pushes = rows([x for s in legs for x in s.here]) + shift @ rows(
        [x for s in legs for x in s.following]
    )
    # A chord is a difference of positions. A bend is a difference of chords.
    identity = diags(np.ones(m), 0)
    chord = diags([float(1 / s.carry) for s in legs], 0) @ (identity - shift)
    position = (identity - shift @ diags([float(s.drag) for s in legs], 0)) @ chord
    return hstack(
        [
            kron(pushes, np.eye(2)),
            -kron(position, np.eye(2)) @ diags(widths.ravel(), 0),
        ],
        format="csr",
    )


def banded(matrix, rhs):
    """Two axes per bend. Only a box can couple bends two apart, on one axis."""
    entries = matrix.tocoo()
    i, j = entries.row, entries.col
    lower = i >= j
    band = np.zeros((min(5, len(rhs)), len(rhs)))
    band[(i - j)[lower], j[lower]] = entries.data[lower]
    return solveh_banded(band, rhs, lower=True)


@dataclass
class Bounds:
    lower: Q
    upper: Q
    controls: list
    prices: list


def bracket(legs, windows, x, prices):
    """Any proposals work. Neither a stopping test nor a small residual proves feasibility."""
    weights = []
    controls = []
    peak = need = cost = 0
    cursor = 0
    previous = [0, 0]
    positions = [[0], [0]]
    offsets = x[-2 * len(legs) :].reshape(-1, 2)
    for (center, width), y in zip(windows, offsets, strict=True):
        for j in range(2):
            positions[j].append(center[j] + width[j] * max(-1, min(1, Q(y[j]))))
    targets = zip(*(bends(legs, points) for points in positions), strict=True)
    p = [tuple(map(Q, pair)) for pair in prices.reshape(-1, 2)] + [(0, 0)]
    chord = [
        tuple((a - s.drag * b) / s.carry for a, b in zip(p[i], p[i + 1]))
        for i, s in enumerate(legs)
    ]
    chord.append((0, 0))
    for i, (leg, (center, width), target) in enumerate(
        zip(legs, windows, targets, strict=True)
    ):
        # Charge each window its least possible score, and each disc its most.
        weight = tuple(a - b for a, b in zip(chord[i], chord[i + 1]))
        weights.append(weight)
        need += dot(weight, center) - dot(map(abs, weight), width)
        for h, q in zip(leg.here, leg.following, strict=True):
            cost += norm(*(h * a + q * b for a, b in zip(p[i], p[i + 1])))

        # The first push never contributes to the following bend. Repair
        # the equality exactly, then measure how much push was really used.
        axes = []
        end = cursor + 2 * len(leg.here)
        for j in range(2):
            u = list(map(Q, x[cursor + j : end : 2]))
            u[0] += (target[j] - previous[j] - dot(leg.here, u)) / leg.here[0]
            previous[j] = dot(leg.following, u)
            axes.append(u)
        cursor = end
        for pair in zip(*axes, strict=True):
            controls.append(pair)
            peak = max(peak, norm(*pair))
    return Bounds(max(Q(0), need / cost) if cost else Q(0), peak, controls, weights)


class Chain:
    def __init__(self, legs, windows):
        self.legs = legs
        self.windows = [(tuple(map(Q, c)), tuple(map(Q, w))) for c, w in windows]
        if not legs or len(legs) != len(self.windows):
            raise ValueError("need one window per leg")
        centers, widths = zip(*self.windows)
        if any(len(pair) != 2 for pair in (*centers, *widths)):
            raise ValueError("expected two horizontal coordinates")
        if any(w < 0 for pair in widths for w in pair):
            raise ValueError("negative half width")
        self.A = operator(legs, np.asarray(widths, float))
        self.n = self.A.shape[1] - 2 * len(legs)
        self.target = np.array(
            [bends(legs, [0, *p]) for p in zip(*centers)], float
        ).T.ravel()

    def seed(self):
        """Reach each center independently, allowing as much strength as necessary."""
        x = np.zeros(self.A.shape[1])
        gain = [float(a) for leg in self.legs for a in leg.isolate()]
        demand = np.repeat(
            self.target.reshape(-1, 2), [len(s.here) for s in self.legs], axis=0
        )
        x[: self.n] = (np.array(gain)[:, None] * demand).ravel()
        return x

    def bounds(self, tolerance=1e-6):
        """Return a checked interval. The tolerance only guides the numerical search."""
        x, p = self.solve(tolerance)
        return bracket(self.legs, self.windows, x, p)

    def square(self, x):
        """Repeat each squared length for both coordinates. Box axes are separate."""
        n = self.n
        return np.r_[np.repeat(x[:n:2] ** 2 + x[1:n:2] ** 2, 2), x[n:] ** 2]

    def slack(self, r, x):
        s = -self.square(x)
        s[: self.n] += r * r
        s[self.n :] += 1
        return s

    def barrier(self, s):
        return -np.log(s[: self.n : 2]).sum() - np.log(s[self.n :]).sum()

    def solve(self, tolerance=1e-6, *, start=None, reward=None):
        """Minimize radius, or hold it at one and maximize a linear push reward.

        Use a log barrier on each disc and each window coordinate. Eliminate
        independent pushes and offsets before solving for the bend prices.
        The optional second pass encourages full-length pushes. It can fail.
        """
        A, n = self.A, self.n
        if reward is None:
            x = self.seed()
            rho = max(1.3 * np.sqrt(self.square(x).max()), 0.1)
            mu = rho / n
        else:
            x = start
            rho = mu = 1.0
            if np.min(self.slack(rho, x)) <= 0:
                raise ValueError("need an interior starting point")
        prices = np.zeros_like(self.target)
        lower = 0
        for _ in range(120):
            s = self.slack(rho, x)
            d = s + 2 * self.square(x)
            # Inverse Hessian at fixed radius. Each push has one 2x2 block.
            diag = s * (0.5 - x * x / d)
            off = np.zeros(len(x) - 1)
            off[:n:2] = -s[:n:2] * x[:n:2] * x[1:n:2] / d[:n:2]
            M = diags([off, diag, off], [-1, 0, 1], format="csr")
            S = A @ M @ A.T
            # z is the inverse Hessian times the gradient in x.
            z = s * x / d
            if reward is not None:
                z -= M @ reward / mu
            rhs = self.target + A @ (z - x)
            try:
                if reward is None:
                    # One shared radius adds one row and column. Eliminate it
                    # with two right-hand sides of the same banded system.
                    w = 2 * rho * x / d
                    w[n:] = 0
                    beta = (1 / d[:n]).sum()
                    c = A @ w
                    base, response = banded(S, np.column_stack([rhs, c])).T
                    dr = (rho * beta - 1 / mu + c @ base) / (beta + c @ response)
                    p = base - response * dr
                    q = A.T @ p
                    dx = M @ q + w * dr - z
                    change = dr / mu
                    slope = (2 * x / s) @ dx + change - rho * (1 / s[:n]).sum() * dr
                    cost = np.hypot(q[:n:2], q[1:n:2]).sum()
                    value = (self.target @ p - abs(q[n:]).sum()) / cost if cost else 0
                    if value > lower:
                        lower, prices = value, p
                    if np.sqrt(self.square(x)[:n].max()) - lower < tolerance:
                        break
                else:
                    dr = 0
                    p = banded(S, rhs)
                    dx = M @ (A.T @ p) - z
                    change = -(reward @ dx) / mu
                    slope = (2 * x / s) @ dx + change
                    if np.sqrt(self.square(x)[:n].min()) > 1 - tolerance or mu < 1e-7:
                        break
            except np.linalg.LinAlgError:
                break
            # Near the current barrier minimum, reduce its weight.
            if -slope < 0.1:
                mu *= 0.2
                continue
            alpha = 1
            while alpha > 1e-12:
                y = x + alpha * dx
                sn = self.slack(rho + alpha * dr, y)
                if (
                    rho + alpha * dr > 0
                    and sn.min() > 0
                    and (
                        alpha * change + self.barrier(sn) - self.barrier(s)
                        < 0.01 * alpha * slope
                    )
                ):
                    break
                alpha *= 0.5
            else:
                break
            rho += alpha * dr
            x = y
        return x, prices


def main():
    steps, contacts = arguments(__doc__)
    legs, windows = [], []
    start = 0
    for tick, x, z in contacts:
        legs.append(Leg.from_ticks(steps[start:tick]))
        windows.append(((x, z), (Q(RADIUS, UNIT),) * 2))
        start = tick
    result = Chain(legs, windows).bounds()
    scale = 10**8

    def decimal(value):
        return f"{value // scale}.{value % scale:08d}"

    lo = result.lower * scale // 1
    hi = -(-result.upper * scale // 1)
    print(f"{decimal(lo)} <= minimum peak strength <= {decimal(hi)}")
    if result.lower > 1:
        print("excluded without resets")
    elif result.upper <= 1:
        print("fits the prescribed horizontal windows without resets")
    else:
        print("inconclusive")


if __name__ == "__main__":
    main()
