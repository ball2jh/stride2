# Two lanes, one bit of momentum

Start at (0,0). At x = 3, 6, 9, … put level stones at z = 0, z = 4
or both, independently. The last column is the goal. Every jump takes
12 ticks. Allow **all walks** among the stones, including jumping
backwards, crossing in place, revisiting stones and landing back on the
same one. In the horizontal model below, the exact optimum has this form.

* Pick one stone per column. A forward lane change is a switch.
* Hold for one jump on the starting stone if the first move switches.
  Hold for one jump between any two consecutive switches.
* Minimize the total. Every resulting schedule fits. No other walk
  can beat the best such schedule.

Thus one bit per stone suffices to remember whether a switch is ready.
A [compiler](lanes.py) turns the infinite family into nine tables,
or five distinct states for the duration alone. The
[checks](test_lanes.py) use rational arithmetic for all motion
certificates. Neither the compiler nor the certificates need a
continuous solver.

## The model

Each horizontal tick adds a push of norm at most r to velocity, moves
by that velocity, then multiplies it by k. A jump from rest starts
with a launch (k,r) = (.546,.3274) and ten air moves (.91,.026).
This reaches the checkpoint just **before** touchdown. One more air
move lands. Each later jump uses the same twelve moves, inheriting
the velocity. The checkpoint must be within .76 in each axis of the
chosen stone. The theorem is unchanged if we also require offset
strictly below .80 on both axes after touchdown. The lower bounds
ignore that second gate and the witnesses meet both.

All controls are real disc pushes. The model omits clips, cutoffs,
rounding, keys and the choice of whether to run or jump. Optimality
here concerns the prescribed timing and model only.

## Why the restrictions are necessary

The first checkpoint lies within 2.646 of spawn, too close to switch.
The speed at checkpoints stays below .30 by the scalar recurrence
with all pushes aligned. Even starting at .30 the next displacement
plus both .76 margins is below six. No column can be skipped.

Forbid **any two consecutive forward switches**. These are the last two
of three flights. Count each flight from checkpoint to checkpoint, so
it starts with an air move followed by the launch and ten air moves.
If the first of the three is the opening, pad it with a zero air move
at spawn. Reflect z as needed so the two switches are (3,4),(3,−4).
The preceding flight has arbitrary x displacement between centers
and nonpositive z displacement because it ends on the lower lane.

Use the [fragment inequality](FRAGMENTS.md) with the common flight
drag B and bend prices

    (24B, 0), (24, 45), (20, −100).

The displacement price on the preceding flight has zero x component
and negative z component. Its center score is therefore nonnegative,
even after a backward move. Charge all four windows and give the first
flight an arbitrary incoming speed of norm .30. The required score
is above 91.67 and available score below 91.12. Thus the switches
cannot be consecutive.

This obstruction needs both axes. For the three checkpoints (3,0),
(6,4),(9,0) from rest, ignore post-touchdown gates. **Every fixed
horizontal projection fits with less than .955 push.** As in the
[projection test](../../FINDINGS.md#can-every-direction-fit-and-the-turn-still-fail),
the projected checkpoint triples are sums of impulse segments and
the projected widths of the three boxes. Taking cross products of
pairs of segment directions gives 170 lines of possible facet normals.
For each normal the test checks the worst projection by distance to
a square. Allowing each projection to choose its own controls and
positions loses the exclusion.

## Why every remaining word fits

Instead of tracking a continuum of possible arrivals, ask for **one
common arrival per kind of last move**. A shared arrival must work
with every allowed following move. Use relative position and velocity
in inward-positive z, reflecting both after a switch. The following
states are in millionths, with x first in each pair.

| Last move | Position | Velocity |
| --- | --- | --- |
| Spawn S | 0, 0 | 0, 0 |
| Holding jump Z | 71207, 700025 | 71145, 79612 |
| Straight jump T | −486104, 711700 | 192858, 67937 |
| Switch C | −760000, 760000 | 166895, −193231 |

There are ten required transitions. S and C lead to Z or T. Z and
T lead to Z, T or C. A linear program shared those endpoint variables
across all transitions and bounded push lengths by a polygon. To
check its proposal, round the states and all but two groups of pushes
to millionths. Solve two linear equations per axis to reach exactly
the given position and velocity. Check every tick by the original
recurrence. All pushes have norm below .999. Every outgoing transition
from a checkpoint includes a valid touchdown, so a final touchdown
can use the first move of any such transition. The common endpoints
prove composition for every length without accumulated error.

There is a stronger consequence for prescribed graphs. Allow straight
jumps of **any real advance in [0,3]** and switches advancing exactly
three. Assign an intermediate straight jump the corresponding convex
combination of Z and T. Interpolate the controls on each edge in its
two endpoint weights independently. The equations are affine, the
advance of the straight flight interpolates with its destination
weight, and discs and boxes are convex. The switch exclusion still
applies. Thus a graph with those labels needs just a ready bit per
vertex, even when it has cycles and lacks holding edges.

## Why backtracking cannot improve the time

Induct on the number of jumps in an arbitrary walk on the original
spaced columns. For each visit to column i and lane l after t jumps,
a schedule using only straight, switch and hold reaches that stone in
at most t. Column zero is immediate. For i > 0, if column i−1 was
visited by time t−2, apply induction there. From either lane, even
if a hold is required, at most two jumps suffice to reach the desired
stone.

Otherwise the first visit to column i−1 is at t−1, since columns cannot
be skipped. A straight final jump always works. For a switch, i = 1
would require an opening switch, which is impossible. For i > 1 the
preceding jump must have been forward from column i−2, and it cannot
also have been a switch. Apply induction at t−2 and take that straight
jump and the switch. This proves the claimed optimum even with
backward and same-column transfers available.

## Compilation and replay

At each lane keep D, the cheapest arrival, and R, the cheapest ready
arrival. Start with D = 0, R = 1 on lane zero. For each offered lane l
in the next column set

    D′[l] = 1 + min(D[l], R[1−l])
    R′[l] = 1 + min(D[l], D′[l]).

The last term permits a hold. Missing lanes have infinite cost.
Subtract the common minimum and pay it on the transition. Enumeration
closes after nine reachable normalized vectors. Partitioning by the
three charges and successor classes until stable leaves five classes.
States split at any refinement round have a finite distinguishing suffix.
Stopping immediately costs zero from every normalized state, so no
additional offset can merge them. The implementation keeps the links
on all nine vectors to recover schedules.

Run `PYTHONPATH=evaluation/bound python -m unittest test_lanes` for
the certificates, closure and comparison with unrestricted graph BFS
through six columns. Run `python evaluation/bound/test_lanes.py` for
one million uniformly random column masks with seed 2213. One run took
0.033 seconds to price three million blocks at 13,002,096 ticks, and
0.153 seconds in a separate scan to recover 1,083,508 jumps including
83,508 holds. These times exclude generating the masks, checking the
links and simulating controls. The time scan uses constant working
space beyond the input and a counter. Recovery stores one link table
reference per column.

With SciPy and `//evaluation/plan` built, pass the script a directory
to refit short schedules using the existing heading solver. For each of
8, 16, 32 and 64 columns, restart Python Random with seeds 0–11. Draw
uniform masks, with just one stone in the final column. Aim within .754
before touchdown and .788 after. Sprint launches throughout worked on
only 9 of 48 schedules. Holding jumps use weaker pushes in the proof.
Using the back key and turning the view around for a .098 push on each
hold gave **48 of 48**. Minecraft 26.4.1 matched all 18,660 ticks.
This tests the selected schedules separately from the model proof.
