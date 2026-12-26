"""Cheapest path through branching horizontal windows using local dual cuts.

Each edge spells its displacement, endpoint box widths and tick schedule.
A proved failure becomes a forbidden substring, even after translation or
a different approach. See FRAGMENTS.md for the finite-memory bound.
"""

from collections import deque
from dataclasses import dataclass
from fractions import Fraction as Q
from functools import cache
from heapq import heappop, heappush
from itertools import count

import numpy as np
from bends import Leg, dot
from coupled import Chain, bracket
from steering import norm

ZERO = (Q(0), Q(0))


@cache
def motion(ticks):
    return Leg.from_ticks(ticks)


@dataclass(frozen=True)
class Letter:
    ticks: tuple
    delta: tuple
    before: tuple
    after: tuple

    @property
    def leg(self):
        return motion(self.ticks)


def graph(boxes, edges):
    """Number sites from zero (start at rest) to the last (goal)."""
    if boxes[0] != (ZERO, ZERO):
        raise ValueError("expected a fixed origin")
    out = [[] for _ in boxes]
    for i, j, ticks in edges:
        (a, r), (b, s) = boxes[i], boxes[j]
        if not ticks or any(x < 0 for x in (*r, *s)):
            raise ValueError("bad flight or window")
        delta = tuple(Q(y) - Q(x) for x, y in zip(a, b, strict=True))
        out[i].append(
            (j, Letter(tuple(ticks), delta, tuple(map(Q, r)), tuple(map(Q, s))))
        )
    return out


def margins(word, prices):
    """Required score and upper bound on the score of unit pushes.

    The first price must vanish for an unanchored word. This removes all
    dependence on the incoming speed. Pay also for the uncertain first box.
    """
    need = cost = 0
    previous = ZERO
    for i, letter in enumerate(word):
        p = prices[i]
        q = prices[i + 1] if i + 1 < len(prices) else ZERO
        leg = letter.leg
        d = tuple((a - leg.drag * b) / leg.carry for a, b in zip(p, q))
        need += dot(letter.delta, d)
        need -= dot(letter.before, (abs(a - b) for a, b in zip(d, previous)))
        for h, r in zip(leg.here, leg.following):
            cost += norm(*(h * a + r * b for a, b in zip(p, q)))
        previous = d
    return need - dot(word[-1].after, map(abs, previous)), cost


@dataclass(frozen=True)
class Cut:
    word: tuple
    prices: tuple

    def verified(self):
        if not self.word or len(self.prices) != len(self.word):
            return False
        if self.prices[0] != ZERO and self.word[0].before != ZERO:
            return False
        need, cost = margins(self.word, self.prices)
        return need > cost

    @property
    def pattern(self):
        # A nonzero initial price needs the known initial speed.
        return (() if self.prices[0] == ZERO else (None,)) + self.word


