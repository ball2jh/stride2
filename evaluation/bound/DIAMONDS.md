# Forget speed in a branching stone world

Consider this module of ordinary stone cubes. Start at the first
block. Choose either sign s and either f = 1 or f = 2.

    (0,0,0)  (3,0,sf)  (6,0,3s)  (8,1,5s)  (10,2,7s)
    (13,2,9s)  (17,0,10s)  (20,0,10s)

Allow copies translated by (20i,0,10j) whenever i+j is even. Any
finite subset of that lattice is allowed, provided a complete path
of n such modules connects spawn to the designated endpoint. There
can be extra branches, incomplete paths, dead ends and reconvergences.
Use the ordinary static stone world, with spawn and target as in
[Stride](../../README.md), 1 ≤ n ≤ 100,000.

**Every complete forward module path is optimal at 81n ticks** under
the stone tick argument below. A periodic integer check covers any
walk, with arbitrary inputs including sneak, backward moves, missed
launches, running off an edge and jumping past intermediate cubes.
The upper bound uses real key sequences. This is a computer-assisted
argument about Stride, with the same movement and arithmetic assumptions
as [the window bound](../../engine/BOUNDS.md#where-can-a-player-with-that-speed-be).
It includes written reasoning about collision resolution. There is no
end-to-end machine-checked theorem or universal proof about the client.

## A general bound on three layers

The [checker](diamonds.py) also works without periodicity. Use bases
0, 1 and 2. Require the horizontal distance between the footprint boxes
of every base-0 and base-2 pair to exceed 1.248511. Each box has half
width .801 per axis. This leaves the top layer clear of a launch sweep
from the bottom. The guard covers .526 overhang from the previous
landing and .722511 of launch travel. No ceiling can then interrupt a
jump. The only underside above any initial head on these three
layers is base 2 over a swimming pose on base 0. It is .4 above that
head and can clip only on launch. A full launch already carries even
this short pose above the face. These are the vertical cases of
[arcs](windows.py), allowing all three poses.

**A bottom face alone cannot rescue a walk here.** Suppose a walk
from feet at integer h fails to clip against a floor but a retry gives
a grounded step. The retry tests height zero. If the horizontal sweep
meets no base h−1 cube, both scans in [collide](../../engine/src/collide.rt)
contain exactly the same cubes in the same order. Their horizontal
scan extents coincide. The walk lowers feet by about .0784, and a zero
retry leaves them at h. The only other possible row in either scan is
base h, since the clearance guard excludes h+1 and there are no higher
layers. That row overlaps both vertical spans for all three poses.
Thus the horizontal slides coincide, including any snaps of tiny
components. A retry must strictly increase the horizontal squared
length, a contradiction. So a true top in the sweep witnesses even
that step. For a jump whose launch is cancelled by a zero retry, the
first slide must have changed a horizontal component. Its scan starts
at h, so it needs a base h cube in reach. Grant cancellation whenever
such a cube might intervene.

All remaining vertical motion follows the window argument. At the
integer feet height a downward clip needs a top under the initial
footprint. A landing retry preserves that height. Use the binary64
crossings of a jump or a fall and also a fall starting after a cancelled
launch. Use the [proved stone push allowances](../../engine/BOUNDS.md#why-the-only-spare-move-is-a-ground-step)
and [travel](contacts.py), including one millionth of distance slack
per tick. The speed cap .395 is preserved. Up to 8,100,000 ticks even
moving one block per tick keeps coordinates inside ±2²³. Binary64
position additions there cost less than 10⁻⁹ apiece, still within
that slack along with both component clip tolerances.

At each contact bound the final attempted displacement by m minus one
millionth and remember whether it was a grounded step or an air move.
This gives two bounds together.

* The center after the move is within Euclidean distance m of the
  contact box. For a step the sweep can witness contact partway through
  the move. The distance from either end to that box is bounded by
  the norm of the attempted components plus rounding.
* Speed is at most the rounded-up drag of the attempted bound.
  Use ground drag after a step and air drag otherwise.

For each possible next contact add the travel from this speed through
the next pre-landing footprint, or through the full move for a step.
Compare that sum plus m with the Euclidean distance between boxes.
Check a cancelled launch against the same test using just the launch.
Round new last-move caps upward to thousandths. Initialize every type
at one thousandth, enough to cover spawn, and propagate increases to
closure. All transfers are monotone, and no cap exceeds .526. Grouping
different stones together using the maximum remains safe. Now forget
motion and run Dijkstra with every surviving edge. Test the goal
against every possible witness at its height after the last move. This
is a lower bound, capped at 8,100,000 ticks. A gap is inconclusive.

## One periodic calculation

Group by X modulo 20. The [executable check](diamonds.py) infers the
caps and independently checks the following slightly rounded values.

| X | 0 | 3 | 6 | 8 | 10 | 13 | 17 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Air, thousandths | 336 | 336 | 408 | 408 | 351 | 325 | 322 |
| Step, thousandths | 436 | 436 | 502 | 502 | 450 | 426 | 424 |
| Price, ticks | 0 | 12 | 24 | 33 | 42 | 54 | 69 |

Add 81i to the price on translate i. Every surviving edge preserves
the caps and increases the price by at most its duration. The check
includes all possible targets. Even the broadest span including both
boxes is below eight. A tile has X in [0,17] and Z in [−10,10].
Relative to one tile, enumerating translations with |i| ≤ 1 and
|j| ≤ 3 suffices. Deleting stones only removes possible witnesses.
A grounded win needs a witness on the goal's X column since the next
low column is at least three away. Thus price starts at zero and
reaches 81n. For one complete diamond, the earlier octagonal windows
give 142 ticks and the Euclidean calculation gives 162.

## Real inputs for every choice

The [compiler and replays](test_diamonds.py) use four openings and
four correction words for each later (s,f). Each word launches at
1, 13, 25, 34, 43, 55 and 70. The optimizer proposes headings.
Only a checked Stride replay from the reference state supplies the
motion. As in the [single-jump controller](relay.py), predict the
landing position and speed and choose signs opposite the position
errors.

From a centered start with velocity (.2,.002), reference words restore
each component within .00001. The endpoint offset is ±.009 within
.0005 per coordinate. The opening uses spawn and aims at zero offset.
Each word has total velocity carry into position below seven and drag
product below .0001. Both true and predicted velocity errors therefore
stay below .00002. Predicted offsets stay within .010 since the
correction error is below .0005 + 7 × .00002 plus rounding.

For precision use the same free-motion calculation as the single jump.
The inputs keep sprint and release jump between launches. Drag and
push operations below unit speed accumulate less than 10⁻¹² speed
error over 81 moves, and the predictor versus actual speed error
remains below 2 × 10⁻¹² by contraction. Total position error per word
is below 2 × 10⁻⁸ per coordinate, including local arithmetic and 81
additions at world positions below 2²¹, each within 2⁻³³. Thus even
at the length limit the actual offsets stay below .013. Through a
word the deviation from reference is below .014. Velocity differences
stay below .000021. Reference horizontal components have magnitude
above .005 on X and .00005 on Z after every move. No speed reset,
tiny snap, suppression of displacement or reversal of X can intervene.

Check by induction up to the first possible difference from free flight.
The intended stone is within .74 per axis before and after touchdown
on the reference. On the first two moves of each rise the reference
is still at most 1.1 ahead of the old column, clear of the higher face.
By the third move the feet are high enough. Before the drop can return
to the old height the reference is more than .89 past the old column.
All further columns remain at least two apart. Other stones in the
same column have the same height. They may supply the same landing
clip. The standing body, ordinary grip and repeated sprint inputs
then give the reference recurrence. No extra stone changes the result.

## Checks

Run `OPENBLAS_NUM_THREADS=1 PYTHONPATH=evaluation/bound python -m unittest
test_diamonds`. With SciPy and `//evaluation/plan` built, run
`python evaluation/bound/test_diamonds.py --replay` for 50,000 diamonds
of seed 67. Each diamond offers both mirror directions then returns
to Z = 0. Both first landings are present on each half. The 20 words
compiled in .179 seconds. Emitting 8,100,000 inputs took .118 seconds.
Stride replayed every tick in 60.60 seconds including the course files,
passing full state between batches of up to 24 diamonds. The goal was
2,000,000 blocks east. Give the script a directory to write ten short
replays of 24 diamonds each. Minecraft 26.4.1 matched all 38,880 ticks.
