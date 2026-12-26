# Lower bounds

A route shows that a time is possible. These bounds show what is not, each
under stated assumptions. Commands run from the repository root. All of them
assume the player starts at rest on the origin block.

## Bound any course

```sh
./stride bound jumps/neo/single-forced-left   # one course
./stride bound jumps routes --moves 3000000   # a table
./stride bound maps --players 200             # test the list of moves itself
```

This covers every angle and key, sneaking included, on any course without
ladders, fluids, webs or honey. It prints a time that nobody can beat. If that
is the time of the recorded route, the route is as fast as can be.

The [method](src/search/limit.rt) fills the course with players:

1. List [every way to move](src/ways.rt) for one tick from each stretch of open
   space, in the order that the game goes in. That makes a
   [map](src/search/chart.rt) of rooms and ways between them.
2. Go back from the goal, one tick at a time. Now each room knows a time that
   anyone there still needs, at the least, by [place and speed](src/span.rt).
3. Cut the rooms into cells. Let everyone in a cell go every way there is. They
   may enter other cells, whose shapes grow to hold them. Leave out whoever is
   too late by the map.
4. Go on until nothing changes or time is up. Nobody arrives before a shape
   touches the goal.
5. Do it again with finer cells.

It is strong evidence but no proof yet. The list of ways is written by hand after
the [movement rules](src/movement.rt) and tested against them: `--players` sends
random players off the recorded routes and checks on every tick that some way
leads to where each went. The last run lost none of 38,000 players over 4.1 million
ticks on 380 courses. Leaving out some ways on purpose, with `--without`, loses
many. Shapes also get a little leeway that should cover rounding.

The arithmetic at its heart is proved. [Shapes](specs/Shapes.antt) states, and the
[proof](proofs/Shapes.antt) shows, for exact numbers:

- Whoever is in a shape is in the next one after a tick, whatever they press.
- Whoever ends a tick in a shape was in the one before it, run backwards.
- Nobody on stone carries more than 0.395 blocks a tick into the next.
- A map worked back from the goal still finds everyone who is on time if each
  place is left alone once a trip through it would be too long.

The proof is about formulas and takes for granted that the ways to move between
places are complete. Half of that is proved, for a course of stone cubes:

- A [tick](specs/Tick.antt) of the [simulator](src/movement.rt) stops a slow player,
  jumps, pushes, moves and slows down, in exact binary64. Every key counts, sneaking
  too.
- Along each axis [a move](specs/Ways.antt) goes all the way or to the face of a cube
  that is really there, or less than 1e-7 blocks are left of it.
- No keys add more than 0.3275 blocks a tick with a jump, 0.1301 on the ground and
  0.0261 in the air, in any direction, with all rounding counted. Those are the
  numbers behind the limit of 0.395.

And so is one part of the list itself. Cutting an area around blocks into the
[rectangles](specs/Rooms.antt) between them leaves out nobody who is outside every
block, whatever the blocks. The [proof](proofs/Rooms.antt) is about the code that runs.

What is left is tested, not proved: that the list has a way for each of the moves
above, that a player never ends up inside a cube, and exactly when the edge tests
stop shortening a move. The [tick contract](specs/Tick.antt) now proves that
each shortened component is a sequence of rounded nudges towards zero.

The special bounds below have different scopes. The turn check covers sneaking.

## Try the first arrival

```sh
./stride bound jumps/shape/stairs --ticks 17 --moves 100000 --pursue 200000
./stride bound jumps/technique/tunnel-60 --ticks 122 --moves 100000 --pursue 200000
./stride bound jumps maps --moves 100000 --pursue 200000
```

[`--pursue`](src/search/pursue.rt) uses the same map and movement assumptions
as the general bound above. Starting at the map's first possible finish,
it tries the ways out of each room in order, keeping a separate shape for
each history. On every tick the shape has to meet the map's requirement
for the time left. The search advances to a later finish only after it
has ruled out every history at the current one.

If every continuation from a shape fails, save that shape with the room
and the number of ticks left. This is a reusable exclusion. Another prefix
inside the shape at that room with that much time left cannot finish on
the target tick either. This works across different target ticks because
the blocks stay fixed. Keep up to eight such shapes per room and time.

When a shape touches the goal, pass its sequence of jumps, floor types
and contact rectangles to the [steering solver](src/search/plan.rt).
It can choose other room crossings, and may miss a wall stop or an edge
hold. It has to replay the keys to count a route. A failed fit leaves
the finish open and prevents caching every ancestor of that attempt.
The search can still try the other histories at that tick.

`--moves` limits the ways examined after building one map, which gets
100 times that many map steps. `--pursue` gives an additional budget in
planner steps for steering. A solve in progress may go over. The horizon
is `--ticks` or the recorded length, up to 4096. No recorded keys go into
the search. `map` and `lower` give the initial and final lower bounds,
`attempts` counts histories tried at goal pads and `reused` counts
prefixes skipped by the cache. `route` is the simulated length or zero
when none was found. `upper` includes any earlier record. Running out of
work leaves the last unresolved tick open.

## Check a flat gap at any steering angle

```sh
./stride plan evaluation/challenges/jumps/basic/oblique.course \
    --verify wrj-28.65,wr,wr,wr,wr,wr,wr,wr,wr,wr,wr,wr
```

This prints `conditional flat lower 12 upper 12 gap 0`. The
[checker](src/bounds.rt) needs no search history. It checks that all
blocks are at height zero and that along X or Z the goal is at least three blocks from the start, with rows ±1 and ±2 empty. It
also replays the supplied inputs and checks the first winning tick.

The [AnTT proof](proofs/Gap.antt) gives the player free steering
on that axis, even allowing forward and sideways acceleration to point
the same way. A jump stays airborne through tick 11. Without a jump,
the player can move at most 7/16 of a block per tick before losing floor
contact. Even granting support anywhere along the move, the player
cannot reach the far row before falling below it.

The result is **conditional** on the game following the
[projected rules](specs/Gap.antt). The proof checks binary64
acceleration, drag, position updates and vertical motion. It assumes
direction components within ±1, a swept contact radius of 0.81 blocks
before adding the move, and flat collisions that either preserve a
horizontal move or stop it. We have not proved the full client or the
collision loop implements this projection. Vanilla replay checks the
winning inputs independently.

