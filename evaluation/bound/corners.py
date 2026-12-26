"""A graph of sprint jumps around outside corners. See FINDINGS.md.

Stone posts at even X, even Z rise from Y = 1 to 3. Floor stones at
Y = 0 have one odd coordinate. Either may be absent. Start at the
origin, with no post. The goal is a floor with both coordinates odd,
away from the run-up. Horizontal coordinates are X + i Z.

These are proposals. Replay the complete route before accepting it.
"""

from collections import deque

# Headings in degrees from side towards forward. The last move slides
# off the face. The next sprint jump catches the perpendicular face.
RUN = (45,) * 4 + (85, 85, 62)
STRAIGHT = (40,) * 6 + (152,) * 4 + (136,)
TURN = (84,) * 4 + (-46,) * 6 + (66,)
YAW = {1: -90, 1j: 0, -1: 90, -1j: 180}


def exits(state):
    center, forward, side = state
    yield (center + 2 * forward, forward, -side), STRAIGHT
    yield (center + 2 * side, side, forward), TURN


def keys(state, motion):
    _, forward, side = state
    sign = 1 if side == 1j * forward else -1
    if motion != RUN:
        yield f"wrj{YAW[forward] - sign * 30}"
    for angle in motion:
        yield f"wr{YAW[forward] + sign * (90 - angle)}"


def approach(floors, posts, goal):
    """Search departures in order of time. A missing path gives no bound."""
    queue = deque()
    parent = {}

    def offer(state, prev, motion):
        center, forward, side = state
        post = center - forward - side
        if state not in parent and post in posts and post - forward in floors:
            parent[state] = prev, motion
            queue.append(state)

    for f in YAW:
        for s in (1j * f, -1j * f):
            offer((3 * f + s, f, s), None, RUN)
    while queue:
        here = queue.popleft()
        if here[0] == goal:
            # In the last opening the goal itself catches the fall.
            path = [(here, STRAIGHT)]
            while parent[here][0] is not None:
                here, motion = parent[here]
                path.append((here, motion))
            path.append((here, RUN))
            if len(RUN) + 12 * (len(path) - 1) <= 4096:
                return ",".join(k for leg in reversed(path) for k in keys(*leg))
            return None
        for there, motion in exits(here):
            offer(there, here, motion)
    return None
