"""Price a DAG of free horizontal flights backwards. See FINDINGS.md.

Each site has a finite net in position and speed. The inner pass gives
controls. The outer pass also allows for the distance to the net. Both
use floats, including hull construction and comparisons.
"""

from dataclasses import dataclass

import numpy as np
from bends import Leg
from scipy.spatial import ConvexHull


def support(h, q, normals):
    """Support points for the slice Im(a) = 0, where a = h u and b = q u.

    A price (x, y, z) on (Re a, Re b, Im b) can add any price on
    Im a. Minimize the full support over that price. Its derivative is
    Im a, so bracket a zero between the first and last sign changes.
    """
    x, y, z = normals.T[:, :, None]
    real = x * h + y * q
    roots = -z * q / h
    lo, hi = roots.min(axis=1, keepdims=True), roots.max(axis=1, keepdims=True)
    for _ in range(52):
        mid = (lo + hi) / 2
        imag = mid * h + z * q
        positive = (h * imag / np.maximum(np.hypot(real, imag), 1e-30)).sum(
            axis=1, keepdims=True
        ) > 0
        lo, hi = np.where(positive, lo, mid), np.where(positive, mid, hi)

    prices = real + 1j * imag
    u = prices / np.maximum(abs(prices), 1e-30)
    # At a kink one push can be free. Use it to enforce the slice.
    rows = np.arange(len(u))
    j = abs(prices).argmin(axis=1)
    u[rows, j] -= 1j * (u.imag @ h) / h[j]
    u /= np.maximum(abs(u).max(axis=1, keepdims=True), 1)
    points = np.column_stack((u.real @ h, u.real @ q, u.imag @ q))
    return points, u, mid.ravel(), abs(prices).sum(axis=1)


class Flight:
    """Compile a single drag and push schedule, independent of the course."""

    def __init__(self, ticks, tolerance=0.025):
        if len(ticks) < 2 or any(k <= 0 for k, _ in ticks) or tolerance <= 0:
            raise ValueError("need two or more moves, positive drags and tolerance")
        leg = Leg.from_ticks(ticks)
        self.ticks = tuple(ticks)
        self.carry = float(leg.carry)
        self.drag = float(leg.drag)
        h, q = np.array([leg.here, leg.following], float)
        self.h, self.q = h.sum(), q.sum()
        h /= self.h
        q /= self.q
        points, controls, _, _ = support(h, q, np.r_[np.eye(3), -np.eye(3)])
        for _ in range(25):
            hull = ConvexHull(points)
            normals = hull.equations[:, :3] / -hull.equations[:, 3:]
            p, u, price, bound = support(h, q, normals)
            bad = bound > 1 + tolerance
            if not bad.any():
                break
            points = np.vstack((points, p[bad]))
            controls = np.vstack((controls, u[bad]))
        else:
            raise ArithmeticError("flight hull did not converge")
        self.normals = normals
        self.bound = bound
        self.points = points[hull.simplices]
        self.controls = controls[hull.simplices]
        x, y, z = normals.T
        # Full prices on unscaled demand and outgoing residual.
        self.a = (x + 1j * price) / self.h
        self.b = (y + 1j * z) / self.q

    def rounding(self, start, end):
        """Worst increase in each face score from rounding both endpoints."""
        distance = (start.dp + end.dp) / self.carry
        return (
            abs(self.a - self.drag * self.b) * distance
            + abs(self.a) * start.dv
            + abs(self.b) * end.dv
        )

    def outer(self, start, end):
        """Relax each facet for rounding both endpoints to their nets."""
        return self.normals / (self.bound + self.rounding(start, end))[:, None]

    def residual(self, p, v, y, w):
        d = (y - p) / self.carry
        a = (d - v) / self.h
        b = (w - self.drag * d) / self.q
        rotation = np.divide(
            a, abs(a), out=np.ones_like(a, dtype=complex), where=abs(a) > 0
        )
        t = b * rotation.conj()
        return np.stack((abs(a), t.real, t.imag), axis=-1), rotation

    def witness(self, p, v, y, w):
        """Recover tick controls by interpolating one triangle and the origin."""
        r, rotation = self.residual(p, v, y, w)
        scores = self.normals @ r
        peak = scores.max()
        if peak > 1 + 1e-10:
            raise ValueError("outside the inner hull")
        # Qhull may triangulate a flat face. Use a triangle containing the ray.
        for i in np.flatnonzero(scores >= peak - 1e-12):
            weights = np.linalg.solve(self.points[i].T, r)
            if weights.min() >= -1e-10:
                return rotation * (weights @ self.controls[i])
        raise ArithmeticError("lost a face of the flight hull")