Add [one stone](../evaluation/challenges/jumps/basic/bridge.course) at `1 0 2` and the
same jump still works. Now `--replay war16,war,war,war,war,war,war,war,war,war`
reaches the goal in 10 ticks without jumping. The checker declines the
12-tick claim on that layout.

## Bound an ascent

```sh
./stride plan evaluation/challenges/jumps/basic/ledge.course --verify wrj,wr,wr,wr,wr,wr,wr,wr,wr
./stride plan evaluation/challenges/jumps/basic/stairs.course
./stride plan evaluation/challenges/jumps/basic/runup.course
```

When every block base is at Y = 0, 1 or 2, the [vertical model](specs/Ascent.antt)
lets the player choose any supporting faces on every tick, regardless of
steering or location. Even with this freedom, [AnTT proves](proofs/Ascent.antt)
that landing one level higher takes at least 9 ticks and two levels takes
at least 18. The proof checks that each possible vertical displacement
stays in a finite set through any number of collision operations.

`--verify` checks the heights and replays a route of matching length from
spawn. `vertical lower 18 upper 18 gap 0` combines the proved vertical bound
with that replay. We have yet to prove that the full 3D collision loop always
projects into this model. The run-up example leaves a one-tick gap.
The [ceiling example](../evaluation/challenges/jumps/basic/ceiling.course) lies outside
the height restriction and shows why it matters. A head hit permits a
seven-tick ascent.

## When the turn costs a tick

```sh
for course in evaluation/challenges/jumps/basic/stair-{turn,fork}{,-short}.course; do
    ./stride plan "$course" --verify "$(awk '/^# best / {print $4}' "$course")"
done
```

Each long version prints `turn lower 19 upper 19 gap 0`. Moving the goal one
row towards a middle ledge gives `vertical lower 18 upper 18 gap 0`. The
19-tick result covers **all keys, including sneak**, and every view. This
is a computer-assisted proof about [World::tick](src/movement.rt). AnTT
checks the tick contract, the push bounds and the height restriction. The
[finite calculations](src/bounds/flight.rt) run at verification time.
The argument connecting them is given here in prose. There is no single
AnTT theorem for the whole result.

The [layout test](src/bounds/flight.rt) now covers a whole class of
static stone courses. Set the start block at the origin. Write the radius
of a block as max(|X|, |Z|). Allow any number of cubes on each layer.

* Base 0 can be anywhere.
* Base 1 must have radius at least 2.
* Base 2 must have radius at least 4. The goal is one of these cubes.
* No other heights or materials are allowed.

On these courses the question **can anyone win in 18 ticks?** reduces to
a finite test on integer coordinates. Try every pair of first and last
supports. A pair that passes all twelve inequalities permits an 18-tick
win. If none passes, the time is at least 19, possibly much more.
The negative test in `--verify` runs from scratch. An upper bound still
requires replay. In a parsed course the grid holds exactly these cubes.
With an empty grid the world looks them up in the same list.

### Which trajectories need a horizontal test?

Start at spawn. [Ticked](specs/Tick.antt) preserves dry memory on stone.
The jump decision is allowed to be either value on ground and must be
false in air. Sneak preserves vertical speed. Use all three pose heights
on every move, even granting swimming.

Height resolves first. The [heights lemma](proofs/Ways.antt) allows any
set of displacements containing the request and closed under snapping and
clipping against cubes overlapping the **initial** footprint. `slides`
constructs such a set by saturating with the actual binary64 `snap` and
`clip_face` on each possible base. It remembers which base last changed
the result, forgetting the evidence on an independent snap. Every
nontrivial clip in the real slide therefore has a witness in the world.
The closure terminates since the only new values are zero and the two
face differences per base.

Also follow every [step retry](specs/Walls.antt) from ground or after a
landing. Shift the box if landed, try every base and top within step
height after binary32 conversion, and close the new vertical move again.
Keep the support witness from the first slide. Even a retry which would
lose the horizontal comparison is allowed. Apply the game's correction
for the shifted box, floor test and gravity. Grant both outcomes of
`put` whenever the vertical square alone does not exceed EPS. Otherwise
adding the other two nonnegative squares cannot suppress the move.

Merge only equal height and vertical speed bits with equal ground flags.
A prefix violating any proposed condition makes the merged state suspect.
No earlier state can win. Every grounded arrival at height 3 on tick 18
passes the following checks.

* Launch on 1 and 10, land on 9 and 18, otherwise stay airborne. Both
  landings need an initial slide clipped by a cube at the required base,
  respectively 1 and 2. Feet are at least 2 after moves 7 and 8, and
  exactly 2 after move 9.
* Every vertical square exceeds EPS. Moves 1–6 and 10–15 go up.
* During horizontal resolution, no base-0 face can interfere. Base 1
  cannot interfere after tick 2, nor base 2 after tick 11. This uses
  `overlaps_face` on the box actually used for each slide, including retries.

### Why side impacts and rounding fit the calculation

The [push theorem](proofs/Pushes.antt) includes all rounding through the
velocity update. The [integer radii](proofs/Lib.antt) cover those proved
strengths. The input range for the theorem is automatic. In 18 ticks even adding
0.3275 every time keeps either component below 6. A collision can only
zero a component of stored velocity, drag has magnitude below one and
rounding it cannot increase magnitude above its input. A requested move
can only shrink under [edge nudges](specs/Tick.antt). Subtracting 0.05
from a larger magnitude rounds to a number between zero and that
magnitude. A face clip cannot grow the magnitude past the larger of its
input and EPS, even when the face lies slightly behind the player.
Thus horizontal positions stay within 128. Vertical speed is finite too.
A clip replaces it by zero before gravity, and otherwise it changes by
gravity or a launch. Over 18 ticks its magnitude stays below 2. The
squared lengths in `put` are finite even on losing paths.

On the forced schedule, `clear` bounds each component before a first
side impact, including the attempted move. Add 0.3275 on launch and
0.0261 otherwise. Grant the full move and then multiply velocity by
0.546 or 0.91 respectively, rounding upwards. Allow another 0.000001
per component for **each** of position and velocity. For speed below
one, the drag constant differs by less than 0.0000001, and ordinary
binary64 rounding here costs less than 0.000000000001. Snapping loses
at most EPS and cannot trigger the larger wall tolerance. All attempted
speeds through tick 18 check below one.

