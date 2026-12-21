# Findings

What we have learned about Minecraft movement and about planning it. Each
entry says how far the evidence goes. Add one when it would change what
someone tries next, and remove it when code or a proof says it better.

"Tested" means a test or challenge replays it and Minecraft Java 26.4.1
agrees. "Measured" means it held on the courses named. Older prototypes are
on the local branch `archive/scratch`, and the landing optimizer is at the
tag `landing-study`. Paths below starting `scratch:` refer to that branch.

## Movement

Most of these are pinned in [findings.rt](engine/src/tests/findings.rt).

- **Height moves first, from where you were.** A landing needs the block under
  you one tick before you land. A running tick stays grounded if either end is
  over floor, so a jump may start up to a tick of running past the edge, and a
  sprint can cross a one-block gap. This predicted all 4,293 landings and all
  but one of 29,726 running ticks in recorded and random routes.
- **You can stand on nothing for a tick.** That one exception starts and ends
  over void. X resolves first, clips past a stone, then steps up by zero.
- **At a corner, the longer sideways move goes first.** Cutting a corner in one
  tick is only possible in one of the two orders. Leaving this out made a neo
  and its mirror image differ by two ticks.
- **One rounding bit at a wall decides the next jump.** Minecraft compares
  the input angle with the clipped motion. The cosine can round just above 1,
  outside the domain of arccos, and the hit then cancels sprint. Position and
  velocity stay identical.
- **Moving or turning the world changes outcomes.** Coordinates round
  differently one block away, and axis order depends on speed with X winning
  ties. Reuse a route elsewhere as a suggestion, then replay it.
- **Slow motion resets.** Horizontal speed below 0.003 becomes exactly zero
  on both axes at once. Discarding a little sideways speed can raise the
  speed carried out of a jump.
- **Pushing back can prevent a later fall.** In
  [tunnel-60](evaluation/challenges/jumps/technique/tunnel-60.course) a single
  backward tick on 59 keeps the bump rhythm. Without it the player misses the
  floor on tick 75.

## Geometry of a jump

- **Landings form a ring.** With no walls or resets, a 12-tick sprint jump
  displaces the player by 4.70 times the incoming velocity, plus a launch
  push of 1.54 blocks in one free direction, plus 1.11 blocks of air steering
  in another. The law of cosines gives both angles for any point on the ring.
  [aim.rt](engine/src/search/aim.rt) uses this instead of trying angles.
- **One jump from rest reaches a stone at the same height when
  x² + z² ≤ 13**, or 10 with eight directions. One block higher the limit is
  8 either way. Measured by search over every offset within six blocks. The
  exclusions are not proved.
- **Speed out of a jump is a small convex problem.** With free angles, no
  walls and no resets, the best exit speed for a landing needs at most four
  landing prices instead of twelve angles. It matched the best steering found
  in 158 of 204 random cases. The rest wanted one weaker push, usually a
  softer takeoff, and lost at most 0.03 blocks per tick
  (`scratch:speed/relax.py`).
- **Eight directions leave holes.** Two workable arrivals can have a midpoint
  that fails. Rounding a smooth trajectory to eight directions missed a
  landing it had cleared by 0.17 blocks (`scratch:round6`).

## Sets of players

Once you fix when to jump and which side of each wall to pass, every tick is
linear in pushes that lie in discs. All the players who follow that choice
form one convex set of places and speeds. Measured with the prototype on the
local branch `study/sets`.

- **Height is a small timetable.** Steering never changes it. The courses
  tried needed tens of combinations of height, fall speed and contact. A flat
  jump lasts 12 ticks, 11 under a three-block ceiling and 3 under a two-block
  one.
- **Few jump timings matter.** On open floor, 72 ticks allow 37,090 timings.
  Only 20 reach anything the others cannot: a few running ticks, jumps back to
  back, a few running ticks. It was 20 at 36, 48 and 60 ticks
  too. Sampled in 625 directions from rest, not proved.
- **Exact inputs almost always follow.** Aim at the plan again from the real
  state after every tick. The linear model drifts under 0.0001 blocks per jump.
- **It found 73 faster routes on 192 courses,** all matched by Minecraft, saving
  209 ticks. On 69 it finished with nothing faster and on 50 it ran out of
  time. Finishing is not a proof: it compares sets in sampled directions and
  leaves out wall touches, speed resets and rounding.
- **Whole flights suit jumps, single ticks suit walls.** Choosing a whole
  flight and then its wall sides made 54,000 combinations from 8 steps on
  `pillars/1`. Advancing sets one tick at a time avoids that but is slower on
  plain jumps.
- **A sense of remaining distance is essential.** Without it, open floor looks
  free to cross and the search drowns.

The parts have prior work: convex single jumps in ParkourCalculatorMod, and
search over convex sets with containment pruning in robotics (GCS\*). We have
not found them combined for a whole route.

## Planning

- **One spare tick simplifies everything.** On one extreme course the fastest
  finishes needed 206 different endings. Allowing one more tick, a single
  ending served every arrival (`scratch:round6/limits`). How much a planner
  must remember depends on how close to optimal it has to be.
- **The best arrival for the next stone can lose the route.** Keeping every
  first jump that was best for some second stone still lost all routes to some
  third stones (`scratch:round3/eval`). Keep different arrivals.
- **Measure distance around walls, and count walls first.** This took
  held-out courses solved from 63 to 96 of 100. Crossings must outrank any
  detour, yet cost little once unavoidable, or mazes and neos fight.
- **Be greedy, then honest.** Doubling the assumed travel time finds a route
  quickly. Starting again at sprint-jump speed finds much shorter ones for
  the same total cost.

Tried on the challenges and left out:

| Idea | Result |
|---|---|
| Softer takeoffs, walking and coasting in the search | Lost more courses than it gained. One neo with a two-block runway does need a walking setup |
| Shortening a route by deleting ticks and nudging angles | Slightly worse at 100,000 ticks, 0.7% shorter at 500,000 (`scratch:extract/repair.rs`) |
| Restarting from landings on the best route | Longer routes than a fresh second pass |
| Two or three differently biased searches in turn | Four more courses of 418 than the best single one |
| A learned policy for the first route | Helped only below about 2 ms (`scratch:round3/learning`) |

## Bounds

[BOUNDS.md](engine/BOUNDS.md) covers what the repository can show today.
Stronger ideas await a port. All assume flat stone and are unproved.

- **Backward passes over grounded states** cut the summed gap on 84 flat
  courses from 300 ticks to 233, with eight directions
  (`scratch:round8/reach/refine.cpp`).
- **A version for any angle** kept all 2,076 takeoffs in 157 known routes. It
  is the place to start for free steering (`scratch:round9/refine.cpp`).
- **Bounds from eight directions do not carry over.** One wrongly excluded a
  12-tick jump that an exact angle makes. The eight-direction planner and its
  exhaustive bounds were removed after commit `d29c561`.