@dataclass
class Net:
    """Every allowed state has one sample within BOTH Euclidean errors."""

    p: np.ndarray
    v: np.ndarray
    dp: float = 0
    dv: float = 0

    @classmethod
    def point(cls, p, v):
        return cls(np.array([p], complex), np.array([v], complex))

    @classmethod
    def box(cls, center, radius, speed, places, speeds):
        """Squares with component half-widths radius and speed. Include the rims."""

        def square(r, n):
            if n < 2 or r < 0:
                raise ValueError("need at least two samples and a nonnegative radius")
            line = np.linspace(-r, r, n)
            return (line[:, None] + 1j * line).ravel(), np.sqrt(2) * r / (n - 1)

        p, dp = square(radius, places)
        v, dv = square(speed, speeds)
        return cls(np.repeat(p + center, len(v)), np.tile(v, len(p)), dp, dv)


def first(flight, source, target, rows, cols, outer):
    """For every source row return its first affordable successor in price order."""
    normals = flight.outer(source, target) if outer else flight.normals
    found = np.full(len(rows), -1)
    todo = np.arange(len(rows))
    # Most states can use a cheap ending. Grow the batch only for the rest.
    offset = 0
    while offset < len(cols) and len(todo):
        end = min(len(cols), 2 * offset + 2, offset + 128)
        j = cols[offset:end]
        i = rows[todo, None]
        d = (target.p[j] - source.p[i]) / flight.carry
        extra = (source.dp + target.dp) / flight.carry if outer else 0
        ok = abs(d - source.v[i]) <= flight.h + extra + (source.dv if outer else 0)
        ok &= abs(target.v[j] - flight.drag * d) <= (
            flight.q + flight.drag * extra + (target.dv if outer else 0)
        )
        a, b = np.nonzero(ok)
        # Bound temporary storage even on a fine mesh.
        for k in range(0, len(a), 2048):
            r, c = a[k : k + 2048], b[k : k + 2048]
            s, t = rows[todo[r]], j[c]
            points, _ = flight.residual(
                source.p[s], source.v[s], target.p[t], target.v[t]
            )
            ok[r, c] = (points @ normals.T).max(axis=1) <= 1
        hit = ok.any(axis=1)
        found[todo[hit]] = j[ok[hit].argmax(axis=1)]
        todo = todo[~hit]
        offset = end
    return found


@dataclass
class Table:
    nets: list
    costs: list
    links: list
    outer: bool
    outgoing: list

    def query(self, i, source):
        """Price any batch of legal arrivals at i, keeping all later tables."""
        costs = np.full(len(source.p), np.inf)
        links = [None] * len(costs)
        if i == len(self.nets) - 1:
            costs[:] = 0
        for j, flight in self.outgoing[i]:
            n = len(flight.ticks)
            prices = self.costs[j] + n
            cols = np.flatnonzero(prices < costs.max())
            if not len(cols):
                continue
            cols = cols[np.argsort(prices[cols], kind="stable")]
            rows = np.flatnonzero(costs > prices[cols[0]])
            selected = first(flight, source, self.nets[j], rows, cols, self.outer)
            for row, col in zip(rows, selected):
                if col >= 0 and costs[row] > prices[col]:
                    costs[row] = prices[col]
                    links[row] = j, col, flight
        return costs, links

    def trace(self, i=0, row=0, source=None):
        if self.outer:
            raise ValueError("the relaxed table cannot supply controls")
        if source is None:
            source, links = self.nets[i], self.links[i]
        else:
            _, links = self.query(i, source)
        while i < len(self.nets) - 1:
            if links[row] is None:
                raise ValueError("no sampled route")
            j, col, flight = links[row]
            end = self.nets[j]
            yield (
                j,
                col,
                flight,
                flight.witness(source.p[row], source.v[row], end.p[col], end.v[col]),
            )
            source, links = end, self.links[j]
            i, row = j, col


def backward(nets, edges, outer=False):
    """Edges (start, end, Flight) in a DAG numbered in topological order.

    Different durations and parallel edges are allowed. The last site is
    the goal. No merging of controls or speeds across different endings.
    """
    outgoing = [[] for _ in nets]
    for i, j, flight in edges:
        if not 0 <= i < j < len(nets):
            raise ValueError("expected forward edges")
        outgoing[i].append((j, flight))
    table = Table(nets, [None] * len(nets), [None] * len(nets), outer, outgoing)
    for i in reversed(range(len(nets))):
        table.costs[i], table.links[i] = table.query(i, nets[i])
    return table