The first two moves reach at most 0.532418, and the first eleven at
most 3.025298. Even adding 0.80001 leaves them short of rows 2 and 4.
That allowance covers half a cube, the player's 0.30000001192092896
half-width, EPS and the rounding of the box ends. Each intermediate
axis position stays in that same sweep in either order. Together with
the height checks this excludes a first side impact through tick 18.
In particular no axis can separately lose its speed. The game's reset
of both components together is allowed after any move, at any speed.

### What an edge hold costs

The [edge contract](specs/Tick.antt) gives a sequence of actual rounded
nudges for each component, and none while rising. Thus on descent grant
any fraction between zero and one of each displacement, preserving the
full speed. The remaining error is covered by the allowance above.
A shortened move on ticks 7–9 requires sneak. The next tick remembers
that key. The inset crouching box starts at or above 2 + EPS, so the
[cube scan](src/collide.rt) starts at row 2. Even the tick-9 sweep misses
every upper block. Thus `fits` succeeds and `slow` is true. The [crouching
lemma](proofs/Pushes.antt) bounds the next air push by 0.016 and the
launch by 0.294 even with a sprint boost. We can grant full strength
after later holds.

### Twelve inequalities on three positions

Use the centers of the blocks in the horizontal plane relative to spawn.
Call the first supporting cube A, the last supporting cube B and the goal
G. The corresponding player positions after moves 8, 17 and 18 are within
0.80001 on each axis. B can differ from G because height resolves first.
The sweep in `clear` puts A strictly within row 3 on both axes, leaving
16 possible cubes. The final displacement plus twice the footprint is
less than two, leaving at most nine choices for B around G.

Each row [p,q,r,s,l,m,n] in [CUTS](src/bounds/flight.rt) requires

    |p Bx + r Gx − l Ax| + |q Bz + s Gz − m Az| ≤ n

and the same with X and Z exchanged. This just takes both signs of
each axis. It does not assume that rotating a replay preserves the
game's rounding. To verify the row, bound the signed score on actual
positions and add 0.80001 times the sum of the six coefficients for the
footprints. A strict upper bound below n + 1 suffices by integrality.

For fixed resets and pushes, the score is affine in the displacement
fractions, so it suffices to check their endpoints. At a full-displacement
endpoint grant full strength on the following tick. At a zero endpoint
of an actual shortening use the weaker bound above. If velocity was
zero, choose the full-displacement endpoint. The X displacement weights
are p + r − l through tick 8, p + r through 17, then r. All are
nonnegative. Restoring all X motion can only increase the nonnegative
X coefficient of each push and hence its price norm. Thus only the six
binary Z choices on moves 7–9 and 16–18 remain.

Split the flight at resets. Working backwards inside a segment from
Q = 0, replace Q by d + k Q, where k is drag and d is the displacement
weight, with its Z component zeroed on a hold. The contribution of
each push is at most its radius times the norm of this new Q by
Cauchy–Schwarz. Try every segment ending and add the best suffix after
the reset. This covers every reset pattern and all 64 hold masks.

Prices use millionths. Truncating after the drag multiplication loses
less than one unit per component each time, at most 18 in all since
drag contracts. Add 37 to the integer square root to cover both
components and root rounding. The sum of absolute displacement weights
on a move is at most 8, so the same sum for a speed price is at most
18 × 8. Movement errors together cost at most 18 × (8 + 18 × 8)
millionths. We allow 2800.

