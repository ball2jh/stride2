# Lower bounds

A route shows that a time is possible. These bounds show what is not, each
under stated assumptions, for any view angle and keys but sneak. Commands run from the repository root. All of them
assume the player starts at rest on the origin block.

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
