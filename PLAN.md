# Plan: search with sets of players

Move whole sets of possible players through the world instead of one player at
a time. [FINDINGS.md](FINDINGS.md#sets-of-players) has the evidence and the
branch `study/sets` has the prototype. Delete this file when the work lands or
is dropped.

## The design

Today's search answers first, in milliseconds. The set search then uses the
remaining time to look for something faster. Any route it proposes becomes
exact inputs and must replay in the engine before it is published.

A set is every place and speed reachable with one choice of jump ticks,
supports and wall sides. The search repeats three steps:

1. **Advance to the next event.** Skip ticks where nothing is in reach. Stop
   when some player in the set could land, meet a wall, bump a ceiling or
   leave a floor. In open air this is a whole flight. Beside a wall it is one
   tick. This should join the strengths of the two prototypes.
2. **Split.** Make one set for each thing that could happen there.
3. **Drop what is covered.** Discard a set if another at the same height, fall
   speed and contact reached everything it can, no later.

Take sets in order of time spent plus estimated time left, measured around
walls.

## Steps

Each step ends with a test that can stop the work.

### 1. Join the two prototypes

Build the event rule in the C++ prototype, where changing it is cheap. Correct
the false candidates it still gives on `pillars/1` and `corridor`. Record where
the time goes.

**Continue if**, at 30 seconds per course on one core, it finishes at least 20
of the 50 courses that ran out of time, keeps at least 70 of the 73 faster
routes, and gives mirrored courses equal answers. "Finishes" means it finds a
faster route or runs out of sets to try.

**Otherwise**, use the flight-by-flight version for open jumps only, leave
mazes and pillars to today's search, and shorten the steps below to match.

### 2. Move the core into the engine

Add a `sets` layer between `course` and `search`: the solver, and one tick of
movement on a set. Accept any starting place, speed and contact, since a real
player is rarely at rest on a block.

The linear rules restate `movement`, so a test must hold them together. Run
random players through the real tick and require every one to be inside some
set. Take constants from `rules`.

**Continue if** no player escapes, apart from the listed exceptions (wall
touches, speed resets, stepping over void), and it matches the prototype's
answers at no more than twice the time.

### 3. Join it to the planner

Run today's search, then the set search with the best route as its limit. Give
`plan` a time budget, because simulated ticks and solves are not comparable.
Remove any pass of today's search that no longer helps.

**Keep it if**, at equal time, `./stride challenge` solves at least as many
courses and routes get shorter overall, at both 1 and 10 seconds. The first
answer must not get slower. Then confirm once on `heldout`, which this work has
not touched. Replay every new route in Minecraft.

### 4. Fill the gaps that matter

Count how often each missing effect costs a route, then add the worst first:
wall touches, corner order, speed resets. Leave out any that never pays.

## Later

- **Replanning.** Start again from the player's current state as more of the
  world appears. Step 2 makes this possible.
- **Proof.** The solver rules a set out with a few numbers that a small checker
  can verify. That could become a lower bound for whole courses. It first needs
  an allowance for rounding, resets and everything step 4 leaves out, and exact
  rather than sampled covering.
- **More blocks.** Slabs, ladders and stairs add heights and shapes. The
  separation between height and steering should survive slabs. Ladders need
  their own rules.

## Main risks

- **Walls may still multiply.** Step 1 tests this first because everything else
  depends on it.
- **Covering is approximate.** Sets are compared in 64 directions, so a useful
  one can be dropped. Mirrored courses and stricter settings expose this.
- **Long routes cost more per check.** Each check looks back to the start. If
  this dominates, fix the early part of the route and carry on from there, at
  the price of missing some improvements.
