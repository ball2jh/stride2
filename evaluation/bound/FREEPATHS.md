# Which jumps can be put in any order?

In a horizontal jump model, there are exactly 637 integer displacements
that work as a first jump. **621 form a set in which every finite word
works. This is the unique largest such set**, even allowing asymmetric
choices of directions. Height changes, turns, full reversals, holds and
visits back to the same stone can be mixed arbitrarily.

In a graph containing only those edges, ordinary shortest path gives
the exact optimum. Any shortest prefix to a stone can be combined with
any shortest suffix from it. We may have to steer differently on the
way there. The claim concerns schedules from spawn, not a player
already committed to an arbitrary landing state.

## Model and test

Use the [two-axis disc model](LANES.md). Start at rest at the origin.
Each letter gives a horizontal displacement (x,z) and a height change
from +1 through −7. The height selects a number of ticks n. The launch
uses drag .546 and push radius .3274. The next n−1 moves use .91 and
.026. Each push comes from the whole Euclidean disc. Add it to velocity,
move, then multiply velocity by drag. Require position relative to the
chosen center within ±.76 on each axis just before the last move and
within ±.80 immediately afterwards. Carry the resulting state onward.

Height affects timing only. Ignore all other stones in flight, ceiling
and side collisions, vertical clearance, motion cutoffs, rounding and
key constraints. Only scheduled jumps are allowed. Graph edges may be
prescribed, or we can allow every pair of stones with an eligible height
change. There is no height limit on a word in the mathematical model.

The [code](freepaths.py) computes the set from the single-jump radius.
The following are its convex hull vertices up to sign and axis exchange.
All integer points inside count. Even **real** displacements in the hulls
compose under the same rules.

| Height change | Ticks | Vertices | Integer displacements |
|---|---:|---|---:|
| +1 | 9 | (2,2) | 25 |
| 0 | 12 | (3,2) | 45 |
| −1 | 14 | (3,2) | 45 |
| −2 | 15 | (4,1), (3,3) | 61 |
| −3 | 17 | (4,2) | 69 |
| −4 | 18 | (4,3) | 77 |
| −5 | 19 | (5,1), (4,3) | 89 |
| −6 | 20 | (5,2), (4,4) | 101 |
| −7 | 21 | (5,3) | 109 |

## Why every word works

Measure just before touchdown. Match **one common state per vertex**
with two refinements. The first jump has its own state. A later rise
to (2,2) also uses the signs of the preceding displacement in this
frame. All other directions use reflections and exchange of axes.
Choose a consistent orientation on diagonals. Every representative has
position within ±.76. In fact any air push on the next move puts the
player within ±.80. That also lets us finish the last jump.

The [test](test_freepaths.py) fixes the next vertex in the first octant,
then checks all 2,316 distinct transitions from spawn or an oriented
representative. Go from one checkpoint to the next using the previous
touchdown move, launch and n−2 more moves. Omit the initial touchdown
at spawn. Every transition reaches the stated position and speed
exactly. Thus all vertex words work, with no error growing over time.
For a general word, express each displacement as a convex combination
of vertices for its timing. Average the trajectories with the product
weights. Motion is affine, all landing and push constraints are convex
and the averaged centers are the desired ones. Only the previous two
letters and the current one can affect the controls on a transition.

**Finding and checking the states.** Minimize peak push strength in
a linear program sharing the four endpoint variables across all the
transitions. Use 24 equally spaced upper bounds on the projections of
each push, separately controlling launch and touchdown and grouping
the remaining air pushes in adjacent pairs. Require offsets within
.798 after landing. Sharing a single state on every (3,2) went just
over unit strength in a level-only trial. Separating the opening from
later arrivals worked. For rises, separating the signs of the preceding
displacement helped where looking ahead one displacement failed.
Unsuccessful fits alone are inconclusive.

Round the proposed states to millionths and discard the LP controls.
To check each transition use the [bend coefficients](bends.py). For
each axis let d equal displacement between the specified positions
divided by carry A. For incoming and outgoing speeds v and w, require
the normalized pushes u to satisfy

    h · u = d − v,       q · u = w − B d.

A Douglas–Rachford iteration suggests pushes by projecting onto these
equalities and onto discs of radius .998. Round the interior pushes
to hundred-millionths. Solve the equations exactly for the first and
last pushes using q₁ = 0, h₁ > 0 and q_last > 0. Check all squared
lengths with rational arithmetic. Neither numerical solver is trusted.

## Why 621 is the unique maximum

From rest, the maximum pre-landing displacement is attained by aligning
all pushes. A first jump is possible exactly when this radius reaches
the nearest point of the target box. Scale all pushes toward that point.
A zero final push still lands inside the wider gate, since the center is
integral and each nonzero coordinate approached its near face with
speed below .315. This gives 637 candidates.

Sixteen are missing above. Up to symmetry these are (4,3) in 17 ticks
and (5,2) in 19 ticks. Each followed by its reverse at the same timing
is impossible. To rule out a larger **asymmetric** choice, use the
following triples. In each row, call the first letter A. Both ABA and
ACA are impossible, with the indicated alternatives B and C.

| A | B | C |
|---|---|---|
| 17 ticks (4,3) | 21 ticks (−5,−3) | 20 ticks (−4,−4) |
| 19 ticks (5,2) | 19 ticks (−5,1) | 15 ticks (−4,1) |

To check each exclusion price the three checkpoint positions by three
two-vectors. Sum the least score over their boxes. Independently each
push can earn at most its radius times the norm of its accumulated
price from the [impulse responses](test_coupled.py). Even their sum is
strictly smaller than the required score. The test uses integer prices
and rounds each norm upward.

Apply the same signed permutation to all three letters of a triple.
Each omitted A now has a distinct B among the 621, since the two B
orbits have different durations and each has eight elements. All C
letters are also among the 621, and none is a B. Adding k > 0 omitted
letters forces deleting their k distinct B letters and at least one C.
The resulting set is strictly smaller.

## What can be certified directly from a map?

Run two shortest paths with one time per stone. The inner graph uses
the 621 letters. The outer graph admits every move the model could
make, including returns to spawn. Before touchdown speed is below .315
by induction on jumps, checking each duration with aligned pushes. Use
the .80 box **after** touchdown and speed at most .91(.315 + .026)
there. Reach from that box to the next .76 box at maximum push. Spawn
uses its own radius. This excludes some skips that would survive if
the entire touchdown move were allowed to go past the rim.

The [two searches](freepaths.py) take O(V log V) time and O(V) space
on V distinct integer sites with the fixed height range and expected
constant-time hash lookups. Matching times establish the optimum among
all walks. A gap leaves it open. Even a single level target four blocks
east admits a holding jump then a transfer in the outer graph, while
the inner graph has no transfer.

Run `PYTHONPATH=evaluation/bound python -m unittest test_freepaths` with
NumPy. All sixteen branching courses of seeds 0–15 use every height
change. Both graphs give 568 ticks on each. With SciPy and
`//evaluation/plan` built, pass a fresh output directory to
`python evaluation/bound/test_freepaths.py` to refit the walks with
actual key inputs. For each two-block rise the fit holds x within
1.15 of its old center after the first two moves to clear the face.
Without that gate the first fit gave 13 of 16. With it Minecraft
26.4.1 matched all sixteen routes over 9,088 ticks. Those are legal
witnesses. The times are proved optimal only in the horizontal model.
