# Lower bounds

A route shows that a time is possible. These bounds show what is not, each
under stated assumptions. Commands run from the repository root. All of them
assume the player starts at rest on the origin block.

## Bound any course

```sh
./stride bound jumps/neo/single-forced-left   # one course
./stride bound jumps routes --moves 600000    # a table
./stride bound maps --players 200             # test the method itself
```

This covers every angle and key, sneaking included, on any course without
ladders, fluids, webs or honey. It prints a time that nobody can beat. If that
is the time of the recorded route, the route is as fast as can be.

The [method](src/search/flood.rt) fills the course with players:

1. Cut space into cells, four blocks wide at first. Each cell holds one
   [shape](src/span.rt) around everyone who may ever be in it, at one height and
   fall speed.
2. Let everyone in a cell take [one tick](src/sets/loose.rt) in every way there
   is. They may enter other cells, whose shapes grow to hold them.
3. Go on until nothing changes or time is up. Nobody arrives before a shape
   touches the goal.
4. Count the ticks back from the goal. Now each cell knows a time that anyone in
   it still needs, at the least.
5. Do it again with cells a quarter as wide, but leave out those that the last
   map says are too late.

It is strong evidence but no proof yet. The rules for shapes are written by
hand after the [movement rules](src/movement.rt) and tested against them:
`--players` sends random players off the recorded routes and checks on every
tick that each is still in a shape. The last runs lost none of 189,740 players
over 16.8 million ticks. Leaving out a rule on purpose, with `--without`, loses
some. Two more things are assumed. Shapes get a little leeway that should cover
rounding, and players are left out if they could not make it even running
straight at the goal at the pace of the [time estimate](src/search/way.rt),
which has never been too slow for a recorded route.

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

What is left is tested, not proved: that the code which lists the ways for the
shapes has one for each of these, that a player never ends up inside a cube, and
how far sneaking shortens a move at an edge.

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