For example, the [turn](../evaluation/challenges/jumps/basic/stair-turn.course)
needs 9 z₈ + 3 x₁₇ − 4 z₁₇ ≥ 21.19984. The upper bound is 21.186104.
Grant a costless Z hold on tick 9 and the upper bound rises above 21.35.
No choice of weights can fix that relaxation. A
[counterexample](src/tests/bounds.rt) reaches the goal in 18 ticks with
just that artificial hold. See the [replay pair](../FINDINGS.md#what-a-free-hold-would-buy).

### Why the list also suffices

The row bounding each coordinate of B by 5 makes the converse finite.
Enumerate A, B and G within those ranges in both axis orders and all
signs. When B = G passes, its replay also serves every layout containing
that A and G. Otherwise a neighbor has to supply B. The
[exhaustive test](src/bounds/flight.rt) runs the planner
and replays a winning word for every remaining case, including 316
direct landings and 108 that require a neighbor. None of these replays
uses sneak.

The same words still work when other allowed cubes are added. During
the first two moves of each rise the next higher layer lies outside
the sweep. Through the rest of the rise the player clears it until the
landing, when any extra support gives the same clipping height. Lower
layers are below the feet. Thus no additional side contact is possible.
A newly visited cube could snap a tiny component to zero. The test
checks that every nonzero carried horizontal component is larger than
EPS, so it was also larger before drag. Zero remains zero. The vertical
moves all exceed the snap threshold. A different supporting cube has
the same grip, and without sneak there is no edge test. This lets us
use one replay per minimal layout regardless of the number of cubes.

The older [AnTT turn theorem](proofs/Turn.antt) still checks a separate
rational free-flight projection. Its assumptions and the following
offline tools are independent of the executable check above.

## Find weights for a flight

The [offline solver](../evaluation/bound/separate.py) takes jump ticks
and a list of `tick:x:z` checkpoints. Every other tick is in air.
Coordinates are block centers relative to spawn. Tick 8 means after
eight moves, for a landing on tick 9. Use Python with SciPy.

```sh
python evaluation/bound/separate.py --jumps 1,10 8:2:2 17:4:-1
python evaluation/bound/separate.py --jumps 1,10 8:2:2 17:5:0
python evaluation/bound/separate.py --jumps 1,10,19 8:2:2 17:4:0 26:8:3
python -m unittest discover -s evaluation/bound
```

Each trial finds a trajectory maximizing the weighted sum of positions.
A linear program then picks weights that separate the landing boxes from
all trajectories seen so far. The solver rounds promising weights to small
integers and checks them again with integer arithmetic, rounding every
length upwards. For two checkpoints it also prints the lengths used in
the AnTT proof. An inconclusive result says nothing about feasibility.

A displacement earns the sum d of all weights from that tick on. Between
resets, work backwards from q = 0 using q ← d + k q. Sum the push radii
times the lengths of q. Each push can point along its own q. To maximize
through tick j, try each possible last reset at i − 1, adding the best
score through i − 1 to the score of the segment i through j from rest.
Extending each segment backwards one tick at a time takes O(T²) steps
over all T ticks. The integer check combines segments in reverse order.

This only tests the given schedule and checkpoints. The solver knows
nothing about walls or which landings are compulsory. The two inequalities
used above also have a machine-checked link to the older vertical projection
and course layout.

## How much steering is left?

The [steering check](../evaluation/bound/steering.py) takes the same
inputs as the offline solver above. A player may discard horizontal
velocity after any move if its length after drag is at most 0.003.
This relaxes the game's mandatory reset below 0.003. It allows fewer
resets than the arbitrary-speed projection in the turn proof.

```sh
python evaluation/bound/steering.py --jumps 1,10,19 8:1:2 17:2:5 26:4:2
python evaluation/bound/steering.py --jumps 1,10,19 8:2:1 17:5:0 26:9:0
```

The first schedule is excluded. On the second, any solution must launch
within about 10.2°, 10.6° and 12.2° of the three preferred push directions.
All three pushes must deliver over 97% of the maximum in those directions.
These are necessary conditions on the specified flight. Angles are
measured from +X towards +Z. The printed decimals are approximate.

SciPy proposes weights by minimizing free-flight reach at unit demand.
If those weights rule out only the flight without resets, the solver
also tries changing one coordinate at a time. Each proposal is checked
afresh with rationals. For fixed weights the check takes one backward
and one forward pass. This counts arithmetic operations, excluding the
optimizer, retries and growth in integer size.

See [the derivation and limits](../FINDINGS.md#the-cost-of-losing-speed).
Neither clipping nor edge holds are covered. This check cannot reject
a route in the general planner.

## Reuse a failed turn

For a staircase with one or more stone blocks at each height, try
launches on ticks 1, 10, 19 and so on. Require overlap with one chosen
block per height just before landing, including the goal. The
[turn solver](../evaluation/bound/turns.py) counts how many choices
survive local checks in the horizontal model above. It accepts plain
`start 0 0 0`, `stone` and `goal` lines with the goal alone on top.

```sh
python evaluation/bound/turns.py evaluation/challenges/jumps/chain/three-staircases.course
python evaluation/bound/turns.py --all
```

The first command learns from the turns on that course. The second
classifies every integer pair of successive offsets within individual
jump range. Several courses can share one set of inequalities.

**Entering a turn.** At tick 8, speed from rest is at most 0.220.
Between successive checkpoints there is one air move, a launch and
seven more air moves. Starting at speed 0.305 and aligning every push
ends below 0.305, so the same bound holds throughout the staircase.
A turn starts with any speed vector in that disc. Add its radius to
the first air push. Starting place can be anywhere in the first box.

**Reading a cut.** Let a and b be successive offsets between block
centers. A `Cut` gives the largest allowed integer score
`first · a + second · b` and applies equally after swapping or negating
axes. Ask the [separator](../evaluation/bound/separate.py) for three
position weights summing to zero. Translation then costs nothing.
Rounding the last two and recomputing the first preserves cancellation.
Negate the first weight and keep the last to get the weights on a and b.
Add the footprint allowance for all three weights to the checked flight
bound before rounding down to an integer.

**When a cut cannot exist.** The linear program can instead suggest
a weighted average of flights that fits the boxes. Round the pushes
inward and replay with rational arithmetic. Check the discs and find
a common translation by intersecting three intervals on each axis.
Such an average precludes any separating linear score on positions.
If all reset decisions agree, averaging the pushes gives one flight.
Otherwise pick a tick where they disagree. In one branch give it zero
drag. In the other forbid ending a segment there in both the optimizer
and integer check. A `Split` excludes a turn only when both branches
exclude it. A missing or invalid witness stops the calculation.

**Counting.** First check the reach from spawn to the first checkpoint
and the distance between boxes one or two rises apart, giving each
pair a fresh speed allowance. Then apply the learned exclusions to
every consecutive triple of landings. Sum counts by the last two
blocks. With the local tests tabulated this takes at most b³ transitions
per level and b² counts for b choices per level. Overlapping triples
may require different speeds or places on their shared blocks. The
survivors are candidates. The [example and counts](../FINDINGS.md#one-failed-turn-on-many-staircases)
apply only to this schedule and projection.

## Price the speed about to be discarded

Run `python evaluation/bound/turns.py --small --all` to check the 19
inequalities for the same local turns with the 0.003 cutoff. Substitute
a staircase file for `--all` to count surviving sequences. Once the
inequalities are checked, applying them takes just integer arithmetic.
The [tests](../evaluation/bound/test_turns.py) independently check a
flight for each surviving turn, using SciPy to propose the pushes.

Each reset ends a segment that started from rest, folding any incoming
speed at the first checkpoint into the first push. For a segment ending
on tick j let v be velocity **after drag, before the reset**. Add h · v
to the segment score and pay 0.003 |h| to cover the subtraction, for
any vector h. The usual backward price recurrence now starts at h
instead of zero. If qᵢ was the original price on push i and Kᵢ is the
product of drags from i through j, its new price is qᵢ + Kᵢ h. Hence

    segment score ≤ 0.003 |h| + Σᵢ radiusᵢ |qᵢ + Kᵢ h|.

Try zero and every h = −qᵢ / Kᵢ. Each cancels one term. Each gives a
valid bound even if the best h lies elsewhere. Use only zero on the last
segment since it need not end at low speed. Round every norm up, take
the least bound for each segment, then take the largest sum over all
partitions by the same backwards recurrence as for arbitrary resets.
There are O(T³) operations for T moves. The [linear pass](#how-much-steering-is-left)
uses a different estimate and can also bound individual steering angles.

To find directions for the catalog, separate turns with all resets
disabled, reuse the resulting inequalities after recomputing their
thresholds with the cutoff, and keep the directions covering the most
remaining failures. The [result](../FINDINGS.md#a-complete-test-for-a-local-turn)
depends only on the final checked directions and witnesses. There may
be a shorter list.

## One potential for every ground contact

```sh
python evaluation/bound/test_contacts.py > scratch/braid.course
python evaluation/bound/contacts.py scratch/braid.course
./stride plan scratch/braid.course --replay "$(awk '/^# best / {print $4}' scratch/braid.course)" | tail -1
```

The [offline checker](../evaluation/bound/contacts.py) accepts static
`start`, `stone`, `fill` and `goal` courses. It ignores the recorded route.
It prints a **conditional** lower bound, capped at 4096. Only the last
command uses a route. Check the goal flag in column 11.

Count every grounded tick, including consecutive ones. Give the spawn
price zero and each block b one integer price P(b). Whenever a contact
at a can lead to one at b after n ticks, require

    P(b) − P(a) ≤ n.

Price visits to the start block separately from spawn. Include every
block that could support a win, even if it is beside the goal. Summing
along any play leaves just its last price, so the smallest winning price
is a lower bound. This is the usual shortest path dual. Dijkstra finds
the strongest prices on this graph up to the cap. Checking supplied
prices takes one pass over the edges, even if the graph has cycles.
There is no time horizon in the graph.

**Which edges count?** The projection assumes the following on stone.

- At a grounded tick the feet finish at an integer height. A block at
  that height is within 0.801 per axis of the center before the landing
  move, or at some point within the move on a one-tick step. Even if
  the player ends off the edge, the final center is within 1.327 per axis
  of the block center. This allows 0.526 for the last move, enough for
  0.395 carried speed plus the ground push. Use only 0.801 for the goal
  footprint and the exact center for spawn.
- Between contacts the player walks off or jumps. Use the integer floor
  crossings of gravity from −0.0784 or 0.42, with vertical drag 0.98.
  Also allow a launch retried at height zero, or a head hit 0.2, 0.5
  or 1.2 above takeoff on tick 1, 2 or 5 respectively. All four reset
  vertical velocity before gravity. The retry and first two hits require
  some cube three levels above the source within three blocks on each
  horizontal axis. The last hit requires one four levels up within five.
  These guards allow the two footprint margins plus a move of 0.723 and
  up to three more of 0.422 before contact. A low ceiling can turn a
  nine-tick rise into seven.
- Use speed zero at spawn and 0.395 at every other source. Add 0.32751
  for a jump or 0.13011 for a ground move, then 0.02611 in air. Charge
  that speed plus a millionth for distance. Multiply speed by 0.546001
  on the first move and 0.910001 after it, rounding up to millionths.
  Clipping, edge holds and resets may shorten displacement or reduce
  speed independently. All headings and keys, including sneak, can use
  the full allowance.

For a flight of n ticks, compare the distance between the two horizontal
boxes with the sum for **n − 1** moves. Landing is decided before the
last horizontal move. For a one-tick ground step allow the whole move.
Take the cheapest surviving edge per ordered pair. A repeated contact
on the same block costs no change in price.

The [tests](../evaluation/bound/test_contacts.py) compare the six vertical
arcs with binary64 gravity at every starting height. The ground contact
and retry assumptions, completeness of the arcs and rounding margins
have no end-to-end proof against the simulator. The result is exact for
the graph. It does not certify that a surviving edge, let alone a path,
has compatible positions and velocities. See the [64-rise example](../FINDINGS.md#one-price-per-block).

## Carry momentum between contacts

```sh
python evaluation/bound/momentum.py evaluation/challenges/jumps/{linear/gap-5,chain/skip-the-ledge}.course
python evaluation/bound/momentum.py --turns evaluation/challenges/jumps/{chain/up-down,basic/stair-weave}.course
python evaluation/bound/chords.py --jumps 1,10,19 8:2:2 17:4:0 26:8:3
```

These are conditional checks on static stone. They share the
[contact projection](#one-potential-for-every-ground-contact) above,
including the six vertical arcs and ceiling guards. They read no route.
The first needs only Python. The others use SciPy to suggest inequalities.
None of these checks is an AnTT theorem or a filter in the planner.

### A curve for each kind of arrival

The last move both crosses the edge and sets the speed for the next jump.
Bound its attempted length by m − 1 in millionths. From the contact box
(half-width 0.801 on each axis) to the final center, allow a **disc** of
radius m. This assumes the point of support lies within the component
sweep, even on a step. The remaining excursion along each axis cannot
exceed the attempted component in magnitude, with a millionth of slack
in length. Carry at most ceil(k (m − 1)) speed into the next move, with
k = 0.546001 after a one-tick step or 0.910001 after a flight. Keep the
two kinds separate. At spawn use just the origin and zero speed.

For each possible arc, advance the scalar speed bound as above. Test the
Euclidean gap between contact boxes against m plus travel before the
landing move. Include the whole move for a one-tick step. Pass the new
last move to the destination, even on a return to the same stone. To
win, the gap from the last support box to the goal footprint must be at
most the last m. The support may differ from the goal.

The [solver](../evaluation/bound/momentum.py) proposes a nondecreasing
step function of time per block and arrival kind. Before its first entry
the arrival is excluded. From each entry onward the value bounds m until
the next increase. Process arrivals in time order and round each proposed
value up to a thousandth of a block. There are at most 526 positive
increases per curve. Even a course with cycles needs no time limit.

The checker starts with spawn and tests every outgoing arc at each
breakpoint against the destination curve at the corresponding arrival
time. That suffices by induction. A later departure at the same cap faces
identical tests and can only get a larger destination allowance. Checking
unrounded transitions suffices. The first possible winning breakpoint is
a lower bound. If there is none, the goal is unreachable in this model.
For that conclusion the final cap on each curve alone suffices, charging
zero ticks to every reachable contact. See the [four gaps](../FINDINGS.md#how-far-can-a-run-up-go).

### A turn with any number of checkpoints

Fix the ticks spent launching, running (including walking off) and in air.
In [chords.py](../evaluation/bound/chords.py) give a launch list with
`--jumps` and any ground moves without a launch with `--runs`. All other
moves are in air. Set a position weight at each specified tick. The
displacement price d on a move is the sum of weights on it and later
moves. The required score is the weighted sum on block centers minus
0.801 times the sum of absolute weight components.

Add a push in a disc of radius r to velocity, giving u. On each axis
independently allow displacement a u and new velocity b k u for arbitrary
a,b in [0,1]. This grants free edge holds, stops on either axis and
arbitrary resets, even on ascent. Assume the same push and drag bounds
as above. Allow an extra millionth per component of displacement and
velocity for this directional test. Start from rest.

**Two choices suffice.** For a fixed suffix let q price its incoming
velocity. On one axis the new price on u is

    p = a d + b k q.

If the terms agree in sign, keep their sum. Otherwise try d and k q.
Every other price has the sign of one of these endpoints and no greater
magnitude. Increasing the magnitude increases the push contribution
r ‖p‖ or leaves it unchanged. The preceding move can reproduce the old
price on its own velocity by reducing its b on that axis. At spawn the
incoming velocity costs zero. Thus the endpoint rule is exact in real
arithmetic for this relaxation. It does not assume that the optimal
settings on different moves agree about the sign of a velocity.

Work backwards from zero. For equal price vectors retain only the largest
score. Per axis each old price gives at most one continuation and all
other choices give the same d. There are at most T + 1 values per axis
after T moves. A score takes O(T³) arithmetic operations in the worst
case, O(T²) if only one axis reverses and O(T) if neither does. These
costs exclude finding weights. The integer check scales prices by 10⁸,
rounds every carried magnitude and norm up, and charges the component
errors using the absolute values of d and the old q. Increasing a carried
magnitude preserves coverage by the same endpoint argument. Only a
strict separation by this check excludes a schedule.

**Which schedules?** `--turns` starts at the checked lower bound and
works backwards from every possible winning support. It tries every
predecessor allowed by the curves at its departure time. An arc of more
than one tick requires overlap with the support box before its last
move. For a ground step omit that checkpoint. Always include the goal
after the last move. Equal suffixes with the same block, arrival kind,
time, moves and checkpoints need one test. A quick distance test prices
the suffix as A times incoming speed plus B. Prepending a tick replaces
A by 1 + k A and adds r times the new A to B, rounding up and allowing
both errors. This also works before the whole prefix is known.

Try the last successful weights for the same number of checkpoints before
calling the LP again. Always reprice them on the new schedule. Only
exhaustion of every history raises the bound by one. A missing inequality
or either work limit (10,000 suffixes and 250,000 price states across
the course) returns the last bound established. Timings can still branch
exponentially. Neither limit affects the all-time test.
[Tests](../evaluation/bound/test_momentum.py) check the price calculation against all hold and reset masks on short
flights and deliberately break contact certificates.

## Where can a player with that speed be?

```sh
python evaluation/bound/test_windows.py > scratch/banks.course
python evaluation/bound/windows.py scratch/banks.course
./stride plan scratch/banks.course --replay "$(awk '/^# best / {print $4}' scratch/banks.course)" | tail -1
```

The [offline checker](../evaluation/bound/windows.py) takes the same
static full stone courses as [contacts](#one-potential-for-every-ground-contact).
It ignores route comments. The result is a conditional lower bound capped at 4096
ticks. A result of 4096 leaves that tick and all later times open. This
is an integer calculation with binary64 vertical checks and a written
argument against Stride's stone tick. The complete argument has no
machine-checked proof.

### Waiting for a faster arrival

At a ground contact keep the tick, the block witnessing the contact, an
upper bound on horizontal speed and eight upper bounds on the center's
position. Use both signs of X, Z, X+Z and X−Z, measured from spawn in
millionths. The player may already have left the block. Start with all
nine bounds zero. Test for a win after the last move against the goal
footprint on **every** contact at its height.

For travel of at most d increase each axis bound by d and each diagonal
by ⌈1.414214 d⌉. This follows by Cauchy–Schwarz in any direction, including
after an impact. Intersect with a footprint by taking the lesser of each
pair of bounds. Tighten X with the sum of the X+Z and −Z bounds, and so
on. Discard only on a contradictory pair. Taking maxima instead encloses
a union. Accuracy can be lost in these operations.

Process arrivals in time order. Round each proposed speed up to a
thousandth and enclose the union for the same tick, witness and rounded
speed. Discard a window if one already processed at that witness has
at least its speed allowance and contains it. The earlier window covers
every continuation at an equal or earlier time. Indeed each move's
distance and speed allowances increase with the incoming cap. Even the
difference between two cumulative distances used below is a sum of
individual move allowances. The world is static and the calculation
grants every key choice independently of memory. An earlier covering
window need never be reachable itself. Induct over contacts to cover
every real finish by that time. Dropping an old window from the dominance
test after processing its successors removes no successor.

### Which contacts must survive?

Use [the stone tick and push bounds](#why-the-only-spare-move-is-a-ground-step)
and the same `travel` calculation as [contacts](#one-potential-for-every-ground-contact).
The extra 0.00001 in each push covers drag rounding. The speed cap 0.395
survives every move, including rounding a contact speed up to thousandths.
Every attempted move is shorter than one block. Through the horizon
both horizontal coordinates stay within ±4097. A shortened component
remains in the requested sweep up to EPS for a clip just behind the
player. A step retry uses the same horizontal request. One millionth
of travel slack covers both components' errors including binary64
addition. Resets and arbitrary losses of speed and displacement are free.

From feet at integer h the [vertical calculation](../evaluation/bound/windows.py)
follows a walk off or a jump from the tick's actual initial speeds. It
uses the same binary64 operations for position and gravity. On ascent
try each pose on every move. The speed is below one, so only the first
integer face from head height minus EPS can clip. Also keep free ascent.
A clip resets vertical speed before gravity. Require the initial footprint
of that tick within 0.801 per axis of a cube at that face. Expand the
old window up to that tick, intersect with the possible ceilings and
continue from their union. On descent allow every crossed top, including
one directly under the starting feet. The checks reject a small velocity
reset, a nonzero vertical move small enough to be suppressed, or an
uncertain landing sum. A zero clip requires no vertical movement. After
falling below the lowest top by more than EPS no contact is possible.

A downward clip is against a cube under the footprint **before** the
last move. A retry after landing starts on that integer top. The only
cube grid height within a 0.6 step is then zero relative to the feet.
The correction for the shifted box gives back the clip. Intersect with
the footprint before allowing the last move. Without a downward clip a
retry can occur only from ground. Again only relative height zero fits.

* On launch this gives a fall from rest after one move. The initial
  horizontal slide must have changed some component or the simulator
  returns immediately. Its cube scan cannot be empty. The swept box
  starts at h and ends below h+3, so require a cube at base h through
  h+2 within the launch sweep. Grant the retry even if it would lose.
* On a walk this can give a grounded step across a gap. A cube in the
  retry sweep must offer its top **or bottom** at h. Admit both as step
  witnesses. Only a real top can introduce a new grounded height. Each
  coordinate of some footprint point in the sweep differs from the
  initial and final center by at most that attempted component in
  magnitude, plus rounding. Thus both centers are within the step's
  distance allowance of that footprint. Check that the expanded initial
  window meets it and clip the final window against the expanded footprint.
  This also covers an ordinary one-tick floor hit.

For indexing, the center after a contact is within 0.801 + 0.526 per
axis of its witness. The last move was at most 0.395 plus the ground or
air push and travel slack. A launch cannot ground on the same tick.
Add the travel to the next required footprint and its own 0.801 margin,
then take the integer part to find all possible block centers on either
axis. This test uses the universal speed cap. No comparison assumes
consecutive stones, forward motion or a prescribed set of landings.

## A platform price checked two rises at a time

```sh
python evaluation/bound/test_rises.py > scratch/gates.course
python evaluation/bound/rises.py scratch/gates.course --write scratch/gates.prices
python evaluation/bound/rises.py scratch/gates.course --check scratch/gates.prices
./stride plan scratch/gates.course --replay "$(awk '/^# best / {print $4}' scratch/gates.course)" | tail -1
```

The [checker](../evaluation/bound/rises.py) reads the blocks and one digit
per block in sorted (x,y,z) order. It ignores the route and needs no solver.
The [205-rise example](../FINDINGS.md#one-turn-closes-33-crossings) gives
`lower 1847 prices 646`. The last command checks a separate upper bound.
This is a computer-assisted argument for [World::tick](src/movement.rt)
from spawn with all keys and views. It uses the proved stone tick contract,
binary64 and integer calculations in Python and the argument below.
There is no end-to-end AnTT theorem. The planner is unchanged.

### Why the only spare move is a ground step

Use a valid static full stone course. Only the start is on level 0 and
only the goal is on the highest level N. Require all levels in 0…N and
N positive. For each pair three or four levels apart require a difference
of at least four along X or Z. These guards exclude overhead blocks that
can shorten a rise. Checking just the takeoffs on a proposed path would
miss approaches from other stones.

Use [Ticked](specs/Tick.antt), [Pushes](specs/Ways.antt) and the
[rounding argument](#why-side-impacts-and-rounding-fit-the-calculation)
with the following allowances. The calculation `advance` starts with a
bound on speed. Add 0.32751 for a jump, 0.13011 for a ground step and
0.02611 otherwise. Charge that much total speed plus 0.000001 for travel,
then multiply the speed by 0.546001 on ground or 0.910001 in air and round
up to millionths. This preserves 0.395 on every tick. These push allowances
exceed the proved radii by 0.00001, covering even the rounding of the drag.
Stops and resets only reduce speed. For the signed calculation allow
each component of displacement and carry to shrink independently as in
[the checkpoint score](#a-turn-with-any-number-of-checkpoints). The actual
drag is below the allowed factor. A side clip past zero costs at most EPS,
a suppressed move can use zero, and all position and velocity errors fit
a millionth per component. Even 9 × 319 + 1 moves of less than one block
keep the horizontal coordinates inside ±3000. Fall speed stays below four.

Induct from a grounded player with feet at integer h and vertical speed
gravity(0). On cubes the vertical slide resolves first. A descent stopped
at a floor uses the top of a cube that overlaps the initial footprint.
The distance to that cube's center on either axis is at most 0.801.
A [retry](src/collide.rt) after this clip starts at the floor. From any
integer height the only grid height within the 0.6 step is zero relative
to the feet. The correction for the shifted box gives back the same
vertical clip. If the initial slide missed the floor and the player started
grounded, a retry at zero can also turn a walk into a grounded step. In
this case some cube in the retry sweep offered that grid line, either
its top or its bottom. The player finishes within 0.801 plus the attempted
move per axis of the cube center. This follows from the two ends of the
sweep and component shortening, even if the final footprint has no floor.
A retry at zero on launch leaves the player airborne and falling.

A head hit that could save time must occur at or above h + 1. The only
possibility is standing against the underside at h + 3 on move five.
Indeed the free jump reaches 1.1661… above h after four moves, 1.2491…
after five and peaks below 1.253. The standing head already passes that
face after five moves and neither shorter pose reaches it. An underside
at h + 2 can stop a standing or crouching player only below the rise.
Even allowing the swimming pose it would take a rise of 1.4 to hit it.
For the move-five hit the initial footprint must overlap the overhead
cube. Its base is four above the last floor's base, or three above a
cube that offered its bottom on a retry. Count the previous landing move
and the first four moves of the jump. Starting at 0.395, they cover at
most 2.341844 in air on landing or 2.205076 with ground drag on landing.
Adding twice 0.801 still gives less than four. Spawn needs no landing move.

`physics` checks the details of this induction at each possible starting
height. It follows a free jump, a fall from rest and the three earlier
possible head clips (rises of about 0.2, 0.4 or 0.5). The 0.4 is the short
pose against the underside at h + 1. It uses the binary64 initial speeds,
pose heights and gravity. No free velocity triggers the small-speed reset.
All nonzero vertical moves, including clips at crossed integer floors, have
square above EPS, so `put` cannot suppress them. Before a downward slide
no floor is just behind the feet within EPS. The nearest floor below is
either at the feet or over 0.000317 away. A face clip uses the difference
to an integer and adding it recovers the integer exactly here. Once below
the lowest floor a fall cannot win. Only the free jump can land higher,
by exactly one level on tick nine. Any ground contact resets vertical speed.

Thus a finish by 9N + 1 needs N rises and at most one other tick. A drop
would cost another rise. A jump never grounds on launch, so the only
spare tick is a non-jumping ground step. This includes any such step at
spawn and any across a gap. A rise requires footprint overlap *before*
the landing move, including on the final rise. The goal is alone at the
top. No horizontal restriction on the final landing move is needed.

### Pricing a turn locally

The checkpoint of a rise is the position just before its landing move.
Between checkpoints take one air move, zero or one ground step, a launch
and seven air moves. Start at the exact origin without that first air move.
`advance` checks that speed at checkpoints stays below 0.3051. On each
leg compare the Euclidean gap between the 0.801 boxes with travel at
this speed, starting at rest for the first leg.

For three successive checkpoint blocks A, B, C, also bound

    |Ax − 3 Bx + 2 Cx| + |Az − Cz|

and its axis swap. Apply the signed score with weights (1,1), (−3,0),
(2,−1). All reflections cost the same. The weights sum to zero, so for
a free entry position charge the incoming speed disc once by enlarging
the first air push. At spawn there is no extra speed or footprint.
The checker computes just six ceilings, with or without spawn and with
the spare step in either leg or absent. Away from spawn the limits on the
integer score are 16 without a run and 17 with one in either leg.

Write P(C) for extra ticks beyond nine per rise, capped at two. Require
P(start) = 0. On the first rise test P(C) ≤ j for each surviving leg with
j runs. Subsequently, for every surviving triple with i runs on the first
leg, j on the second and i + j ≤ 1, require

    P(C) ≤ max(P(B), P(A) + i) + j.

Both terms in the maximum lower-bound the excess at B by induction.
Every faster play supplies a triple at each step, even after branches
merge. This proves the goal bound. The largest valid prices follow in
one forward pass by taking the minimum right side at each block, starting
at two. The number of triples to check is at most the sum of products of
three consecutive layer sizes. The certificate only stores the prices.

## A row under a low ceiling

On the [row](../evaluation/challenges/jumps/ceiling/row.course), the
planner takes 555 ticks. The [integer calculation](../evaluation/bound/rhythm.py)
reaches the same time under the following projection. Run it with
`python evaluation/bound/rhythm.py`.

Measure progress along the row from the spawn center. Ignore the other
axis and put a stone at every even integer, extending the row in both
directions. Assume each ground contact is a run of one tick or a jump
of three or six ticks, the timings for a standing or crouched bump under
a continuous two-block ceiling. Give each move the speed and distance
allowances of the [stone projection](#one-potential-for-every-ground-contact).
Use 0.800001 per side for overlap, rounding half a block plus the player
radius up to the next millionth. Require support at either endpoint of
a run and just before the last move of a jump. Require final overlap too.

Let C(x) be the furthest supported coordinate no greater than x. Keep
pairs of upper bounds (x, v) on progress and speed, starting with (0, 0).
For one contact let D, L and V be the full distance, last move and exit
speed computed from v. Then the next speed is at most V and progress
is at most

- max(C(x) + D, C(x + D)) for a run,
- C(x + D − L) + L for a jump.

Each term follows by applying the support requirement at its own tick.
In particular D − L is the sum of the preceding distance allowances.
This relaxation lets the player give up distance while keeping speed.
Both coordinates of the update are nondecreasing in both arguments.
At any one tick a pair therefore covers every pair behind it with no
more speed. In decreasing order of position, keep only speed records.
Induction over ticks gives coverage of every projected arrival.

For 128 gaps, three-tick jumps alone need at least 579 ticks. The
difference between two and three consecutive advances is small.
A carried speed of 0.353131 bounds the next carried speed after a short
jump. At that steady allowance, three cycles cover at most 4.399320
blocks between pre-landing footprints. Moving three stones ahead needs
4.399998. Widening the footprint to 0.801 erases the distinction and
lowers the mixed bound from 555 to 540 ticks.

This is a conditional lower bound. In particular the calculation assumes
the contact timings, footprint tolerance and speed allowances above.
It does not cover leaving the roof, a different collision sequence or
arbitrary terrain. The planner uses smaller landing margins to seek a
route and checks its actual keys separately.

## Turning the progress axis

The [folded projection](../evaluation/bound/folded.py) keeps the same
two numbers at each tick even if the route doubles back. It needs
every possible support on a level floor under a continuous low roof.
The stone order is arbitrary except for spawn and goal. No waypoint
is mandatory. The result is conditional on the following assumptions.

Use the row's contact rules, footprint radius and allowances, with speed
and travel measured by horizontal length. Start standing at rest. A
six-tick jump needs a previous move to crouch. Give it 0.2414 at
launch, 0.0109 for each of the next four pushes and the usual air
allowance on the last move. These round up the crouched sprint kick
with two keys, then two crouched air keys until the player can stand.
Allow the full speed even if sneak shortens the move. As above, assume
these timings and allowances cover the play being bounded.

**Give each stone its own ruler.** At point p on the footprint of stone
i with center cᵢ, measure progress by

    fᵢ(p) = bᵢ + uᵢ · (p − cᵢ).

Choose uᵢ from the four signed axes or zero. The essential condition
is fⱼ(q) − fᵢ(p) ≤ |q − p| between successive required footprints.
It need only hold for pairs that can actually follow one another.
The speed cap 0.353131 is preserved by each entire action. At that
cap take the longest tail after a required footprint and the longest
head before the next. A run may contribute its whole length to either.
Their sum is 2.310853. Check **every ordered pair** of squares within
this distance, including across the inside of a bend. The final overlap
is covered too, since it follows the last required footprint by at most
the tail.

For a direction h of length at most one, it suffices to impose

    bⱼ − bᵢ ≤ h · (cⱼ − cᵢ) − R (‖h − uᵢ‖₁ + ‖h − uⱼ‖₁).

Indeed, substitute p and q in the two rulers. Each coordinate of either
offset is bounded by R = 0.800001, so the difference is at most
h · (q − p). The same-stone inequality is automatic. Choose the largest
right side among the axes, zero and the four (±0.7, ±0.7) diagonals,
rounding down to millionths. Shortest paths from spawn solve these
difference constraints. Reject a negative cycle or disconnected graph.

**Unroll the intervals.** Each ruler covers [bᵢ − R,bᵢ + R], or just
bᵢ for a zero axis. Use their union for C in the row recurrence. At an
action boundary x bounds the previous contact's progress plus the
remaining travel allowance since that contact. The pair inequality
therefore bounds progress at the next contact by x plus the head.
Apply C there and add the tail. This proves the same monotone update
even when no ruler is defined between contacts. Check the lower edge
of the goal interval against x.

For [two arms](../evaluation/bound/test_folded.py) of 64 gaps each,
going east then south at spacing two, give the corner zero and each
arm its own axis. This gives 548 ticks. Either global axis alone sees
only half the trip. Choosing more directions for h can strengthen the
bound. The planner's smoothed distances and turn penalties play no
part in this calculation.
