"""Forget motion on a graph of jumps whose displacements compose freely.

See FREEPATHS.md for the horizontal model. All coordinates are integer
stone centers. Times are prescribed by height. The path search needs
only the two alphabets below. Neither graph uses sampled trajectories.
"""

from fractions import Fraction as Q
from functools import cache
from heapq import heappop, heappush
from itertools import product
from math import inf

from bends import Leg
from contacts import falls

AIR = (910, 2600)
JUMP = (546, 32740)
RIM = Q(".76")
CAP = Q(".315")
TIMES = {h: falls(True, 0)[h] for h in range(-7, 2)}
# Each pair represents all signs and exchanges of its axes.
VERTICES = {
    9: ((2, 2),),
    12: ((3, 2),),
    14: ((3, 2),),
    15: ((4, 1), (3, 3)),
    17: ((4, 2),),
    18: ((4, 3),),
    19: ((5, 1), (4, 3)),
    20: ((5, 2), (4, 4)),
    21: ((5, 3),),
}


@cache
def flight(n, first):
    return Leg.from_ticks((() if first else (AIR,)) + (JUMP,) + (AIR,) * (n - 2))


@cache
def radius(n, first):
    # Start the displacement after touchdown. The .80 gate is much
    # tighter here than allowing the entire touchdown past the rim.
    leg = flight(n, True)
    speed = 0 if first else Q(".91") * (CAP + Q(".026"))
    return leg.carry * (sum(leg.here) + speed)


@cache
def letters(n, first):
    """Necessary displacement test in the graph allowing any motion."""
    distance = radius(n, first)
    margin = RIM if first else RIM + Q(".80")
    side = int(distance + margin)
    return frozenset(
        (x, z)
        for x, z in product(range(-side, side + 1), repeat=2)
        if max(abs(x) - margin, 0) ** 2 + max(abs(z) - margin, 0) ** 2 <= distance**2
    )


@cache
def free(n):
    """The unique largest set of freely composable integer displacements."""
    if n not in VERTICES:
        raise ValueError("no certificate for this duration")
    return frozenset(
        (x, z)
        for x, z in letters(n, True)
        if (n, *sorted((abs(x), abs(z)))) not in ((17, 3, 4), (19, 2, 5))
    )


def bounds(stones, start, goal, *, clear=None, reset=None):
    """Return (lower, upper, witness walk) on the complete jump graph.

    The graph permits holds, reversals and returns to spawn. A gap between
    the bounds is inconclusive. Infinite lower means no route in the model.
    The optional predicate restricts only the witnessed graph, allowing
    the same outer relaxation to bound a model with additional gates.
    A marked reset restores the opening state for the next witnessed edge.
    """
    sites = set(stones)
    if any(len(p) != 3 or any(type(x) is not int for x in p) for p in sites):
        raise ValueError("expected integer stone centers")
    if start not in sites or goal not in sites:
        raise ValueError("missing start or goal")
    heights = {p[1] for p in sites}

    def search(relax):
        # A return to spawn can use a different approach from the first jump.
        root = start, True
        best = {root: 0}
        prev = {root: None}
        todo = [(0, root)]
        while todo:
            cost, node = heappop(todo)
            if best[node] != cost:
                continue
            (x, y, z), first = node
            if (x, y, z) == goal:
                path = []
                while node is not None:
                    path.append(node[0])
                    node = prev[node]
                return cost, tuple(reversed(path))
            for h, n in TIMES.items():
                if y + h not in heights:
                    continue
                for a, b in letters(n, first) if relax else free(n):
                    p = x + a, y + h, z + b
                    if p not in sites:
                        continue
                    step = a, h, b
                    child = p, bool(not relax and reset and reset(step))
                    if cost + n < best.get(child, inf):
                        if (
                            not relax
                            and clear
                            and not clear(sites, node[0], step, first)
                        ):
                            continue
                        best[child] = cost + n
                        prev[child] = node
                        heappush(todo, (cost + n, child))
        return inf, ()

    lower, _ = search(True)
    upper, path = search(False)
    return lower, upper, path
