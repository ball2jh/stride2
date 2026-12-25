"""Earliest arrival across one-block gaps under a continuous low roof.

An integer relaxation of the stone rules. See engine/BOUNDS.md for its
assumptions. Count time from rest, moving along one axis. Ignore the
other axis entirely, including how far each stone is from the line.
"""

from contacts import UNIT, travel

# Half a stone plus the player radius, rounded up to a millionth.
RIM = 800001
PERIOD = 2 * UNIT


def supported(x, rim):
    """Rightmost point <= x on any support, including those behind spawn."""
    center = ((x + rim) // PERIOD) * PERIOD
    return min(x, center + rim)


def successors(x, v, durations, rim):
    for ticks in durations:
        distance, last, speed = travel(v, ticks != 1, ticks)
        if ticks == 1:
            # A running move can use the floor at either end.
            end = max(supported(x, rim) + distance, supported(x + distance, rim))
        else:
            # Vertical contact is decided before the last sideways move.
            end = supported(x + distance - last, rim) + last
        yield ticks, end, speed


def frontier(goal, moves, horizon=None):
    """First tick whose optimistic frontier reaches the goal.

    The two coordinates are independent upper bounds. Moving either
    bound forward can only move the next bounds forward. In decreasing
    position order we therefore keep only new speed records.
    """
    pending = {0: {(0, 0)}}
    while pending:
        t = min(pending)
        if horizon is not None and t >= horizon:
            return horizon
        fastest = -1
        for x, v in sorted(pending.pop(t), reverse=True):
            if v <= fastest:
                continue
            if x >= goal:
                return t
            fastest = v
            for dt, end, speed in moves(x, v, t == 0):
                pending.setdefault(t + dt, set()).add((end, speed))


def earliest(gaps, durations=(1, 3, 6), rim=RIM):
    return frontier(
        PERIOD * gaps - rim, lambda x, v, first: successors(x, v, durations, rim)
    )


if __name__ == "__main__":
    for n in (16, 64, 128):
        print(n, "gaps, short jumps alone", earliest(n, (3,)), "mixed", earliest(n))
