"""Shortest 12-tick jump schedules over two lanes of level stone.

Each column, three blocks ahead of the last, offers lane 0, lane 1 or
both (masks 1, 2 or 3). Lanes are four blocks apart. The spawn column
has only the start on lane 0. End on either offered stone in the last
column. See LANES.md for the model and why these states suffice.
"""

from math import inf

# For each lane store the least cost of reaching it, then the least cost
# ready for a switch. At spawn a holding jump is necessary to switch.
START = (0, 1, inf, inf)


def advance(state, mask):
    """Pay the common minimum now. Link each finite output to its parent."""
    result = [inf] * 4
    links = [None] * 4
    for i in (0, 2):
        if mask & (1 << (i // 2)):
            # Same lane from either arrival, other lane from a ready one.
            j = i if state[i] <= state[3 - i] else 3 - i
            result[i] = state[j] + 1
            links[i] = (j, False)
            # A straight jump is ready immediately. A switch may need
            # one more jump in place before the next switch.
            if state[i] <= result[i]:
                result[i + 1] = state[i] + 1
                links[i + 1] = (i, False)
            else:
                result[i + 1] = result[i] + 1
                links[i + 1] = (j, True)
    charge = min(result)
    return charge, tuple(t - charge for t in result), tuple(links)


def compile_lanes():
    states = [START]
    table = []
    for state in states:
        row = {}
        for mask in (1, 2, 3):
            charge, after, links = advance(state, mask)
            if after not in states:
                states.append(after)
            row[mask] = charge, states.index(after), links
        table.append(row)
    return states, table


STATES, TABLE = compile_lanes()


def shortest(columns, trace=False):
    """Return ticks. With trace also return each landing (column, lane)."""
    cost = state = 0
    history = []
    for mask in columns:
        delta, state, links = TABLE[state][mask]
        cost += delta
        if trace:
            history.append(links)
    if not trace:
        return 12 * cost
    i = STATES[state].index(0)
    steps = []
    for column in reversed(range(1, len(history) + 1)):
        steps.append((column, i // 2))
        i, hold = history[column - 1][i]
        if hold:
            steps.append(steps[-1])
    if i == 1:
        steps.append((0, 0))
    return 12 * cost, steps[::-1]
