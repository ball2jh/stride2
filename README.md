# Stride

Stride aims to build a general movement planner for Minecraft Java Edition.
Given the player's current position and momentum, the surrounding world
and a goal, what inputs should the player use next? We want one planner
that can handle both a precise jump and a long trip across unfamiliar
terrain, adapting as the player discovers more of the world.

Parkour is our first test bed. A one-tick delay or a small change in
landing position can decide whether the next jump is possible. Small,
repeatable courses let us isolate those effects, discover movement
techniques and measure how close a route comes to the fastest possible
time. The current experiments use static stone blocks and a limited set
of inputs.

A discovery can be useful even before it makes the planner faster.
For example, [two wall impacts](#replay-a-wall-impact) can leave a player
at exactly the same position and velocity but change the next jump.

A useful answer is a sequence of legal inputs that reaches a goal in a known
number of ticks. A stronger answer also bounds how many ticks any solution
needs under the same rules. Closing that gap is a research problem in its
own right.

## Work here

```sh
./stride setup
./stride help
```

Setup runs the checks. Subsequent edits need only `./stride check`. Use
`./stride bazel` for individual targets. The [evaluation package](evaluation/)
is a working example of a Rattle contract, AnTT proof automation and tests.
The [language guide](.toolchain/rattle/docs/GUIDE.md) is available locally
after setup.

Use x86-64 Linux with AVX2, Git, Bash, GCC, flock and Bazel at the version
in [.bazelversion](.bazelversion). Bazelisk also works as `BAZEL=bazelisk`.
Arch's Bazel package uses JDK 21. A cold setup needs rustup, internet access,
32 GiB of memory and space for the compiler and Bazel outputs. Allow several
hours for the first bootstrap. Worktrees share the compiler in the user's
Stride cache. Only use trusted sources and caches with this
[research toolchain](https://github.com/anthropics/rattle#security-considerations).

## Plan a course

```sh
./stride plan evaluation/plan/courses/drop.course --limit 100000
./stride plan evaluation/plan/courses/drop.course --replay 99999g9999999999999999
./stride plan evaluation/plan/courses/tunnel.course --horizon 20
```

A [course](evaluation/plan/courses/) has one `start 0 0 0`, any number of
`stone X Y Z` lines and one `goal X Y Z`. All three place full stone cubes.
The player starts at rest on the center of the start block. Minimize the
first tick grounded at the goal's top height with the footprint overlapping
it. Ground contact alone can persist for a tick after moving off an edge.

The [movement rules](engine/src/course.rt) hold forward and sprint with
auto-jump and the sprint window off. By default each replay character is a base-32
digit (`0–9`, `a–v`). Its low three bits select yaw in multiples of 45°
from 0° around the circle. Add 8 for left and 16 for jump. Release jump
in the air. A dash denotes zero ticks. Replay prints the same raw bits as
`jump`, followed by sprint, hard wall hit and goal flags.

The [planner](engine/src/course/search.rt) prints each faster route as it
finds it. `at` counts simulated ticks spent, including discarded attempts.
The default budget is 100,000 simulations with a 128-tick route horizon
(maximum 512). `upper unknown` means no route was found in that search.

The event search tries takeoff times and steers at launches, contacts and
impacts. It groups similar arrivals to find routes quickly. In eight-direction
mode a separate search considers every legal input per tick, raising the lower bound
only after ruling out a horizon. It skips prefixes using an optimistic
[travel table](engine/src/course/reach.rt) that allows ground contact
without checking for a supporting block.

General course gaps are **conditional**. Rattle checks the binary64 steering,
vertical launch, face clipping and contact calculations, plus the table's
cell computation. [AnTT proves](engine/proofs/Reach.antt) the exclusion
rule for traces inside the integer speed and displacement limits. We still
need to prove that all floating-point ticks satisfy those limits and that
the collision and search loops implement the model. `./stride vanilla`
independently replays routes found by the planner in Minecraft Java 26.4.1.

### Plan with mouse steering

```sh
course=evaluation/plan/courses/oblique.course
./stride plan "$course" --mouse 0.5 --max-dx 200 --limit 12
./stride plan "$course" --mouse 0.5 --max-dx 200 --replay j-191,f0,f0,f0,f0,f0,f0,f0,f0,f0,f0,f0
```

The goal is two blocks east and three south. At sensitivity 0.5, moving
the mouse by −191 counts turns the starting view about −28.65°. Hold that
view and the sprint jump lands in 12 ticks. Copy everything from `--mouse`
onward in a route line to replay it.

[Mouse mode](engine/src/course/mouse.rt) takes a sensitivity from 0 to 1,
an initial `--yaw` in degrees (default 0) and an optional `--max-dx` limit
on counts per tick. It applies one integer horizontal mouse delta before
each tick, with pitch zero, inversion off and smooth camera off. Each
comma-separated tick starts with `f` for forward, `l` to add left, `j` to
jump or `b` for both, followed by the signed count. Replay appends the raw
binary32 yaw bits. The vanilla check feeds these counts to the client's
mouse handler. It does not simulate device sampling or frame timing.

[Landing geometry](engine/src/course/aim.rt) suggests pairs of takeoff and
airborne angles for jumps between level blocks. The planner spends up to
a fifth of its budget trying chains of jumps first. The wider search also
tries run-ups, shorter turns and the eight coarse headings. Every attempt
uses the actual camera state and collision rules. Mouse mode has its own
lower bound for flat gaps. The eight-direction certificates stay scoped
to their original inputs.

### Check a flat gap at any steering angle

```sh
./stride plan evaluation/plan/courses/oblique.course --mouse 0.5 --max-dx 200 \
    --verify j-191,f0,f0,f0,f0,f0,f0,f0,f0,f0,f0,f0
```

This prints `conditional flat lower 12 replayed upper 12 gap 0`. The
[checker](engine/src/course/certificate.rt) needs no search history. It
checks that all blocks are at height zero and that along X or Z the goal
is at least three blocks from the start, with rows ±1 and ±2 empty. It
also replays the supplied counts and checks the first winning tick.

The [AnTT proof](engine/proofs/Gap.antt) gives the player free steering
on that axis, even allowing forward and sideways acceleration to point
the same way. A jump stays airborne through tick 11. Without a jump,
the player can move at most 7/16 of a block per tick before losing floor
contact. Even granting support anywhere along the move, the player
cannot reach the far row before falling below it.

The result is **conditional** on the game following the
[projected rules](engine/specs/Gap.antt). The proof checks binary64
acceleration, drag, position updates and vertical motion. It assumes
direction components within ±1, a swept contact radius of 0.81 blocks
before adding the move, and flat collisions that either preserve a
horizontal move or stop it. We have not proved the full client or the
collision loop implements this projection. Vanilla replay checks the
winning inputs independently.

Add [one stone](evaluation/plan/courses/bridge.course) at `1 0 2` and the
same jump still works. Now `--mouse 0.5 --replay f-213,f0,f0,f0,f0,f0,f0,f0,f0,f0,f0`
reaches the goal in 11 ticks without jumping. The checker declines the
12-tick claim on that layout.

### Replay a wall impact

On this [four-block course](evaluation/plan/courses/impact.course), change
only the input on tick 14, when the player lands against a wall.

```sh
for impact in 6 f; do
  echo "Tick 14 input $impact"
  ./stride plan evaluation/plan/courses/impact.course --replay "mfffffffffff6${impact}g99999999" |
    awk '$1 == 14 || $1 == 15 || $1 == 23'
done
```

Compare the last three columns (sprint, hard wall hit, goal). On tick 14
both runs have identical position and velocity bits. Input `6` keeps sprint
for the jump on tick 15 and reaches the goal on tick 23. Input `f` loses
sprint for that one tick and misses.

Both inputs point straight into the wall. The [collision test](engine/src/course.rt)
compares the input direction with the displacement left after clipping.
The computed cosine rounds to `1.0` for `6` and `1.0000000000000002` for
`f`. The latter falls outside the domain of arccos, so the game treats the
hit as hard. Both traces match Minecraft Java 26.4.1. Replace the first
13 inputs with `mffffffff6f6f` and the result reverses. Now `f` keeps sprint.

### Check a shortest route

```sh
./stride plan evaluation/plan/courses/corner.course --limit 17
./stride plan evaluation/plan/courses/corner.course --verify 888
```

The two stones meet at a corner. The first command finds `888` in 17
simulated ticks. The second checks it without running the planner. Both
report `certified corner lower 3 upper 3 gap 0`.

The [AnTT proof](engine/proofs/Corner.antt) is checked at build time. It
evaluates the [binary64 rules](engine/specs/Corner.antt) for this geometry.
Every first move ends airborne, leaving 16 legal choices for tick two.
None of the 512 pairs reaches the goal. Through tick three the proof checks
the travel limits and that the old footprint still overlaps the start
before every move, so a downward collision can use its top face.

The [Rattle checker](engine/src/course/certificate.rt) verifies the exact
blocks, goal and membership in the proved family of three-tick inputs.
It needs only the course and the input word. A rejection gives no conclusion
about other courses. `./stride vanilla` separately tries all 12,288 legal
three-tick sequences in the client and checks the 112 winners.

### Bound an ascent

```sh
./stride plan evaluation/plan/courses/ledge.course --verify g00000000
./stride plan evaluation/plan/courses/stairs.course --limit 18
./stride plan evaluation/plan/courses/runup.course --limit 35
```

When every block base is at Y = 0, 1 or 2, the [vertical model](engine/specs/Ascent.antt)
lets the player choose any supporting faces on every tick, regardless of
steering or location. Even with this freedom, [AnTT proves](engine/proofs/Ascent.antt)
that landing one level higher takes at least 9 ticks and two levels takes
at least 18. The proof checks that each possible vertical displacement
stays in a finite set through any number of collision operations.

The planner skips shorter horizons. `--verify` checks the heights and
replays a matching-length word from spawn. `vertical lower 18 replayed
upper 18 gap 0` distinguishes the proved vertical bound from the concrete
replay. We have yet to prove that the full 3D collision loop always
projects into this model. The run-up example leaves a two-tick gap.
The [ceiling example](evaluation/plan/courses/ceiling.course) lies outside
the height restriction and shows why it matters. A head hit permits a
seven-tick ascent.

## Replay a sprint jump

The [Rattle engine](engine/src/lib.rt) starts at rest on stone at the origin,
jumps on tick one and holds sprint and forward for 12 ticks. Supply one to
twelve yaws in 45° steps from −135° to 180°. The last yaw holds. Each extra
pair places a stone at (x, 0, z). For two to ten consecutive jumps, supply
12 yaws per jump. Each landing carries position and velocity into the next launch.

```sh
./stride jump 180 0 -3    # north to a landing
./stride jump 0,-90 2 1  # turn east on tick two and hit the side
```

Each row follows [north.trace](evaluation/north.trace). Compare the raw bits
because tiny displacements can vanish on contact while velocity survives.
`./stride check` includes that replay and the contracts on gravity, interval
overlap and small displacements.

## Optimize a landing

`./stride land X Z EXIT` places one target stone and searches the same jump.
The footprint must overlap the target before and after the horizontal move
on tick 12. Repeat `--via X Z` to require intermediate stones in order.
Every jump must pass the same landing test.
The score is the dot product of final horizontal velocity with
Minecraft’s direction vector for EXIT. The winner includes a replay command.

```sh
./stride land 0 3 -90                 # jump south, carry speed east
./stride land 0 3 -90 --limit 100     # stop after 100 simulated ticks
./stride land 0 3 -90 --prefix 0,0    # commit the first two inputs
./stride land 0 7 0 --via 0 2 --yaws 0,180   # plan both jumps together
./stride land 0 7 0 --via 0 2 --yaws 0,180 --exhaustive
./stride land 0 6 0 --via 0 1 --support
./stride land 0 1 180 --via 0 3 --dual  # brake for a reversal
./stride land 0 3 0 --via 0 3 --via 0 1 --guided --limit 100000
```

The [search](engine/src/landing.rt) shares prefixes and stops a path at a
missed landing. `--yaws` restricts choices after any fixed prefix.
Multi-jump runs default to 50 million simulated ticks. Override with `--limit`.
A timeout leaves the optimum open. Exact schedule counts appear when they
fit in 128 bits. Results apply only to the selected inputs and jump timing.

- `--box` (default) bounds each position and velocity component independently.
- `--clipped` also intersects position with each required landing.
- `--support` uses bounds on position minus a multiple of velocity to limit
  the speed compatible with contact.
- `--dual` adds [backward bounds](engine/src/landing/dual.rt) from the exit
  through earlier landings. Each tick shares one steering choice across both
  axes. A velocity reset leaves less time to regain speed. Earlier landing
  positions limit where it could happen. These bounds cost extra time and
  memory per search.
- `--guided` uses the dual bounds and tries one route by aiming at each
  landing. Until it finds a route, it favors moves that carry the player
  close to the next stone. It then ranks moves by their exit speed bound.
  This can change which tied winner you see and costs time per tick.
- `--exhaustive` disables pruning by bounds.

`--prices` computes an experimental upper bound without searching or pruning.
For each target in route order, supply an X,Z pair before the landing move
and another after it. A positive price charges the high face and a negative
price charges the low face. Each axis's running sum from the end must stay
in [−2, 2]. This four-jump reversal gives about 0.24018836.

```sh
./stride land 0 1 180 --via 0 3 --via 0 1 --via 0 3 \
  --prices 0,-0.00108252,0,0,0,0,0,0.00988253,0,0,0,0,0,0,0,-0.00909531
```

The [steering contracts](engine/specs/Lib.antt) use binary64 arithmetic.
For every heading, a velocity reset rules out another on the next tick
if collision preserves horizontal velocity. The [reset allowance](engine/proofs/Resets.antt)
covers every nonadjacent reset pattern over rational costs. The other
[bound proofs](engine/proofs/Lib.antt) also use rationals and assume valid
error budgets. The rounding allowances and their application throughout
the search remain unverified.

`./stride bench [STEPS]` compares the five strategies on the same
[courses](evaluation/bench/src/main.rt) with 100,000 simulated ticks per
search by default. Try `./stride bench 100000 --mixed` for 180 reproducible
courses with varied headings and exits. Each has a known route withheld
from the planner.

CSV rows include a replayable command, initial upper bound, best score and
search time in nanoseconds. `first_at` and `best_at` count simulated ticks
to the first route and the reported winner (zero if absent). The opening
probe counts toward the tick budget. Only the subsequent tree search
accounts for schedules evaluated or excluded. `partial` means a route was
found before timeout. `unknown` means none was found in budget.

`./stride vanilla` compares replays, including optimized landings, against
headless Minecraft Java 26.4.1. This optional check uses JDK 25 (`STRIDE_JDK`),
curl and jq. The [runner](evaluation/vanilla/check) downloads Mojang’s client
and Linux libraries into `scratch/` and verifies them against the pinned
release metadata. The [test world](evaluation/vanilla/JumpWorld.java) runs
vanilla client ticks with keyboard input on a dry stone course.

## Research direction

Start with exact movement on a pinned game version and offline route search.
Aim for one planner that can return a replayable route under a deadline and
improve it with more computation. Live play adds observation and recovery
when the world changes. Keep game integration thin and independent of the
Rattle engine's predictions.

How much information about a landing does the rest of a route need?
Two arrivals can reach the same next stones yet differ in whether they
can finish on time. Can we share a continuation when one tick is affordable
and recover the distinctions that matter when trying to save it? Compare
against exhaustive search on small problems and test on unseen courses.
