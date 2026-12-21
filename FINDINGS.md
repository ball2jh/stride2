# Findings

What we have learned about Minecraft movement and about planning it. Each
entry says how far the evidence goes. Add one when it would change what
someone tries next, and remove it when code or a proof says it better.

"Tested" means a test or challenge replays it and Minecraft Java 26.4.1
agrees. "Measured" means it held on the courses named. Older prototypes are
on the local branch `archive/scratch`, and the landing optimizer is at the
tag `landing-study`. Paths below starting `scratch:` refer to that branch.

## Movement

The first four are pinned in [findings.rt](engine/src/tests/findings.rt).

- **You can stand on nothing for a tick.** A grounded step may start and end
  over void. X resolves first, clips past a stone, then steps up by zero.
  Any model that needs support under one end of a move is wrong.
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