def extract(word, prices):
    """Find short violating spans, checking every proposed cut exactly."""
    n = len(word)
    p = prices.reshape(-1, 2)
    # A price interacts with at most its next two neighbors. Summing all
    # terms by their first and last nonzero input gives a range sum for any
    # substring, via inclusion and exclusion on intervals of length 1,2,3.
    a = np.array([float(e.leg.carry) for e in word])[:, None]
    b = np.array([float(e.leg.drag) for e in word])[:, None]
    delta = np.array([e.delta for e in word], float)
    widths = np.array([word[0].before] + [e.after for e in word], float)
    right = p / a
    left = np.zeros_like(right)
    left[:-1] = -b[:-1] * p[1:] / a[:-1]
    h = np.array([float(sum(e.leg.here)) for e in word])
    q = np.array([float(sum(e.leg.following)) for e in word])
    length = np.linalg.norm(p, axis=1)
    paired = np.array(
        [
            sum(
                abs(float(h) * u + float(q) * v)
                for h, q in zip(e.leg.here, e.leg.following)
            )
            for e, u, v in zip(word, p[:, 0] + 1j * p[:, 1], p[1:, 0] + 1j * p[1:, 1])
        ]
    )
    # Scores for the linear part and each isolated price's push cost.
    one = (delta * right).sum(axis=1) - h * length
    one[1:] += (delta[:-1] * left[:-1]).sum(axis=1) - q[:-1] * length[1:]
    two = h[:-1] * length[:-1] + q[:-1] * length[1:] - paired
    # At each box, coefficients of p_i, p_(i+1), p_(i+2), respectively.
    x = np.vstack(([0, 0], right))
    y = np.vstack(([0, 0], left)) - np.vstack((right, [0, 0]))
    z = -np.vstack((left, [0, 0]))

    def penalty(t):
        return (widths * np.abs(t)).sum(axis=1)

    one -= penalty(x)[1:] + penalty(y)[:-1]
    one[1:] -= penalty(z)[:-2]
    two += (penalty(x) + penalty(y) - penalty(x + y))[1:-1]
    two += (penalty(y) + penalty(z) - penalty(y + z))[:-2]
    three = (penalty(x + y) + penalty(y + z) - penalty(y) - penalty(x + y + z))[1:-2]

    def cumulative(a):
        return np.r_[0.0, np.cumsum(a)]

    s, t, u = map(cumulative, (one, two, three))
    scale = length.max()
    # For [i,j) of length >= 2 the gain separates as A(j) - B(i).
    # The deque holds increasing B. A later, cheaper start dominates
    # an earlier one. Drop a successful start at its first possible end.
    candidates = [(1, i) for i in np.flatnonzero(one > 1e-12 * scale)]
    starts = deque()
    for j in range(2, n + 1):
        i = j - 2
        before = s[i] + t[i] + u[i]
        while starts and starts[-1][0] >= before:
            starts.pop()
        starts.append((before, i))
        after = s[j] + t[j - 1] + u[j - 2]
        while starts and starts[0][0] < after - 1e-12 * scale:
            _, i = starts.popleft()
            candidates.append((j - i, i))
    found = []
    patterns = set()
    covered = np.zeros(n, dtype=bool)
    for w, i in sorted(candidates):
        if found and w > 2 * len(found[0].word):
            break
        j = i + w
        a = max(0, i - 1)
        if covered[a:j].any():
            continue
        part = p[i:j]
        unit = np.max(np.abs(part))
        if not unit:
            continue
        values = tuple(tuple(map(int, row)) for row in np.rint(10**12 * part / unit))
        if i:
            values = (ZERO,) + values
        cut = Cut(word[a:j], values)
        if cut.pattern in patterns:
            covered[a:j] = True
        elif cut.verified():
            patterns.add(cut.pattern)
            found.append(cut)
            covered[a:j] = True
    if not found:
        full = Cut(word, tuple(tuple(map(Q, row)) for row in p))
        if full.verified():
            found.append(full)
    return found


class Matcher:
    """Aho-Corasick with a dead state for any forbidden suffix."""

    def __init__(self, cuts):
        self.edges = [{}]
        self.dead = set()
        for cut in cuts:
            i = 0
            for e in cut.pattern:
                if e not in self.edges[i]:
                    self.edges[i][e] = len(self.edges)
                    self.edges.append({})
                i = self.edges[i][e]
            self.dead.add(i)
        self.fail = [0] * len(self.edges)
        queue = deque(self.edges[0].values())
        while queue:
            i = queue.popleft()
            for e, j in self.edges[i].items():
                f = self.transition(self.fail[i], e)
                self.fail[j] = f
                if f in self.dead:
                    self.dead.add(j)
                queue.append(j)

    def transition(self, i, e):
        while i and e not in self.edges[i]:
            i = self.fail[i]
        return self.edges[i].get(e, 0)


def shortest(out, cuts):
    """Dijkstra in the product with the pattern matcher. Cycles are legal."""
    match = Matcher(cuts)
    key = 0, match.transition(0, None)
    serial = count()
    queue = [(0, next(serial), key)]
    previous = {key: None}
    best = {key: 0}
    while queue:
        t, _, key = heappop(queue)
        if best[key] != t:
            continue
        i, k = key
        if i == len(out) - 1:
            path = []
            while previous[key] is not None:
                key, e = previous[key]
                path.append((i, e))
                i = key[0]
            return tuple(reversed(path))
        for j, e in out[i]:
            m = match.transition(k, e)
            end = j, m
            cost = t + len(e.ticks)
            if m not in match.dead and (end not in best or best[end] > cost):
                best[end] = cost
                previous[end] = key, e
                heappush(queue, (cost, next(serial), end))
    return None


def chain(word):
    x = z = 0
    windows = []
    for e in word:
        x += e.delta[0]
        z += e.delta[1]
        windows.append(((x, z), e.after))
    return Chain([e.leg for e in word], windows)


def plan(out, slack=0, cuts=()):
    """Return path, checked controls and reusable exclusions. Unknown raises."""
    learned = list(cuts)
    if not all(c.verified() for c in learned):
        raise ValueError("unverified exclusion")
    while (path := shortest(out, learned)) is not None:
        word = tuple(e for _, e in path)
        problem = chain(word)
        x, p = problem.solve(1e-6)
        if np.max(problem.square(x)[: problem.n]) <= float(1 + slack) ** 2:
            proof = bracket(problem.legs, problem.windows, x, p)
            if proof.upper <= 1 + slack:
                return path, proof, learned
        new = extract(word, p)
        if not new:
            raise ArithmeticError("unresolved strength at decision boundary")
        learned.extend(new)
    return None, None, learned
