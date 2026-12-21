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
./stride plan evaluation/plan/courses/oblique.course --replay wrj-28.65,wr,wr,wr,wr,wr,wr,wr,wr,wr,wr,wr
./stride plan evaluation/plan/courses/tunnel.course --horizon 20
```

A [course](evaluation/plan/courses/) has one `start 0 0 0`, any number of
`stone X Y Z` lines and one `goal X Y Z`. All three place full stone cubes.
`fill X Y Z X Y Z` places every cube between two corners.
The player starts at rest on the center of the start block. Minimize the
first tick grounded at the goal's top height with the footprint overlapping
it. Ground contact alone can persist for a tick after moving off an edge.

A mod may work the controls perfectly, but Minecraft's own movement code
must move the player. The [movement rules](engine/src/movement.rt) allow any
binary32 view angle and any set of direction, sprint and jump keys on each
tick. Auto-jump and the sprint window are off, and sneaking is not modeled.

Each comma-separated tick lists the held keys, then a view angle in degrees
(0 is south, 90 is west). Keys are `w`, `a`, `s`, `d`, `r` for sprint, `j`
for jump, or `x` for none. Without a number the view keeps its last angle,
initially 0. Release jump in the air. A dash denotes zero ticks. Replay
prints the same raw bits as `jump`, followed by sprint, hard wall hit and
goal flags, then the raw yaw bits.

The [planner](engine/src/search.rt) prints each faster route as it
finds it. `at` counts simulated ticks spent, including discarded attempts.
The default budget is 100,000 simulations with a 128-tick route horizon
(maximum 4,096, or 512 with `--grid`). `upper unknown` means no route was found in that search.

The event search tries takeoff times and steers at launches, contacts and
impacts. It groups similar arrivals to find routes quickly. A
[terrain map](engine/src/search/terrain.rt) estimates the travel cost from
every standable block to the goal, first avoiding walls and then minimizing
distance. It only orders the search and claims nothing about reachability.
[Landing geometry](engine/src/search/aim.rt) suggests pairs of takeoff and
airborne angles for jumps between level blocks. The planner spends up to
a fifth of its budget trying chains of jumps first. The wider search also
tries run-ups, shorter turns and eight coarse headings.

The search always holds forward and sprint, sometimes with left. Replay
accepts the other keys. With a free view angle, back and right add no new
push. Softer takeoffs, walking and coasting do, but adding them to the
search lost more [challenges](#measure-the-planner) than it gained.

### Turn with a mouse

```sh
course=evaluation/plan/courses/oblique.course
./stride plan "$course" --mouse 0.5 --max-dx 200 --limit 12
./stride plan "$course" --mouse 0.5 --max-dx 200 --replay wrj-191,wr,wr,wr,wr,wr,wr,wr,wr,wr,wr,wr
```

Use this when a route must be playable by hand. The goal is two blocks east
and three south. At sensitivity 0.5, moving the mouse by −191 counts turns
the starting view about −28.65°. Hold that view and the sprint jump lands in
12 ticks. Copy everything from `--mouse` onward in a route line to replay it.

[Mouse mode](engine/src/steering.rt) takes a sensitivity from 0 to 1,
an initial `--yaw` in degrees (default 0) and an optional `--max-dx` limit
on counts per tick. The number after the keys is now a signed count, zero
if absent. It applies one integer horizontal mouse delta before each tick,
with pitch zero, inversion off and smooth camera off. The vanilla check
feeds these counts to the client's mouse handler. It does not simulate
device sampling or frame timing.

### Replay a wall impact

On this [four-block course](evaluation/plan/courses/impact.course), change
only the input on tick 14, when the player lands against a wall.

```sh
for impact in 6 f; do
  echo "Tick 14 input $impact"
  ./stride plan evaluation/plan/courses/impact.course --grid --replay "mfffffffffff6${impact}g99999999" |
    awk '$1 == 14 || $1 == 15 || $1 == 23'
done
```

Compare the last three columns (sprint, hard wall hit, goal). On tick 14
both runs have identical position and velocity bits. Input `6` keeps sprint
for the jump on tick 15 and reaches the goal on tick 23. Input `f` loses
sprint for that one tick and misses.

Both inputs point straight into the wall. The [collision test](engine/src/movement.rt)
compares the input direction with the displacement left after clipping.
The computed cosine rounds to `1.0` for `6` and `1.0000000000000002` for
`f`. The latter falls outside the domain of arccos, so the game treats the
hit as hard. Both traces match Minecraft Java 26.4.1. Replace the first
13 inputs with `mffffffff6f6f` and the result reverses. Now `f` keeps sprint.

## Measure the planner

```sh
./stride challenge                    # every open set, under a second
./stride challenge jumps/neo maps     # some folders
```

[Challenges](evaluation/challenges/README.md) are named parkour jumps, routing
puzzles, sections of real parkour maps and natural terrain, each with the
fastest known route. `./stride vanilla` replays every one in Minecraft.

## Find your way around

The [engine](engine/src/lib.rt) is one library in layers. Each may use only
those above it.

| Module | Owns |
|---|---|
| [rules](engine/src/rules.rt) | Scalar movement formulas, with proved rounding |
| [world](engine/src/world.rt) | Which cells are solid |
| [movement](engine/src/movement.rt) | Player state, keys, collision and one client tick |
| [steering](engine/src/steering.rt) | How the view turns, by exact angle or mouse count |
| [course](engine/src/movement.rt) | A world with a goal, and the course file format |
| [search](engine/src/search.rt) | Finding fast routes from any state. It proves nothing |
| [bounds](engine/BOUNDS.md) | Times no route can beat, with their proofs |

A new movement rule changes only the first three. A new block shape also
needs the terrain map and jump geometry inside search, which assume full
cubes. A new planning idea changes only search.

[Findings](FINDINGS.md) lists what we have learned, including ideas that did
not help.

[Evaluation](evaluation/) holds the planner command, the challenges and the
[comparison with Minecraft](evaluation/vanilla/).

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
