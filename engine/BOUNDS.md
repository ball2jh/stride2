# Lower bounds

A route shows that a time is possible. These bounds show what is not, each
under stated assumptions. Commands run from the repository root. All of them
assume the player starts at rest on the origin block.

## Search eight directions

```sh
./stride plan evaluation/plan/courses/drop.course --grid
./stride plan evaluation/plan/courses/drop.course --grid --replay 99999g9999999999999999
```

`--grid` holds forward and sprint and restricts the view to 45° steps. Each
character is a base-32 digit (`0–9`, `a–v`). Its low three bits select yaw
in multiples of 45° from 0° around the circle. Add 8 for left and 16 for jump.

A separate search considers every such input per tick, raising the lower
bound only after ruling out a horizon. It skips prefixes using an optimistic
[travel table](src/bounds/reach.rt) that allows ground contact
without checking for a supporting block. These bounds and certificates
cover only the eight-direction inputs.

General course gaps are **conditional**. Rattle checks the binary64 steering,
vertical launch, face clipping and contact calculations, plus the table's
cell computation. [AnTT proves](proofs/Reach.antt) the exclusion
rule for traces inside the integer speed and displacement limits. We still
need to prove that all floating-point ticks satisfy those limits and that
the collision and search loops implement the model. `./stride vanilla`
independently replays routes found by the planner in Minecraft Java 26.4.1.

## Check a flat gap at any steering angle

```sh
./stride plan evaluation/plan/courses/oblique.course \
    --verify wrj-28.65,wr,wr,wr,wr,wr,wr,wr,wr,wr,wr,wr
```

This prints `conditional flat lower 12 replayed upper 12 gap 0`. The
[checker](src/bounds/certificate.rt) needs no search history. It
checks that all blocks are at height zero and that along X or Z the goal
is at least three blocks from the start, with rows ±1 and ±2 empty. It
also replays the supplied inputs and checks the first winning tick.
Add `--mouse` to verify mouse counts.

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

Add [one stone](../evaluation/plan/courses/bridge.course) at `1 0 2` and the
same jump still works. Now `--replay wr-31.95,wr,wr,wr,wr,wr,wr,wr,wr,wr,wr`
reaches the goal in 11 ticks without jumping. The checker declines the
12-tick claim on that layout.

## Check a shortest route

```sh
./stride plan evaluation/plan/courses/corner.course --grid --limit 17
./stride plan evaluation/plan/courses/corner.course --grid --verify 888
```

The two stones meet at a corner. The first command finds `888` in 17
simulated ticks. The second checks it without running the planner. Both
report `certified corner lower 3 upper 3 gap 0`.

The [AnTT proof](proofs/Corner.antt) is checked at build time. It
evaluates the [binary64 rules](specs/Corner.antt) for this geometry.
Every first move ends airborne, leaving 16 legal choices for tick two.
None of the 512 pairs reaches the goal. Through tick three the proof checks
the travel limits and that the old footprint still overlaps the start
before every move, so a downward collision can use its top face.

The [Rattle checker](src/bounds/certificate.rt) verifies the exact
blocks, goal and membership in the proved family of three-tick inputs.
It needs only the course and the input word. A rejection gives no conclusion
about other courses. `./stride vanilla` separately tries all 12,288 legal
three-tick sequences in the client and checks the 112 winners.

## Bound an ascent

```sh
./stride plan evaluation/plan/courses/ledge.course --grid --verify g00000000
./stride plan evaluation/plan/courses/stairs.course --grid --limit 18
./stride plan evaluation/plan/courses/runup.course --grid --limit 35
```

When every block base is at Y = 0, 1 or 2, the [vertical model](specs/Ascent.antt)
lets the player choose any supporting faces on every tick, regardless of
steering or location. Even with this freedom, [AnTT proves](proofs/Ascent.antt)
that landing one level higher takes at least 9 ticks and two levels takes
at least 18. The proof checks that each possible vertical displacement
stays in a finite set through any number of collision operations.

The planner skips shorter horizons. `--verify` checks the heights and
replays a matching-length word from spawn. `vertical lower 18 replayed
upper 18 gap 0` distinguishes the proved vertical bound from the concrete
replay. We have yet to prove that the full 3D collision loop always
projects into this model. The run-up example leaves a two-tick gap.
The [ceiling example](../evaluation/plan/courses/ceiling.course) lies outside
the height restriction and shows why it matters. A head hit permits a
seven-tick ascent.
