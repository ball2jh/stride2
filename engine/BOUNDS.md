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
above, that a player never ends up inside a cube, and how far sneaking shortens a
move at an edge.

The proved bounds below are for special cases and exclude the sneak key.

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

Each long version prints `conditional turn lower 19 upper 19 gap 0`.
Moving the goal one row towards a middle ledge gives
`vertical lower 18 upper 18 gap 0`. The [checker](src/bounds.rt) accepts
rotations and reflections. Measure from the start block, with X along the
crossing. All blocks must be stone at base heights 0, 1 or 2, the goal at 2.

| Course | Every block at 1 | Every block at 2 |
|---|---|---|
| [Turn](../evaluation/challenges/jumps/basic/stair-turn.course) | Z ≥ 2 | X ≥ 4 and Z ≤ −1 |
| [Fork](../evaluation/challenges/jumps/basic/stair-fork.course) | Z ≥ 2 or Z ≤ −2 | X ≥ 5 and Z = 0 |

Checking just the goal could miss a player landing on a neighbouring
block and moving onto the goal on the same tick.

The [vertical proof](proofs/Ascent.antt) checks that any 18-tick win
launches on ticks 1 and 10 and lands on ticks 9 and 18. The feet clear
the next ledge by the end of each third move. The [horizontal proof](proofs/Turn.antt)
even grants a win for reaching the side of a ledge before clearing it.
By tick 2 the player can cover at most 0.533 blocks towards the first
ledge, which needs 1.19999. By tick 11 the player can cover at most
3.026 towards the second, which needs at least 3.19999.

On the turn, the footprints just before landing require

    9 z₈ + 3 x₁₇ − 4 z₁₇ ≥ 21.19984.

The proof bounds the left side by 21.19. At tick 8 it weighs position
along (3, 5) and velocity along (3, −4). A move with drag k takes weights
(d, q) back to (d, d + k q). Each push contributes at most its strength
times the length of that second vector. The proof checks rational upper
bounds on those lengths by squaring. At every tick it takes the larger of
the new mixed bound and the bound on position alone. That covers a full
velocity reset, which actually raises the maximum here.

On the fork, let s be the sign of the middle block's Z coordinate. Then

    4 s z₈ + 3 x₁₇ − s z₁₇ ≥ 16.59992.

The same proof gives at most 16.45 for either sign. A single inequality
for both sides would also have to exclude the empty space between them,
where a straight sprint jump can go.

This result is **conditional** on the [projection](specs/Turn.antt).
It uses the vertical model above and assumes that an 18-tick win either
reaches a side as described or follows free horizontal motion through
tick 17, with support within 0.80001 per axis at ticks 8 and 17.
It uses exact rational drag 0.546 on takeoff and 0.91 in air and allows
pushes of 0.32751 and 0.02611 respectively. The extra 0.00001 is intended
to cover rounding and tiny suppressed components. The link from binary64
collision and movement code to these assumptions remains unproved.
Sneaking can shorten a move while keeping its speed and is excluded.
The general `./stride bound` still covers sneaking and is unchanged.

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
nothing about walls or which landings are compulsory. Only the two cases
above have a machine-checked link to the vertical proof and course layout.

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
